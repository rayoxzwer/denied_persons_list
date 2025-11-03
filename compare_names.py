#!/usr/bin/env python3
"""
compare_names.py

Compare names from two CSV files using fuzzy matching.
- total_list.csv: expected header with name and link (Name or name)
- random_names.csv: expected to have names in the first column

Outputs matches where similarity >= threshold to `similar_names_matches.csv` with columns:
  total_name, total_link, random_name, similarity

Tries to use `rapidfuzz` for better matching; falls back to difflib.

Usage:
  python compare_names.py --total total_list.csv --random random_names.csv --threshold 80 --output similar_names_matches.csv

"""
import argparse
import csv
import sys
from pathlib import Path
from difflib import SequenceMatcher

try:
    from rapidfuzz import fuzz
    RAPIDFUZZ = True
except Exception:
    RAPIDFUZZ = False


def normalize(s: str) -> str:
    if s is None:
        return ''
    s = str(s).strip()
    # Lowercase, remove punctuation except spaces, normalize spaces
    import re
    s = s.lower()
    # Keep letters, numbers, spaces - remove all else
    s = re.sub(r'[^a-z0-9\s]', ' ', s)
    s = re.sub(r'\s+', ' ', s)
    return s.strip()


def score(a: str, b: str) -> float:
    if RAPIDFUZZ:
        # Use token sort ratio for better matching on company names
        return max(
            fuzz.ratio(a, b),  # exact character matching
            fuzz.token_sort_ratio(a, b),  # better for word reordering
            fuzz.token_set_ratio(a, b),  # best for partial matches
        )
    else:
        # fallback: sequence matcher on normalized strings
        return SequenceMatcher(None, a, b).ratio() * 100.0


def read_total(path: Path):
    names = []
    links = []
    with path.open('r', encoding='utf-8', errors='replace') as fh:
        reader = csv.reader(fh)
        try:
            header = next(reader)
        except StopIteration:
            return [], []
        # find name and link columns
        name_idx = None
        link_idx = None
        for i, h in enumerate(header):
            if str(h).strip().lower() == 'name':
                name_idx = i
            if str(h).strip().lower() == 'link':
                link_idx = i
        if name_idx is None:
            # assume first column
            name_idx = 0
        for r in reader:
            if len(r) <= name_idx:
                continue
            nm = r[name_idx].strip()
            lk = r[link_idx].strip() if (link_idx is not None and len(r) > link_idx) else ''
            names.append(nm)
            links.append(lk)
    return names, links


def read_random(path: Path):
    names = []
    encodings = ['utf-8', 'cp1252', 'latin1']  # common Windows encodings
    
    for enc in encodings:
        try:
            with path.open('r', encoding=enc) as fh:
                reader = csv.reader(fh)
                for r in reader:
                    if not r:
                        continue
                    name = r[0].strip()
                    if name and not name.lower() == 'name':  # skip header if present
                        names.append(name)
                return names  # if we get here, reading succeeded
        except UnicodeDecodeError:
            continue  # try next encoding
        except Exception as e:
            print(f'Warning: Error reading {path} with {enc}: {e}')
            continue
    
    if not names:
        print(f'Warning: Could not read {path} with any encoding. Trying binary read...')
        # Last resort: read as binary and decode line by line
        with path.open('rb') as fh:
            for line in fh:
                try:
                    s = line.decode('utf-8', errors='replace')
                except:
                    s = line.decode('latin1', errors='replace')
                if ',' in s:
                    name = s.split(',')[0].strip()
                else:
                    name = s.strip()
                if name and not name.lower() == 'name':
                    names.append(name)
    
    return names


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--total', default='total_list.csv')
    p.add_argument('--random', default='random_names.csv')
    p.add_argument('--threshold', type=float, default=75.0)  # lowered default threshold
    p.add_argument('--output', default='similar_names_matches.csv')
    args = p.parse_args()

    total_path = Path(args.total)
    random_path = Path(args.random)
    out_path = Path(args.output)

    if not total_path.exists():
        print(f'Total file not found: {total_path}')
        raise SystemExit(1)
    if not random_path.exists():
        print(f'Random file not found: {random_path}')
        raise SystemExit(1)

    total_names, total_links = read_total(total_path)
    random_names = read_random(random_path)

    if not total_names:
        print(f'No names found in {total_path}')
        raise SystemExit(1)
    if not random_names:
        print(f'No names found in {random_path}')
        raise SystemExit(1)

    print(f'Comparing {len(random_names)} random names against {len(total_names)} total names...')

    norm_total = [normalize(n) for n in total_names]
    norm_random = [normalize(n) for n in random_names]

    matches = []
    # For each random name, find the best match in total_names
    for ri, rname in enumerate(random_names):
        rn = norm_random[ri]
        if not rn:  # skip empty names
            continue
        best_score = 0.0
        best_idx = None
        for ti, tn in enumerate(norm_total):
            if not tn:  # skip empty names
                continue
            s = score(rn, tn)
            if s > best_score:
                best_score = s
                best_idx = ti

        if best_idx is not None and best_score >= args.threshold:
            matches.append((
                total_names[best_idx],  # original name from total list
                total_links[best_idx],  # link from total list
                rname,                  # original random name
                round(best_score, 2)    # similarity score
            ))
            # Debug: print high-confidence matches
            if best_score >= 90:
                print(f'High confidence match ({best_score}%):')
                print(f'  Random: {rname}')
                print(f'  Total:  {total_names[best_idx]}')

    # Sort matches by similarity score (highest first)
    matches.sort(key=lambda x: x[3], reverse=True)

    # write matches
    with out_path.open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['total_name', 'total_link', 'random_name', 'similarity'])
        for row in matches:
            writer.writerow(row)

    print(f'\nFound {len(matches)} matches (threshold {args.threshold}%). Wrote to {out_path}')
    if matches:
        print(f'Top matches (total_name -> random_name, similarity):')
        for m in matches[:3]:  # show top 3
            print(f'  {m[0]} -> {m[2]} ({m[3]}%)')

    if not RAPIDFUZZ:
        print('\nNote: rapidfuzz not available; used difflib fallback. For better matches install rapidfuzz:')


if __name__ == '__main__':
    main()
