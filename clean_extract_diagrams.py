import pymupdf
import os
import json
import io
from PIL import Image, ImageStat

pymupdf.TOOLS.mupdf_display_errors(False)

def is_valid_diagram(image_bytes: bytes, width: int, height: int) -> bool:
    # 1. Reject small icons/badges
    if width < 160 or height < 120:
        return False

    # 2. Reject extreme vertical or horizontal decorative color bars
    aspect_ratio = width / height
    if aspect_ratio > 4.5 or aspect_ratio < 0.25:
        return False

    try:
        img = Image.open(io.BytesIO(image_bytes))

        # 3. Reject decorative gradient bars (low color variation)
        stat = ImageStat.Stat(img.convert("L"))
        variance = stat.var[0]
        if variance < 180:  # Almost solid/gradient background bar
            return False

        # 4. Reject QR codes (square, high contrast black & white)
        if 0.9 <= aspect_ratio <= 1.1 and 180 <= width <= 400:
            extrema = img.convert("L").getextrema()
            if extrema == (0, 255) and variance > 4500:
                # High-contrast square tile (QR pattern)
                return False

    except Exception:
        return False

    return True

def extract_clean_diagrams(pdf_path: str, json_path: str, img_dir: str = "tn-science-web/images"):
    if not os.path.exists(pdf_path) or not os.path.exists(json_path):
        return

    os.makedirs(img_dir, exist_ok=True)
    doc = pymupdf.open(pdf_path)
    prefix = "em" if "EM" in pdf_path else "tm"
    page_to_images = {}
    total_saved = 0

    print(f"[*] Scanning {len(doc)} pages of '{pdf_path}' for genuine diagrams...")

    for page_idx in range(len(doc)):
        page_num = page_idx + 1
        page = doc[page_idx]
        page_to_images[page_num] = []

        try:
            image_list = page.get_images(full=True)
        except Exception:
            continue

        for img_idx, img_info in enumerate(image_list):
            xref = img_info[0]
            try:
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]
                width = base_image["width"]
                height = base_image["height"]

                if not is_valid_diagram(image_bytes, width, height):
                    continue

                image_filename = f"{prefix}_p{page_num:03d}_fig{img_idx + 1}.{image_ext}"
                image_filepath = os.path.join(img_dir, image_filename)

                with open(image_filepath, "wb") as f:
                    f.write(image_bytes)

                page_to_images[page_num].append(f"images/{image_filename}")
                total_saved += 1
            except Exception:
                continue

    print(f"[✓] Extracted {total_saved} clean diagrams into '{img_dir}'.")

    # Link into JSON
    with open(json_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    linked = 0
    for chunk in chunks:
        chunk_pages = chunk.get("pages", [])
        matched = []
        for p in chunk_pages:
            try:
                p_int = int(p)
                if p_int in page_to_images:
                    matched.extend(page_to_images[p_int])
            except (ValueError, TypeError):
                continue
        chunk["images"] = list(dict.fromkeys(matched))
        if chunk["images"]:
            linked += 1

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"[✓] Linked clean diagrams to {linked} chunks in '{json_path}'.")

if __name__ == "__main__":
    # Clean previous images
    os.system("rm -rf tn-science-web/images/*")

    extract_clean_diagrams("data/raw/10th_Science_EM.pdf", "tn-science-web/data/science_em_chunks.json")
    extract_clean_diagrams("data/raw/10th_Science_TM.pdf", "tn-science-web/data/science_tm_chunks.json")
