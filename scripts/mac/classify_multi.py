#!/usr/bin/env python3
"""Run on the Mac. For every record with more than one distinct PDF, decide which one to link.

Usage: python3 scripts/mac/classify_multi.py work/keyed.json work/multi-pdf-plan.tsv

Per PDF: arXiv id on page 1 (or in the file name), text layer size, page count,
producer, and user annotations (highlights/notes/ink — link annotations don't count).
Rules: arXiv + published -> keep published, record arXiv id; otherwise prefer a real text
layer, then the larger text, then the larger file. If a PDF that would be dropped carries
annotations, the record is flagged CHECK instead. Nothing is moved by this script.
"""
import sys, json, re, subprocess, os, zlib

ARXIV = re.compile(r'arXiv:\s?((?:\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})(?:v\d+)?)')
ARXIV_NAME = re.compile(r'(\d{4}\.\d{4,5})(v\d+)?|arxiv', re.I)
USER_ANNOT = re.compile(rb'/Subtype\s*/(Highlight|Text|Ink|FreeText|Underline|StrikeOut|Squiggly|Square|Circle|Polygon|PolyLine|Caret)\b')


def annotations(path):
    """Count user annotations; also looks inside Flate-compressed object streams."""
    data = open(path, 'rb').read()
    n = len(USER_ANNOT.findall(data))
    if n == 0 and b'/ObjStm' in data:
        for m in re.finditer(rb'stream\r?\n', data):
            end = data.find(b'endstream', m.end())
            if end < 0: break
            try:
                n += len(USER_ANNOT.findall(zlib.decompress(data[m.end():end])))
            except Exception:
                pass
    return n


def info(path):
    r = dict(path=path, size=os.path.getsize(path))
    try:
        t = subprocess.run(['pdftotext', '-l', '1', '-enc', 'UTF-8', path, '-'], capture_output=True, timeout=30).stdout.decode('utf-8', 'replace')
        i = subprocess.run(['pdfinfo', path], capture_output=True, timeout=30).stdout.decode('utf-8', 'replace')
    except Exception:
        t, i = '', ''
    r['chars'] = len(re.sub(r'\s', '', t))
    m = re.search(r'Pages:\s+(\d+)', i); r['pages'] = int(m.group(1)) if m else 0
    m = re.search(r'Producer:\s+(.*)', i); r['producer'] = (m.group(1).strip() if m else '')[:40]
    m = ARXIV.search(t)
    r['arxiv'] = m.group(1) if m else None
    r['arxiv_like'] = bool(r['arxiv'] or ARXIV_NAME.search(os.path.basename(path)))
    r['annots'] = annotations(path)
    return r


def main(keyed, out):
    M = json.load(open(keyed))
    rows = []
    for m in M:
        fs, seen = [], set()
        for f in m['files']:
            if f['exists'] and f['md5'] not in seen:
                seen.add(f['md5']); fs.append(f)
        if len(fs) < 2: continue
        I = [info(f['path']) for f in fs]
        pub = [x for x in I if not x['arxiv_like']]
        arx = [x for x in I if x['arxiv_like']]
        if pub and arx:
            kind = 'arxiv+published'
            pool = pub
        elif arx and not pub:
            kind = 'arxiv-only (several versions)'
            pool = arx
        else:
            kind = 'same version, several copies'
            pool = I
        keep = max(pool, key=lambda x: (x['chars'] > 200, x['chars'], x['size']))
        drop = [x for x in I if x is not keep]
        aid = next((x['arxiv'] for x in I if x['arxiv']), None)
        flags = []
        if any(x['annots'] for x in drop): flags.append('CHECK: dropped copy has annotations')
        if keep['chars'] <= 200: flags.append('kept copy has no text layer')
        if any(abs(x['pages'] - keep['pages']) > 3 for x in drop if x['pages'] and keep['pages']):
            flags.append('page counts differ a lot')
        def d(x): return f"{x['path']} [{x['pages']}p, {x['chars']}ch, {x['annots']}ann, {x['producer']}]"
        rows.append((m['key'], kind, aid or '', '; '.join(flags), d(keep), ' || '.join(d(x) for x in drop)))
    with open(out, 'w') as o:
        o.write('key\tkind\tarxiv_id\tflags\tkeep\tsupersede\n')
        for r in rows: o.write('\t'.join(r) + '\n')
    from collections import Counter
    print(len(rows), Counter(r[1] for r in rows), 'with arXiv id:', sum(bool(r[2]) for r in rows),
          'CHECK:', sum('CHECK' in r[3] for r in rows), 'no text kept:', sum('no text' in r[3] for r in rows),
          'pages differ:', sum('page counts' in r[3] for r in rows))


if __name__ == '__main__':
    main(*sys.argv[1:3])
