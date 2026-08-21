import pymupdf
import os
import json

# Silence MuPDF C-level syntax error spam
pymupdf.TOOLS.mupdf_display_errors(False)

def extract_and_link_diagrams(pdf_path: str, json_path: str, img_dir: str = "tn-science-web/images", min_size: int = 80):
    if not os.path.exists(pdf_path):
        print(f"[!] PDF not found: {pdf_path}")
        return
    if not os.path.exists(json_path):
        print(f"[!] JSON not found: {json_path}")
        return

    os.makedirs(img_dir, exist_ok=True)
    doc = pymupdf.open(pdf_path)

    prefix = "em" if "EM" in pdf_path else "tm"
    page_to_images = {}
    total_saved = 0

    print(f"[*] Scanning {len(doc)} pages of '{pdf_path}'...")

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

                # Skip tiny icons, borders, and UI glyphs
                if width < min_size or height < min_size:
                    continue

                image_filename = f"{prefix}_p{page_num:03d}_fig{img_idx + 1}.{image_ext}"
                image_filepath = os.path.join(img_dir, image_filename)

                with open(image_filepath, "wb") as f:
                    f.write(image_bytes)

                rel_path = f"images/{image_filename}"
                page_to_images[page_num].append(rel_path)
                total_saved += 1
            except Exception:
                continue

    print(f"[✓] Extracted {total_saved} diagrams into '{img_dir}'.")

    # Load and update chunks JSON
    with open(json_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    linked = 0
    for chunk in chunks:
        chunk_pages = chunk.get("pages", [])
        matched_imgs = []

        for p in chunk_pages:
            try:
                p_int = int(p)
                if p_int in page_to_images:
                    matched_imgs.extend(page_to_images[p_int])
            except (ValueError, TypeError):
                continue

        chunk["images"] = list(dict.fromkeys(matched_imgs))
        if chunk["images"]:
            linked += 1

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"[✓] Linked diagrams to {linked} of {len(chunks)} chunks in '{json_path}'.")

if __name__ == "__main__":
    print("\n--- Processing English Medium Diagrams ---")
    extract_and_link_diagrams(
        pdf_path="data/raw/10th_Science_EM.pdf",
        json_path="tn-science-web/data/science_em_chunks.json",
        img_dir="tn-science-web/images"
    )

    print("\n--- Processing Tamil Medium Diagrams ---")
    extract_and_link_diagrams(
        pdf_path="data/raw/10th_Science_TM.pdf",
        json_path="tn-science-web/data/science_tm_chunks.json",
        img_dir="tn-science-web/images"
    )
