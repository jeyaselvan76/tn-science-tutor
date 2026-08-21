import os
import re
import json
import pymupdf as fitz
from typing import List, Dict, Any

# Suppress internal C-level MuPDF graphic/shading warnings
fitz.TOOLS.mupdf_display_errors(False)

# ... (Keep the rest of your script unchanged) ...

# ---------------------------------------------------------------------------
# REGEX PATTERNS FOR TN SCERT HEADINGS (EM & TM)
# ---------------------------------------------------------------------------
# Matches Unit/Chapter titles: "UNIT 1", "அலகு 1", "பாடம் 1"
UNIT_PATTERN_EM = re.compile(r"^(?:UNIT|CHAPTER|LESSON)\s*[-:]?\s*(\d+)\s*(.*)", re.IGNORECASE)
UNIT_PATTERN_TM = re.compile(r"^(?:அலகு|பாடம்)\s*[-:]?\s*(\d+)\s*(.*)", re.UNICODE)

# Matches Subsections: "1.1", "1.1.1", "10.2 Laws of Motion", "1.1 இயக்க விதிகள்"
SECTION_PATTERN = re.compile(r"^(\d+\.\d+(?:\.\d+)?)\s+(.+)")

# Subject Mapping based on standard TN Class 10 Science unit distribution
def detect_subject(unit_no: int) -> str:
    if 1 <= unit_no <= 6:
        return "Physics"
    elif 7 <= unit_no <= 11:
        return "Chemistry"
    elif 12 <= unit_no <= 22:
        return "Biology"
    return "Science"


# ---------------------------------------------------------------------------
# CLEANING & NORMALIZATION
# ---------------------------------------------------------------------------
def clean_text(text: str) -> str:
    """Removes unwanted artifacts, excessive whitespace, and standardizes newlines."""
    # Replace non-breaking spaces and soft hyphens
    text = text.replace('\xa0', ' ').replace('\xad', '')
    # Normalize multiple whitespace characters
    text = re.sub(r'[ \t]+', ' ', text)
    # Normalize consecutive blank lines to double newlines
    text = re.sub(r'\n\s*\n+', '\n\n', text)
    return text.strip()


def is_header_or_footer(block_text: str, page_num: int, page_height: float, bbox: tuple) -> bool:
    """Filters running headers and page numbers based on spatial bounding box."""
    y0, y1 = bbox[1], bbox[3]
    # Filter top 5% (header) and bottom 6% (footer/page number)
    if y0 < (page_height * 0.05) or y1 > (page_height * 0.94):
        # Allow pass-through only if it has substantial content (> 120 chars)
        if len(block_text.strip()) < 120:
            return True
    return False


# ---------------------------------------------------------------------------
# PDF EXTRACTION & CHUNKING ENGINE
# ---------------------------------------------------------------------------
class TextbookProcessor:
    def __init__(self, pdf_path: str, medium: str = "EM", max_chunk_words: int = 500):
        self.pdf_path = pdf_path
        self.medium = medium.upper()  # 'EM' or 'TM'
        self.max_chunk_words = max_chunk_words
        self.doc = fitz.open(pdf_path)

    def extract_blocks(self) -> List[Dict[str, Any]]:
        extracted_blocks = []
        for page_idx in range(len(self.doc)):
            page = self.doc[page_idx]
            page_height = page.rect.height

            # Extract structured text blocks with coordinates
            blocks = page.get_text("blocks")
            for b in blocks:
                # b = (x0, y0, x1, y1, text, block_no, block_type)
                if b[6] == 0:  # 0 indicates text block, 1 indicates image
                    raw_text = b[4].strip()
                    bbox = (b[0], b[1], b[2], b[3])

                    if not raw_text or is_header_or_footer(raw_text, page_idx + 1, page_height, bbox):
                        continueimport os
import re
import json
import pymupdf as fitz
from typing import List, Dict, Any

# Suppress internal C-level MuPDF graphic/shading warnings
fitz.TOOLS.mupdf_display_errors(False)

# ... (Keep the rest of your script unchanged) ...

                    extracted_blocks.append({
                        "page": page_idx + 1,
                        "text": raw_text,
                        "bbox": bbox
                    })
        return extracted_blocks

    def process_chunks(self) -> List[Dict[str, Any]]:
        blocks = self.extract_blocks()
        chunks = []

        current_unit_no = 0
        current_unit_title = "Introduction / General"
        current_section_no = ""
        current_section_title = "Overview"
        current_content_buffer = []
        current_pages = set()

        def commit_chunk(reason: str = ""):
            nonlocal current_content_buffer, current_pages
            content_str = clean_text(" ".join(current_content_buffer))
            if content_str and len(content_str.split()) >= 25:  # Skip trivial fragments
                chunk_id = f"{self.medium}_U{current_unit_no:02d}_S{current_section_no or '0'}_{len(chunks) + 1:04d}"
                chunks.append({
                    "chunk_id": chunk_id,
                    "medium": self.medium,
                    "subject": detect_subject(current_unit_no),
                    "unit_no": current_unit_no,
                    "unit_title": current_unit_title,
                    "section_no": current_section_no,
                    "section_title": current_section_title,
                    "pages": sorted(list(current_pages)),
                    "word_count": len(content_str.split()),
                    "content": content_str
                })
            current_content_buffer = []
            current_pages = set()

        for block in blocks:
            lines = [l.strip() for l in block["text"].split("\n") if l.strip()]
            if not lines:
                continue

            first_line = lines[0]

            # 1. Check for Unit Header
            unit_match = (UNIT_PATTERN_TM.match(first_line) if self.medium == "TM"
                          else UNIT_PATTERN_EM.match(first_line))
            if unit_match:
                commit_chunk("New Unit")
                current_unit_no = int(unit_match.group(1))
                current_unit_title = unit_match.group(2).strip() or (lines[1] if len(lines) > 1 else "")
                current_section_no = ""
                current_section_title = "Unit Introduction"

                # Append subsequent lines if present
                if len(lines) > 1:
                    current_content_buffer.extend(lines[1:])
                    current_pages.add(block["page"])
                continue

            # 2. Check for Subsection Header (e.g., 1.2 Newton's Second Law)
            sec_match = SECTION_PATTERN.match(first_line)
            if sec_match:
                commit_chunk("New Section")
                current_section_no = sec_match.group(1)
                current_section_title = sec_match.group(2).strip()

                if len(lines) > 1:
                    current_content_buffer.extend(lines[1:])
                    current_pages.add(block["page"])
                continue

            # 3. Regular Paragraph Content
            current_content_buffer.append(block["text"])
            current_pages.add(block["page"])

            # Split large sections exceeding max word threshold
            total_words = sum(len(txt.split()) for txt in current_content_buffer)
            if total_words >= self.max_chunk_words:
                commit_chunk("Max Word Threshold Reached")

        # Flush remaining content
        commit_chunk("End of Document")
        return chunks


# ---------------------------------------------------------------------------
# CLI EXECUTION & JSON EXPORT
# ---------------------------------------------------------------------------
def run_pipeline(pdf_path: str, medium: str, output_json_path: str):
    print(f"[*] Processing {medium} textbook: {pdf_path}")
    processor = TextbookProcessor(pdf_path=pdf_path, medium=medium, max_chunk_words=450)
    chunks = processor.process_chunks()

    os.makedirs(os.path.dirname(os.path.abspath(output_json_path)), exist_ok=True)
    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"[✓] Saved {len(chunks)} structured chunks to {output_json_path}")


if __name__ == "__main__":
    # 1. English Medium Processing
    em_input = "data/raw/10th_Science_EM.pdf"
    em_output = "data/processed/science_em_chunks.json"
    if os.path.exists(em_input):
        run_pipeline(em_input, medium="EM", output_json_path=em_output)
    else:
        print(f"[!] Warning: {em_input} not found in data/raw/")

    # 2. Tamil Medium Processing
    tm_input = "data/raw/10th_Science_TM.pdf"
    tm_output = "data/processed/science_tm_chunks.json"
    if os.path.exists(tm_input):
        run_pipeline(tm_input, medium="TM", output_json_path=tm_output)
    else:
        print(f"[!] Warning: {tm_input} not found in data/raw/")
