#!/usr/bin/env python3
"""Phase 6 (dry run): unindexed PDFs.
Usage: phase6_match.py WORKDIR P6_TEXT_JSON
Reads keyed.json, unindexed.tsv; writes duplicates.tsv (byte-identical to a linked PDF),
unindexed-matches.tsv (distinct PDF matched to an existing record: MR number in file name,
DOI in text, author_year_Title file name, or record title found on page 1-2), and
unmatched.tsv (file + first lines; candidates for ~/Documents/Library/_unmatched/)."""
import sys, json, re, os, collections
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from common import norm_title, fold, split_authors, lastname, year_of

def main(wd, tj):
    M = json.load(open(f'{wd}/keyed.json')); T = json.load(open(tj))
    by_mr = {str(int(m['mr'])): m for m in M if m['mr']}
    by_doi = {m['doi']: m for m in M if m['doi']}
    titles = [(norm_title(m['fields'].get('title', '')), m) for m in M]
    titles = [(t, m) for t, m in titles if len(t) >= 20]
    idx = {f['md5']: m['key'] for m in M for f in m['files'] if f['exists']}
    U = [l.rstrip('\n').split('\t') for l in open(f'{wd}/unindexed.tsv')][1:]
    with open(f'{wd}/duplicates.tsv', 'w') as f:
        f.write('md5\tpath\tduplicate_of_key\n')
        for md5, size, p in U:
            if md5 in idx: f.write(f'{md5}\t{p}\t{idx[md5]}\n')
    paths = collections.defaultdict(list)
    for md5, size, p in U:
        if md5 not in idx: paths[md5].append(p)
    matches, unmatched = [], []
    for md5, ps in paths.items():
        t = T.get(md5, {}).get('text', ''); name = ' '.join(os.path.basename(p) for p in ps)
        hit = None
        for mr in re.findall(r'MR0*(\d{4,})', name):
            if mr in by_mr: hit = (by_mr[mr], 'mr-in-filename'); break
        if not hit:
            for d in re.findall(r'\b10\.\d{4,9}/[^\s"<>]+', t):
                d = d.rstrip('.,;)').lower()
                if d in by_doi: hit = (by_doi[d], 'doi-in-text'); break
        if not hit:
            nt = norm_title(t.split('\f')[0][:1500]); nn = norm_title(re.sub(r'([a-z])([A-Z])', r'\1 \2', name))
            best = None
            for tt, m in titles:
                src = 'title-in-filename' if tt[:40] in nn else ('title-in-text' if tt in nt else None)
                if not src: continue
                au = [fold(lastname(a)).lower() for a in split_authors(m['fields'].get('author', ''))]
                y = year_of(m)
                ok = (au and any(a and a in (nt + nn) for a in au)) or (y and str(y) in t + name)
                if ok and (not best or len(tt) > len(best[0])): best = (tt, m, src)
            if best: hit = (best[1], best[2])
        if hit:
            m, how = hit
            fy = re.findall(r'_((?:19|20)\d\d)_', name); y = year_of(m)
            conf = 'high' if how in ('mr-in-filename', 'doi-in-text') else 'medium'
            if fy and y and abs(int(fy[0]) - y) > 1: conf = 'CHECK (file-name year differs)'
            matches.append((md5, ps[0], len(ps), m['key'], how, conf, any(f['exists'] for f in m['files'])))
        else:
            first = ' / '.join(l.strip() for l in t.splitlines() if l.strip())[:300]
            unmatched.append((md5, ps[0], len(ps), first or '(no text layer — scanned?)'))
    with open(f'{wd}/unindexed-matches.tsv', 'w') as f:
        f.write('md5\tpath\tn_copies\tkey\tmethod\tconfidence\trecord_already_has_pdf\n')
        for r in matches: f.write('\t'.join(map(str, r)) + '\n')
    with open(f'{wd}/unmatched.tsv', 'w') as f:
        f.write('md5\tpath\tn_copies\tfirst_lines\n')
        for r in unmatched: f.write('\t'.join(re.sub(r'[\t\n]', ' ', str(x)) for x in r) + '\n')
    print(f'unindexed files {len(U)}: identical to a linked PDF {sum(md5 in idx for md5, _, _ in U)}; '
          f'distinct others {len(paths)}: matched {len(matches)} '
          f'{dict(collections.Counter(r[4] for r in matches))}, of which to records without PDF '
          f'{sum(not r[6] for r in matches)}; unmatched {len(unmatched)} '
          f'(no text: {sum("no text" in r[3] for r in unmatched)})')

if __name__ == '__main__':
    main(*sys.argv[1:3])
