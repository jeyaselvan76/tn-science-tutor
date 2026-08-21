import pymupdf
import os
import json

def process_and_link_diagrams(pdf_path: str, chunks_json_path: str, output_images_dir: str = "../tn-science-web/images", min_dim: int = 150):
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not found at: {os.path.abspath(pdf_path)}")
    if not os.path.exists(chunks_json_path):
        raise FileNotFoundError(f"Chunks JSON not found at: {os.path.abspath(chunks_json_path)}")

    os.makedirs(output_images_dir, exist_ok=True)
    doc = pymupdf.open(pdf_path)

    page_to_images = {}
    total_saved = 0

    print(f"[*] Extracting figures from {len(doc)} pages of '{pdf_path}'...")

    for page_idx, page in enumerate(doc):
        page_num = page_idx + 1
        image_list = page.get_images(full=True)
        page_to_images[page_num] = []

        for img_idx, img_info in enumerate(image_list):
            xref = img_info[0]
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            image_ext = base_image["ext"]
            width = base_image["width"]
            height = base_image["height"]

            # Filter out small icons, symbols, lines, or page decorations
            if width < min_dim or height < min_dim:
                continue

            image_filename = f"p{page_num:03d}_fig{img_idx + 1}.{image_ext}"
            image_filepath = os.path.join(output_images_dir, image_filename)

            with open(image_filepath, "wb") as f:
                f.write(image_bytes)

            relative_web_path = f"images/{image_filename}"
            page_to_images[page_num].append(relative_web_path)
            total_saved += 1

    print(f"[✓] Extracted {total_saved} diagrams into '{output_images_dir}'.")

    # Link images to JSON chunks
    print(f"[*] Linking image paths into '{chunks_json_path}'...")
    with open(chunks_json_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    linked_count = 0
    for chunk in chunks:
        chunk_images = []
        for page in chunk.get("pages", []):
            if page in page_to_images:
                chunk_images.extend(page_to_images[page])

        chunk["images"] = list(dict.fromkeys(chunk_images))
        if chunk["images"]:
            linked_count += 1

    with open(chunks_json_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"[✓] Successfully linked images across {linked_count} chunks in '{chunks_json_path}'.")

if __name__ == "__main__":
    # 1. Process English Medium
    print("\n--- Processing English Medium Diagrams ---")
    process_and_link_diagrams(
        pdf_path="data/raw/10th_Science_EM.pdf",
        chunks_json_path="tn-science-web/data/science_em_chunks.json",
        output_images_dir="tn-science-web/images",
        min_dim=150
    )

    # 2. Process Tamil Medium
    print("\n--- Processing Tamil Medium Diagrams ---")
    process_and_link_diagrams(
        pdf_path="data/raw/10th_Science_TM.pdf",
        chunks_json_path="tn-science-web/data/science_tm_chunks.json",
        output_images_dir="tn-science-web/images",
        min_dim=150
    )
