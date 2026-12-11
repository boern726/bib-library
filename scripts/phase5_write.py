#!/usr/bin/env python3
"""Phase 5 (dry run part): write the merged bib and the copy plan.

Usage: phase5_write.py WORKDIR OUT_BIB
 - OUT_BIB: merged BibTeX, keys from phase 3, no bdsk-file blobs. Each record with a PDF
   gets local-url = path relative to ~/Documents/Library (where the .bib will live), so
   BibDesk can turn it into a linked file; further PDFs of the same record are listed in
   `bdsk-extra-files` (relative paths, ';'-separated). Legacy Papers3 local-url values are
   kept as `bdsk-old-local-url`.
 - WORKDIR/moves.tsv: md5, key, source, destination — COPY plan, nothing is executed here.
"""
import sys, json, re, os, collections
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from common import split_authors, lastname_key, detex, fold, year_of

LIB = '/Users/boern/Documents/Library'
FIRST = ['author', 'editor', 'title', 'journal', 'fjournal', 'booktitle', 'series', 'volume', 'number',
         'pages', 'year', 'month', 'publisher', 'address', 'edition', 'isbn', 'issn', 'doi', 'mrnumber',
         'mrclass', 'mrreviewer', 'zbl', 'eprint', 'eprinttype', 'eprintclass', 'url', 'note']
MONTHS = {'jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'}


MATH = [(r'\\(?:bar|overline)\s*\{?\s*\\partial\s*\}?|\{\\o\}verline\s*\\?partial', 'dbar'),
        (r'\\square', 'box'), (r'\\partial', 'd'), (r'\\(?:infty|infinity)', 'infinity'),
        (r'\\(?:sp|\^)', '^'), (r'\\sb', '_'),
        (r'\\(?:bf|rm|it|bold|Bbb|mathbb|mathcal|scr|cal|mathbf|mathrm)\b', ''),
        (r'\\([A-Za-z]+)', r'\1')]


def safe(s, n=70):
    def m(x):
        t = x.group(1)
        for a, b in MATH: t = re.sub(a, b, t)
        return re.sub(r'[{}\s]', '', t).replace('^', '').replace('_', '')
    s = re.sub(r'\$([^$]*)\$', m, s or '')
    s = fold(detex(s)).replace('/', '-').replace(':', ' -')
    s = re.sub(r'[\\?*"<>|{}$^_~]', '', s)
    s = re.sub(r'\s+', ' ', s).strip(' .-')
    if len(s) > n:
        s = s[:n].rsplit(' ', 1)[0]
    return s or 'untitled'


def folder_of(m):
    names = split_authors(m['fields'].get('author', '')) or split_authors(m['fields'].get('editor', ''))
    l = lastname_key(names[0]) if names else ''
    return l or '_NoAuthor'


def arxiv_fields(aid):
    aid = re.sub(r'v\d+$', '', aid)
    m = re.match(r'([a-z\-]+)(\.[A-Z]{2})?/(\d{7})$', aid)
    if m:   # old style math.CV/0412504 -> eprint math/0412504, class math.CV
        return {'eprint': f'{m.group(1)}/{m.group(3)}', 'eprinttype': 'arxiv',
                **({'eprintclass': m.group(1) + m.group(2)} if m.group(2) else {})}
    return {'eprint': aid, 'eprinttype': 'arxiv'}


def apply_single_pdf(M, wd):
    """One linked PDF per record: work/multi-pdf-plan.tsv + work/manual.json. Returns {key: [superseded files]}."""
    man = json.load(open(f'{wd}/manual.json')) if os.path.exists(f'{wd}/manual.json') else {}
    byk = {m['key']: m for m in M}
    for sp in man.get('split', []):
        src = byk[sp['from']]
        f = next(f for f in src['files'] if f['exists'] and f['path'].endswith(sp['path']))
        src['files'] = [g for g in src['files'] if g is not f]
        new = dict(cid=-1, key=sp['new']['key'], type=sp['new']['type'], fields=dict(sp['new']['fields']),
                   old_keys=[], sources=['manual'], files=[f], mr=None, doi=None)
        M.append(new); byk[new['key']] = new
    plan = {}
    if os.path.exists(f'{wd}/multi-pdf-plan.tsv'):
        for l in list(open(f'{wd}/multi-pdf-plan.tsv', encoding='utf-8'))[1:]:
            key, kind, aid, flags, keep, sup = l.rstrip('\n').split('\t')
            plan[key] = (keep.split(' [')[0], aid)
    for k, path in man.get('keep', {}).items():
        plan[k] = (path, plan.get(k, ('', ''))[1])
    superseded = {}
    for m in M:
        fs, seen = [], set()
        for f in m['files']:
            if f['exists'] and f['md5'] not in seen:
                seen.add(f['md5']); fs.append(f)
        if m['key'] in plan:
            path, aid = plan[m['key']]
            if aid and 'eprint' not in m['fields']:
                m['fields'].update(arxiv_fields(aid))
            if len(fs) > 1:
                keep = next((f for f in fs if path and f['path'].endswith(path)), fs[0])
                superseded[m['key']] = [f for f in fs if f is not keep]
                m['files'] = [keep] + [f for f in m['files'] if not f['exists']]
    left = [m['key'] for m in M if len({f['md5'] for f in m['files'] if f['exists']}) > 1]
    if left: print('WARNING: still several PDFs:', left)
    return superseded


def main(wd, out):
    M = json.load(open(f'{wd}/keyed.json'))
    superseded = apply_single_pdf(M, wd)
    used, moves = set(), []
    for k, fs in sorted(superseded.items()):
        for f in fs:
            rel = f'_superseded/{k} - {os.path.basename(f["path"])}'
            if not rel.lower().endswith('.pdf'): rel += '.pdf'
            moves.append((f['md5'], k, f['path'], f'{LIB}/{rel}'))
    for m in sorted(M, key=lambda m: m['key']):
        y = year_of(m); base = f'{folder_of(m)}/{y if y else "ND"} - {safe(m["fields"].get("title", ""))}'
        rels, seen = [], set()
        for f in m['files']:
            if not f['exists'] or f['md5'] in seen: continue
            seen.add(f['md5'])
            stem = base if not rels else f'{base} ({len(rels) + 1})'
            if stem.lower() + '.pdf' in used: stem = f'{stem} [{m["key"]}]'
            rel = stem + '.pdf'; used.add(rel.lower()); rels.append(rel)
            moves.append((f['md5'], m['key'], f['path'], f'{LIB}/{rel}'))
        m['_rels'] = rels
    with open(out, 'w', encoding='utf-8') as o:
        o.write('%% Merged library (Papers + SCV-Articles-old), generated by bib-library/scripts.\n'
                '%% Saved with string encoding Unicode (UTF-8)\n\n')
        for m in sorted(M, key=lambda m: m['key'].lower()):
            f = dict(m['fields'])
            if 'local-url' in f: f['bdsk-old-local-url'] = f.pop('local-url')
            if m['_rels']:
                f['local-url'] = m['_rels'][0]
                if len(m['_rels']) > 1: f['bdsk-extra-files'] = '; '.join(m['_rels'][1:])
            keys = [k for k in FIRST if k in f] + sorted(k for k in f if k not in FIRST)
            o.write(f'@{m["type"]}{{{m["key"]},\n')
            for k in keys:
                v = f[k].strip()
                val = v if (k == 'month' and v.lower() in MONTHS) else '{' + v + '}'
                o.write(f'\t{k} = {val},\n')
            o.write('}\n\n')
    with open(f'{wd}/moves.tsv', 'w') as o:
        o.write('md5\tkey\tsource\tdestination\n')
        for r in moves: o.write('\t'.join(r) + '\n')
    print(f'wrote {len(M)} entries to {out}; copy plan: {len(moves)} PDFs, '
          f'{len({d.rsplit("/", 2)[-2] for *_, d in moves})} folders; superseded: {sum(map(len, superseded.values()))} PDFs '
          f'from {len(superseded)} records; arXiv ids added: {sum("eprint" in m["fields"] for m in M)}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
