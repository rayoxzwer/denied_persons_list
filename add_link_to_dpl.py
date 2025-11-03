#!/usr/bin/env python3
"""
add_link_to_dpl.py

Reads `dpl_names.csv` (expects a header 'Name'), creates a backup `dpl_names.csv.bak` if not present,
then writes `dpl_names.csv` with two columns: Name,link. The link for every row is the BIS DPL URL.

Usage:
  python add_link_to_dpl.py
"""
from pathlib import Path
import csv
import shutil

IN = Path('dpl_names.csv')
BAK = Path('dpl_names.csv.bak')
LINK = 'https://www.bis.gov/licensing/end-user-guidance/denied-persons-list-dpl'

if not IN.exists():
    print(f'Input file not found: {IN}')
    raise SystemExit(1)

# Create a backup if it doesn't exist. Use copy to avoid "file in use" errors on Windows.
if not BAK.exists():
    try:
        shutil.copy2(IN, BAK)
        print(f'Backed up original to {BAK}')
    except Exception as e:
        # If we can't copy for any reason, fall back to reading the original file in-place.
        print(f'Could not create backup ({e}); will read from {IN} directly')
        BAK = IN
else:
    print(f'Backup already exists: {BAK}; will read from backup and overwrite {IN}')

# Read from backup
rows = []
with BAK.open('r', encoding='utf-8', newline='') as fh:
    reader = csv.reader(fh)
    try:
        header = next(reader)
    except StopIteration:
        print('Backup file empty')
        raise SystemExit(1)
    # find index of Name column (case-insensitive)
    idx = None
    for i, h in enumerate(header):
        if h.strip().lower() == 'name':
            idx = i
            break
    if idx is None:
        # assume first column
        idx = 0
    for r in reader:
        if len(r) <= idx:
            continue
        name = r[idx].strip()
        if not name:
            continue
        rows.append(name)

# Write new CSV with link column. If the original file is locked, write to an alternate file.
try:
    with IN.open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['Name','link'])
        for n in rows:
            writer.writerow([n, LINK])
    print(f'Wrote {len(rows)} rows to {IN} (link: {LINK})')
except PermissionError:
    alt = Path('dpl_names_with_link.csv')
    with alt.open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['Name','link'])
        for n in rows:
            writer.writerow([n, LINK])
    print(f'Could not overwrite {IN} (file may be open). Wrote {len(rows)} rows to {alt} instead (link: {LINK})')
