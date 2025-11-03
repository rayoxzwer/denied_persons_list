import re
import csv

INPUT_FILE = "un_list.html"
OUTPUT_FILE = "un_list.csv"
UN_LINK = "https://main.un.org/securitycouncil/en/content/un-sc-consolidated-list"


def extract_entries(html_text):
    """Find entries like 'QDi.312 Name: 1: AAMIR 2: ALI 3: CHAUDHRY 4: na' and return list of names."""
    entries = []
    # Regex to find the QDi id and the following Name: ... portion
    # Use DOTALL to allow newlines inside the match
    pattern = re.compile(r"QDi\.\s*\d+\b[^\n\r]*?Name:\s*(.*?)\r?\n", re.IGNORECASE | re.DOTALL)
    # Many HTML saves may not put a newline after the Name: chunk; as fallback, search for QDi...Name: up to next <
    if not pattern.search(html_text):
        # fallback pattern capturing up to the next angle bracket or end
        pattern = re.compile(r"QDi\.\s*\d+\b[^>]*?Name:\s*([^<\n\r]*)", re.IGNORECASE | re.DOTALL)

    for m in pattern.finditer(html_text):
        name_chunk = m.group(1).strip()
        if not name_chunk:
            continue
        # Now find parts like '1: AAMIR' '2: ALI' etc inside name_chunk
        parts = re.findall(r"\d+\s*:\s*([^\d:]+)(?=\s*\d+\s*:|$)", name_chunk)
        if not parts:
            # If that failed, try splitting on common separators
            parts = re.split(r"\s{2,}|;|,|\\|/", name_chunk)
        # Clean and filter parts: remove 'na' or variations
        cleaned = []
        for p in parts:
            p = p.strip()
            if not p:
                continue
            # normalize 'na' or 'n/a' etc
            if re.fullmatch(r"(?i)na|n/?a|none|-", p.strip()):
                continue
            cleaned.append(p)
        if cleaned:
            # join with space and collapse multiple spaces
            name = " ".join(cleaned)
            name = re.sub(r"\s+", " ", name).strip()
            entries.append(name)
    return entries


def main():
    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            html = f.read()
    except FileNotFoundError:
        print(f"Input file not found: {INPUT_FILE}")
        return

    names = extract_entries(html)
    if not names:
        print("No entries found in the input file.")
    else:
        print(f"Found {len(names)} names. Writing to {OUTPUT_FILE}...")

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Name", "Link"])
        for name in names:
            writer.writerow([name, UN_LINK])

    print("Done.")


if __name__ == "__main__":
    main()
