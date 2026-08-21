# tau_normalizer.py
import re
import unicodedata

def clean_tau_paalai(text: str) -> str:
    if not text:
        return ""

    # Normalize standard unicode first
    text = unicodedata.normalize('NFC', text)

    # 1. Clean pulli-prefixed consonants (e.g., '்ப' -> 'ப', '்த' -> 'த')
    text = re.sub(r'்ப', 'ப', text)
    text = re.sub(r'்த', 'த', text)
    text = re.sub(r'்ட', 'ட', text)
    text = re.sub(r'்க', 'க', text)
    text = re.sub(r'்ச', 'ச', text)

    # 2. Fix Double Consonants & Geminates with missing viramas
    geminates = [
        (r'்கக', 'க்க'),
        (r'்சச', 'ச்ச'),
        (r'டட', 'ட்ட'),
        (r'த்த', 'த்த'),
        (r'்பப', 'ப்ப'),
        (r'றற', 'ற்ற'),
        (r'னன', 'ன்ன'),
        (r'னறு', 'ன்று'),
        (r'னின', 'னின்'),
        (r'னம', 'னம்'),
        (r'மம', 'ம்ம'),
    ]
    for pattern, replacement in geminates:
        text = re.sub(pattern, replacement, text)

    # 3. Fix 'Kaal' (aa modifier) and 'Kombu' (e/ee/o/oo modifiers)
    vowel_modifiers = [
        # Double 'la' / 'lai'
        (r'ளள', 'ளை'),
        (r'நிள்டு', 'நிலை'),
        (r'நிள்', 'நிலை'),
        (r'விளே', 'விசை'),
        (r'விளள', 'விளை'),

        # 'றா' artifact (represented as standalone ra + aa instead of standard aa modifier)
        (r'([க-ஹ])றா', r'\1ா'),
        (r'([க-ஹ])ாா', r'\1ா'),
        (r'றா', 'ா'),

        # 'O' / 'Oo' compound vowels (e.g., 'ககறா' -> 'கொ', 'சவறா' -> 'வோ')
        (r'க([க-ஹ])றா', r'கொ\1'),
        (r'ச([க-ஹ])றா', r'வோ\1'),
        (r'ககறா', 'கொ'),
        (r'சவறா', 'வோ'),
        (r'சதளவ', 'தேவை'),
        (r'கேயல்', 'செயல்'),

        # Single misplaced kombu glyphs
        (r'க்ப', 'பொ'),
        (r'கப', 'பொ'),
        (r'கே', 'செ'),
        (r'சவ', 'வே'),
        (r'சப', 'பே'),
        (r'சத', 'தே'),
        (r'சந', 'நே'),
    ]
    for pattern, replacement in vowel_modifiers:
        text = re.sub(pattern, replacement, text)

    # 4. Standard SCERT Vocabulary Dictionary Overrides
    vocab_fixes = [
        (r'மறறும்', 'மற்றும்'),
        (r'்பறறி', 'பற்றி'),
        (r'பறறி', 'பற்றி'),
        (r'கூறறு', 'கூற்று'),
        (r'இயந்திரவியல்', 'இயந்திரவியல்'),
        (r'இயஙகியல்', 'இயங்கியல்'),
        (r'நினையியல்', 'நிலையியல்'),
        (r'ஓயவு', 'ஓய்வு'),
        (r'அறிஞர', 'அறிஞர்'),
        (r'ஆவறார', 'ஆவார்'),
        (r'பு்விசை', 'புறவிசை'),
        (r'இவவறாறு', 'இவ்வாறு'),
        (r'ககறாண்டு', 'கொண்டு'),
    ]
    for pattern, replacement in vocab_fixes:
        text = re.sub(pattern, replacement, text)

    # 5. Clean multi-space and line breaks
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s*\n+', '\n\n', text)

    return text.strip()


if __name__ == "__main__":
    # Test on your exact extracted snippet
    test_raw = """2்ப
த்தறாம் வகுப்பு அறிவியல்
மறறும் இய்ககம் ்பறறிய நியூடடனின மூனறு இய்கக
விதிகளளயும் அறிந்து ககறாள்சவறாம்.
இயந்திரவியல்:
விளேயின
கேயல்்பறாடடறால்
க்பறாருள் மீது ஏற்படும் விளளவுகளள ்பறறி ்பயிலும்
அறிவியல் ்பறாடம் இயந்திரவியல் ஆகும்.இது இரண்டு
பிரிவுகளறாகப் பிரி்ககப்்படடுள்ளது.அளவ நிள்டுயியல்
மறறும் இயஙகியல் ஆகும்.
நினையியல்:
விளேயின
கேயல்்பறாடடறால்
ஓயவு
நிள்யிலுள்ள க்பறாருள் மீது ஏற்படும"""

    cleaned = clean_tau_paalai(test_raw)
    print("--- RAW ---")
    print(test_raw)
    print("\n--- CLEANED OUTPUT ---")
    print(cleaned)
