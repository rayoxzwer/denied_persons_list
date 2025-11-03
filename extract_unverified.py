#!/usr/bin/env python3
"""
extract_unverified.py

Reads an Excel file (default: unverified_list.xlsx), extracts names (the part before the first comma
from the column that contains the listed person and address), and writes total_list.csv with columns:
name,link

Usage:
  python extract_unverified.py --input unverified_list.xlsx --output total_list.csv

Requires: pandas, openpyxl
Install: pip install pandas openpyxl
"""
import argparse
import os
import re

LINK = 'https://www.bis.gov/regulations/ear/744#section-744.16:~:text=Supplement%20No.%206%20to%20Part%20744%E2%80%94Unverified%20List.'


def find_name_column(df):
    # Try exact common column names (case-insensitive)
    candidates = [
        'listed person and address',
        'listed person and adress',
        'listed person',
        'listed_person',
        'listed',
        'name',
        'listed name',
    ]
    cols = list(df.columns)
    for cand in candidates:
        for col in cols:
            if str(col).strip().lower() == cand:
                return col
    # Otherwise, look for a column whose name contains key words
    for col in cols:
        low = str(col).lower()
        if 'person' in low or 'listed' in low or 'name' in low or 'address' in low:
            return col
    # Fallback: prefer second column if there are 2+ columns (as user described: country, listed person and address, federal register citation)
    if len(cols) >= 2:
        return cols[1]
    return cols[0]


def extract_name(cell):
    if cell is None:
        return None
    s = str(cell).strip()
    if not s:
        return None
    # Many rows are like: "Atlas Sanatgaran, Komitas 26/114, Yerevan, Armenia"
    # So we take the substring before the first comma
    name = s.split(',', 1)[0].strip()
    # Remove any leading numbering like "1: AAMIR" -> "AAMIR"
    name = re.sub(r'^\s*\d+\s*:\s*', '', name)
    if not name:
        return None
    return name


def main():
    parser = argparse.ArgumentParser(description="Extract names from an unverified Excel sheet into total_list.csv")
    parser.add_argument('--input', '-i', default='unverified_list.xlsx', help='input xlsx file (default: unverified_list.xlsx)')
    parser.add_argument('--output', '-o', default='total_list.csv', help='output CSV file (default: total_list.csv)')
    args = parser.parse_args()

    try:
        import pandas as pd
    except Exception:
        print('This script requires pandas and openpyxl. Install with: pip install pandas openpyxl')
        raise SystemExit(1)

    if not os.path.exists(args.input):
        print(f'Input file not found: {args.input}')
        raise SystemExit(1)

    df = pd.read_excel(args.input)
    col = find_name_column(df)
    print(f'Using column: {col}')

    names = []
    for v in df[col].fillna('').astype(str):
        nm = extract_name(v)
        if nm:
            names.append(nm)

    # Deduplicate while preserving order
    seen = set()
    uniq = []
    for n in names:
        if n not in seen:
            seen.add(n)
            uniq.append(n)

    out_df = pd.DataFrame({'name': uniq, 'link': [LINK] * len(uniq)})
    out_df.to_csv(args.output, index=False)
    print(f'Wrote {len(uniq)} names to {args.output}')


if __name__ == '__main__':
    main()
