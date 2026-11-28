#!/usr/bin/env python3
"""Phase 1: parse both bibs into work/records.json.

Usage: phase1_parse.py PAPERS_BIB TROVE_BIB MD5_TSV OUTDIR

MD5_TSV lines: md5 <TAB> size <TAB> path-relative-to-~/Documents (e.g. Papers/X/y.pdf),
produced on the Mac by md5inv.py. File paths in bdsk-file blobs / Local-Url are resolved
relative to the bib's folder and matched against the inventory (NFC-normalised).
"""
import sys, os, re, json, base64, plistlib, unicodedata, collections
import bibtexparser
from bibtexparser.model import DuplicateBlockKeyBlock

MAC_DOCS = '/Users/boern/Documents'
SOURCES = (('papers', 'Papers'), ('trove', 'SCV-Articles-old'))
nfc = lambda s: unicodedata.normalize('NFC', s)

# Known syntax breakages, fixed in memory only (source files are never touched).
FIXES = [(r'S\{\textasciitilde}ao', r'S\~{a}o')]


def decode_bdsk(blob):
    """relativePath from a BibDesk bdsk-file blob (new bplist dict or old NSKeyedArchiver)."""
    try:
        p = plistlib.loads(base64.b64decode(re.sub(r'\s', '', blob)))
    except Exception:
        return None
    if isinstance(p, dict) and 'relativePath' in p:
        return p['relativePath']
    objs = p.get('$objects', []) if isinstance(p, dict) else []
    for i, o in enumerate(objs):
        if isinstance(o, dict) and 'NS.keys' in o:
            keys = [objs[k.data if hasattr(k, 'data') else k] for k in o['NS.keys']]
            vals = [objs[v.data if hasattr(v, 'data') else v] for v in o['NS.objects']]
            d = dict(zip(keys, vals))
            if isinstance(d.get('relativePath'), str):
                return d['relativePath']
    return None


def localurl_rel(v, folder):
    v = v.strip()
    while v.startswith('{') and v.endswith('}'):
        v = v[1:-1].strip()
    if v.startswith('file://'):
        from urllib.parse import unquote, urlparse
        v = unquote(urlparse(v).path)
    pre = f'{MAC_DOCS}/{folder}/'
    if v.startswith(pre):
        return v[len(pre):]
    if v.startswith('/'):
        return None          # absolute path elsewhere (old Papers3/Dropbox) — kept as field only
    return v


def main(pbib, tbib, md5tsv, outdir):
    inv = {}
    for line in open(md5tsv, encoding='utf-8'):
        md5, size, path = line.rstrip('\n').split('\t')
        inv[nfc(path)] = (md5, int(size))
    records, stats = [], collections.Counter()
    for (src, folder), path in zip(SOURCES, (pbib, tbib)):
        text = open(path, encoding='utf-8').read()
        for a, b in FIXES:
            if a in text:
                text = text.replace(a, b); stats[f'{src}:syntax-fixes'] += 1
        lib = bibtexparser.parse_string(text)
        ents = list(lib.entries)
        for blk in lib.failed_blocks:
            if isinstance(blk, DuplicateBlockKeyBlock):
                ents.append(blk.ignore_error_block); stats[f'{src}:duplicate-key-kept'] += 1
            else:
                stats[f'{src}:unparsed'] += 1
                print('UNPARSED', src, blk.raw[:120].replace('\n', ' '), file=sys.stderr)
        for e in ents:
            fields = {}
            for f in e.fields:
                k = f.key.lower()
                if isinstance(f.value, str) and f.value.strip():
                    v = f.value
                    if k in ('author', 'editor', 'title'):
                        # Papers3 exported accents as "Forstneri v c" / "Fran c c oise"
                        v2 = re.sub(r"(\w) ([vuHkc]) (\w)(?: (?=[a-z]))?", r"\1\\\2{\3}", v)
                        if v2 != v:
                            stats[f'{src}:accent-repairs'] += 1; v = v2
                    fields[k] = v
            rels = []
            for k in sorted(fields):
                if k.startswith('bdsk-file-'):
                    r = decode_bdsk(fields[k])
                    if r: rels.append(r)
                    else: stats[f'{src}:bdsk-undecodable'] += 1
            if 'local-url' in fields:
                r = localurl_rel(fields['local-url'], folder)
                if r and r not in rels: rels.append(r)
            files = []
            for r in rels:
                rel = nfc(os.path.normpath(f'{folder}/{r}'))
                hit = inv.get(rel)
                files.append(dict(path=f'{MAC_DOCS}/{rel}', rel=rel, exists=bool(hit),
                                  md5=hit[0] if hit else None, size=hit[1] if hit else None))
            mr = re.search(r'(\d{3,})', fields.get('mrnumber', ''))
            records.append(dict(id=f'{src}:{e.key}:{len(records)}', source=src, old_key=e.key,
                                type=e.entry_type.lower(), fields=fields,
                                mr=str(int(mr.group(1))) if mr else None,
                                doi=fields.get('doi', '').strip().lower() or None,
                                files=files))
            stats[f'{src}:entries'] += 1
            stats[f'{src}:with-file'] += any(f['exists'] for f in files)
            stats[f'{src}:missing-file'] += sum(not f['exists'] for f in files)
    indexed = {f['rel'] for r in records for f in r['files'] if f['exists']}
    unindexed = sorted(p for p in inv if p not in indexed)
    stats['pdfs-on-disk'] = len(inv); stats['pdfs-indexed'] = len(indexed)
    stats['pdfs-unindexed'] = len(unindexed)
    os.makedirs(outdir, exist_ok=True)
    json.dump(records, open(f'{outdir}/records.json', 'w'), ensure_ascii=False, indent=0)
    with open(f'{outdir}/unindexed.tsv', 'w') as f:
        f.write('md5\tsize\tpath\n')
        for p in unindexed: f.write(f'{inv[p][0]}\t{inv[p][1]}\t{p}\n')
    for k, v in sorted(stats.items()): print(f'{k}: {v}')


if __name__ == '__main__':
    main(*sys.argv[1:5])
