import json
import os
import re
from typing import List, Dict, Any

# Tamil Unicode code point range: U+0B80 to U+0BFF
TAMIL_CHAR_RE = re.compile(r'[\u0B80-\u0BFF]')

def inspect_dataset(file_path: str, medium: str):
    if not os.path.exists(file_path):
        print(f"\n[!] Missing file: {file_path}")
        return

    with open(file_path, "r", encoding="utf-8") as f:
        chunks: List[Dict[str, Any]] = json.load(f)

    print("\n" + "=" * 65)
    print(f"📊 REPORT FOR {medium} MEDIUM ({file_path})")
    print("=" * 65)

    total_chunks = len(chunks)
    total_words = sum(c.get("word_count", 0) for c in chunks)
    word_counts = [c.get("word_count", 0) for c in chunks]

    avg_words = total_words // total_chunks if total_chunks else 0
    min_words = min(word_counts) if word_counts else 0
    max_words = max(word_counts) if word_counts else 0

    print(f"• Total Chunks Generated: {total_chunks}")
    print(f"• Total Word Count:       {total_words:,}")
    print(f"• Word Distribution:      Min = {min_words} | Avg = {avg_words} | Max = {max_words}")

    # Unit distribution
    units_tracked = {}
    for c in chunks:
        u_num = c.get("unit_no", 0)
        u_title = c.get("unit_title", "Unknown")
        units_tracked[u_num] = u_title

    print(f"• Units Detected:         {len(units_tracked)} distinct chapters")

    # Tamil Character Encoding Check
    if medium == "TM":
        tamil_chars_found = sum(len(TAMIL_CHAR_RE.findall(c.get("content", ""))) for c in chunks)
        print(f"• Tamil Unicode Glyphs:   {tamil_chars_found:,} characters verified")

        # Check for un-decoded escape sequences like \u0b85
        has_escapes = any(r"\u0" in json.dumps(c.get("content", "")) for c in chunks)
        if not has_escapes:
            print("• Encoding Status:        [✓] Pure UTF-8 rendered (No raw unicode escapes)")
        else:
            print("• Encoding Status:        [!] Warning: Raw escaped sequences found")

    # Sample Inspection
    sample = chunks[min(2, total_chunks - 1)]
    print("\n--- [Sample Chunk Preview] ---")
    print(f"Chunk ID:     {sample.get('chunk_id')}")
    print(f"Subject:      {sample.get('subject')} | Unit {sample.get('unit_no')}: {sample.get('unit_title')}")
    print(f"Section:      {sample.get('section_no')} - {sample.get('section_title')}")
    print(f"Pages:        {sample.get('pages')}")
    print(f"Word Count:   {sample.get('word_count')}")
    print(f"Content:\n{sample.get('content')[:280]}...")


if __name__ == "__main__":
    inspect_dataset("data/processed/science_em_chunks.json", medium="EM")
    inspect_dataset("data/processed/science_tm_chunks.json", medium="TM")
