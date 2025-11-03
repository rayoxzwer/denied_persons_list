from bs4 import BeautifulSoup
from urllib.parse import urljoin
import csv

INPUT_FILE = "redNotice.html"
OUTPUT_FILE = "interpol_red_notices.csv"
BASE = "https://www.interpol.int/How-we-work/Notices/Red-Notices/View-Red-Notices"


def main():
    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            html = f.read()
    except FileNotFoundError:
        print(f"Input file not found: {INPUT_FILE}")
        return

    soup = BeautifulSoup(html, "html.parser")
    rows = []

    for div in soup.find_all("div", class_="redNoticeItem__labelText"):
        a = div.find("a", href=True)
        if not a:
            continue
        # join parts (handles <br> between names)
        name = a.get_text(separator=" ", strip=True)
        if not name:
            continue
        link = a.get("data-singleurl") or a.get("href")
        # normalize to absolute URL
        link = urljoin(BASE, link)
        rows.append((name, link))

    # write CSV
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Name", "Link"])
        for name, link in rows:
            writer.writerow([name, link])

    print(f"Wrote {len(rows)} rows to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
