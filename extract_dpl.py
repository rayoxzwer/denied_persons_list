#!/usr/bin/env python3
"""
extract_dpl.py

Reads `dpl.csv` in the project root, extracts the name portion from each row
(the substring before the first comma), removes surrounding quotes and stray
quote-like symbols, deduplicates while preserving order, and writes `dpl_names.csv`
with header `Name`.

Usage:
  python extract_dpl.py

Outputs:
  - dpl_names.csv (one column: Name)

If you'd like, I can also append these names to `total_list.csv` with the same link
used earlier; ask and I'll add that option.
"""
from pathlib import Path
import csv
import re

IN = Path('dpl.csv')
OUT = Path('dpl_names.csv')

if not IN.exists():
    print(f'Input file not found: {IN}')
    raise SystemExit(1)

name_list = []
seen = set()

# characters to strip from start/end of a name
strip_chars = ' \t\n\r\u201c\u201d\"\'"'  # includes curly quotes and straight quote
# We'll also remove leading/trailing commas or stray punctuation

with IN.open('r', encoding='utf-8', errors='replace') as fh:
    for line in fh:
        line = line.strip()
        if not line:
            continue
        # The name is the substring before the first comma
        if ',' in line:
            name = line.split(',', 1)[0]
        else:
            name = line
        # Remove surrounding quotes and curly quotes and stray symbols
        # Normalize whitespace
        name = name.strip()
        # Remove leading/trailing quotes or double quotes
        name = name.strip('"\'')
        # Remove non-printable and control characters
        name = re.sub(r'[\x00-\x1f\x7f]', '', name)
        # Collapse multiple spaces
        name = re.sub(r'\s+', ' ', name)
        name = name.strip()
        if not name:
            continue
        if name in seen:
            continue
        seen.add(name)
        name_list.append(name)

# Write output CSV
with OUT.open('w', encoding='utf-8', newline='') as out:
    writer = csv.writer(out)
    writer.writerow(['Name'])
    for n in name_list:
        writer.writerow([n])

print(f'Wrote {len(name_list)} unique names to {OUT}')
