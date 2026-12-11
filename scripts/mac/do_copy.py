#!/usr/bin/env python3
"""Run on the Mac: execute work/moves.tsv as COPIES (sources stay), verify every copy by md5,
then put Mainbibliography.bib into ~/Documents/Library/. Idempotent: an existing destination
with the right md5 is skipped; one with a different md5 is reported, never overwritten.

Usage: python3 scripts/mac/do_copy.py work/moves.tsv Mainbibliography.bib
"""
import sys, os, shutil, hashlib, csv

def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def main(moves, bib):
    rows = list(csv.DictReader(open(moves, encoding='utf-8'), delimiter='\t'))
    done = skipped = 0; problems = []
    for r in rows:
        src, dst = r['source'], r['destination']
        if os.path.exists(dst):
            if md5(dst) == r['md5']: skipped += 1
            else: problems.append(('destination exists with other content', dst))
            continue
        if not os.path.exists(src):
            problems.append(('source missing', src)); continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        if md5(dst) != r['md5']:
            problems.append(('md5 mismatch after copy', dst))
        else:
            done += 1
    lib = os.path.expanduser('~/Documents/Library')
    target = os.path.join(lib, 'Mainbibliography.bib')
    if os.path.exists(target):
        problems.append(('bib not copied, already exists', target))
    else:
        shutil.copy2(bib, target)
    print(f'copied {done}, already there {skipped}, problems {len(problems)}')
    for p in problems[:30]: print(*p, sep='\t')

if __name__ == '__main__':
    main(*sys.argv[1:3])
