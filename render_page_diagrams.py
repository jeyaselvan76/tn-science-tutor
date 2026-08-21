import pymupdf
import os
import json

def generate_and_link_page_diagrams(pdf_path: str, json_path: str, img_dir: str = "tn-science-web/images"):
    if not os.path.exists(pdf_path):
        print(f"[!] Warning: PDF not found at {pdf_path}")
        return
    if not os.path.exists(json_path):
        print(f"[!] Warning: JSON not found at {json_path}")
        return

    os.makedirs(img_dir, exist_ok=True)
    doc = pymupdf.open(pdf_path)

    # 1. Render each page as a clean web diagram image
    print(f"[*] Rendering diagram cards for {len(doc)} pages of '{pdf_path}'...")
    page_img_map = {}
    zoom = 1.5  # 150 DPI clean resolution
    mat = pymupdf.Matrix(zoom, zoom)

    for page_idx in range(len(doc)):
        pdf_page_no = page_idx + 1
        page = doc[page_idx]

        # Unique prefix per medium to avoid collisions
        prefix = "em" if "EM" in pdf_path else "tm"
        img_filename = f"diagram_{prefix}_p{pdf_page_no:03d}.png"
        img_filepath = os.path.join(img_dir, img_filename)

        # Render and save only if not already rendered
        if not os.path.exists(img_filepath):
            pix = page.get_pixmap(matrix=mat)
            pix.save(img_filepath)

        page_img_map[pdf_page_no] = f"images/{img_filename}"

    # 2. Load Chunks JSON
    with open(json_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    # 3. Match and link pages to images
    linked = 0
    for chunk in chunks:
        chunk_pages = chunk.get("pages", [])
        chunk_imgs = []

        for p in chunk_pages:
            try:
                p_int = int(p)
                if p_int in page_img_map:
                    chunk_imgs.append(page_img_map[p_int])
            except (ValueError, TypeError):
                continue

        chunk["images"] = list(dict.fromkeys(chunk_imgs))
        if chunk["images"]:
            linked += 1

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"[✓] Successfully linked diagrams to {linked} chunks in '{json_path}'.")

if __name__ == "__main__":
    print("--- Processing English Medium ---")
    generate_and_link_page_diagrams(
        pdf_path="data/raw/10th_Science_EM.pdf",
        json_path="tn-science-web/data/science_em_chunks.json",
        img_dir="tn-science-web/images"
    )

    print("\n--- Processing Tamil Medium ---")
    generate_and_link_page_diagrams(
        pdf_path="data/raw/10th_Science_TM.pdf",
        json_path="tn-science-web/data/science_tm_chunks.json",
        img_dir="tn-science-web/images"
    )
