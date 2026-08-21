import io
import json
import os
import re
from typing import Any, Dict, List
from PIL import Image
import pymupdf as fitz
import pytesseract
from tqdm import tqdm

# Suppress MuPDF rendering warnings
fitz.TOOLS.mupdf_display_errors(False)

# Chapter detection regex in Tamil
UNIT_PATTERN_TM = re.compile(r"^(?:அலகு|பாடம்)\s*[-:–]?\s*(\d+)\s*(.*)", re.UNICODE)
SECTION_PATTERN = re.compile(r"^(\d+\.\d+(?:\.\d+)?)\s+(.+)")

def detect_subject(unit_no: int) -> str:
    if 1 <= unit_no <= 6:
        return "Physics"
    elif 7 <= unit_no <= 11:
        return "Chemistry"
    elif 12 <= unit_no <= 23:
        return "Biology"
    return "Science"

def clean_ocr_text(text: str) -> str:
    """Cleans excess whitespace and stray scanning artifacts."""
    text = text.replace('\x0c', '')  # Form feed
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s*\n+', '\n\n', text)
    return text.strip()

def run_ocr_pipeline(
    pdf_path: str,
    output_json_path: str,
    start_page: int = 10,  # Page 10 is where Unit 1 typically starts
    dpi: int = 300,
    max_chunk_words: int = 400
):
    print(f"[*] Opening PDF: {pdf_path}")
    doc = fitz.open(pdf_path)
    total_pages = len(doc)

    chunks: List[Dict[str, Any]] = []

    current_unit_no = 1
    current_unit_title = "இயக்க விதிகள்"
    current_section_no = ""
    current_section_title = "பாட அறிமுகம்"
    current_buffer: List[str] = []
    current_pages = set()

    def commit_chunk():
        nonlocal current_buffer, current_pages
        content_str = clean_ocr_text(" ".join(current_buffer))
        if content_str and len(content_str.split()) >= 20:
            chunk_id = f"TM_U{current_unit_no:02d}_S{current_section_no or '0'}_{len(chunks) + 1:04d}"
            chunks.append({
                "chunk_id": chunk_id,
                "medium": "TM",
                "subject": detect_subject(current_unit_no),
                "unit_no": current_unit_no,
                "unit_title": current_unit_title,
                "section_no": current_section_no,
                "section_title": current_section_title,
                "pages": sorted(list(current_pages)),
                "word_count": len(content_str.split()),
                "content": content_str
            })
        current_buffer = []
        current_pages = set()

    # Tesseract configuration for Tamil + English numbers and formulas
    # OEM 1 = Neural nets LSTM engine, PSM 3 = Fully automatic page segmentation
    tess_config = r'--oem 1 --psm 3'

    print(f"[*] Processing pages {start_page} to {total_pages} via OCR (tam+eng)...")
    for page_idx in tqdm(range(start_page - 1, total_pages), desc="OCR Progress"):
        page_num = page_idx + 1
        page = doc[page_idx]

        # Render page image at high resolution
        pix = page.get_pixmap(dpi=dpi)
        img = Image.open(io.BytesIO(pix.tobytes("png")))

        # Perform OCR
        raw_ocr = pytesseract.image_to_string(img, lang="tam+eng", config=tess_config)
        lines = [l.strip() for l in raw_ocr.split("\n") if l.strip()]

        for line in lines:
            # Check for Unit Header
            unit_match = UNIT_PATTERN_TM.match(line)
            if unit_match:
                commit_chunk()
                current_unit_no = int(unit_match.group(1))
                current_unit_title = unit_match.group(2).strip() or f"Unit {current_unit_no}"
                current_section_no = ""
                current_section_title = "Unit Introduction"
                current_pages.add(page_num)
                continue

            # Check for Section Header
            sec_match = SECTION_PATTERN.match(line)
            if sec_match:
                commit_chunk()
                current_section_no = sec_match.group(1)
                current_section_title = sec_match.group(2).strip()
                current_pages.add(page_num)
                continue

            # Content line
            current_buffer.append(line)
            current_pages.add(page_num)

            # Check word limit
            if sum(len(t.split()) for t in current_buffer) >= max_chunk_words:
                commit_chunk()

    # Commit remaining content
    commit_chunk()

    os.makedirs(os.path.dirname(os.path.abspath(output_json_path)), exist_ok=True)
    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"\n[✓] OCR Extraction Complete. Generated {len(chunks)} clean Tamil chunks.")
    print(f"[✓] Saved output to: {output_json_path}")

if __name__ == "__main__":
    pdf_file = "data/raw/10th_Science_TM.pdf"
    output_file = "data/processed/science_tm_chunks.json"

    if os.path.exists(pdf_file):
        # start_page=10 skips front-matter/preface
        run_ocr_pipeline(pdf_file, output_file, start_page=10)
    else:
        print(f"[!] Error: {pdf_file} not found.")
