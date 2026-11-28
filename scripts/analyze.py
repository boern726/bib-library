#!/usr/bin/env python3
"""Inventory of Börn's two BibTeX libraries. Run on the Mac (device shell):
   python3 analyze.py ~/mnt/Papers/Mainbibliography.bib ~/mnt/SCV-Articles-old/MRbasenew.bib
"""
import re, os, sys, unicodedata
from collections import Counter

def entries(path):
    t = open(path, encoding='utf-8', errors='replace').read()
    out = []
    for m in re.finditer(r'@(\w+)\{([^,]+),(.*?)(?=\n@|\Z)', t, re.S):
        body = m.group(3)
        def fld(k):
            mm = re.search(r'\b' + k + r'\s*=\s*[{"](.*?)[}"],?\s*\n', body, re.S | re.I)
            return mm.group(1) if mm else ''
        out.append(dict(type=m.group(1), key=m.group(2).strip(), title=fld('title'),
                        year=fld('year'), doi=fld('doi'), mr=fld('mrnumber'),
                        local=fld('local-url'), bdsk=('bdsk-file' in body.lower()),
                        author=fld('author')))
    return out

def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]', '', s.lower())

def main(a, b):
    A, B = entries(a), entries(b)
    print(f"{a}: {len(A)} entries; bdsk-file {sum(e['bdsk'] for e in A)}; doi {sum(bool(e['doi']) for e in A)}; mr {sum(bool(e['mr']) for e in A)}")
    print(f"{b}: {len(B)} entries; local-url {sum(bool(e['local']) for e in B)}; doi {sum(bool(e['doi']) for e in B)}; mr {sum(bool(e['mr']) for e in B)}")
    base = os.path.dirname(b)
    ok = sum(os.path.exists(os.path.join(base, e['local'])) for e in B if e['local'])
    print(f"  trove local-url files present: {ok}")
    ta = {norm(e['title']) for e in A if e['title']}; tb = {norm(e['title']) for e in B if e['title']}
    print(f"title overlap: {len(ta & tb)}")
    da = {e['doi'].lower() for e in A if e['doi']}; db = {e['doi'].lower() for e in B if e['doi']}
    print(f"doi overlap: {len(da & db)}")
    print("Papers key styles:", Counter(re.sub(r'[0-9]+', '#', re.sub(r'[a-z]', 'a', e['key']))[:12] for e in A).most_common(5))
    print("Trove decades:", sorted(Counter(e['year'][:3] + '0s' for e in B if e['year']).items()))
    for root, label in ((os.path.dirname(a), 'Papers'), (base, 'Trove')):
        n = sum(len([f for f in fs if f.lower().endswith('.pdf')]) for _, _, fs in os.walk(root))
        print(f"{label}: {n} PDFs on disk")

if __name__ == '__main__':
    main(*sys.argv[1:3])
