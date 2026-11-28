#!/usr/bin/env python3
"""Phase 2: cluster duplicate records and merge them.

Usage: phase2_dedupe.py WORKDIR   (reads records.json, writes merged.json,
dedupe-log.tsv, dedupe-review.tsv)

Rules (PLAN.md): (a) mrnumber, (b) doi -> merge.  (c) normalised title + year,
(d) normalised title, year ±1 -> merge only if the author last-name sets agree and the
title is not generic (≥ 20 alphanumerics); otherwise the pair goes to
dedupe-review.tsv and is NOT merged.
"""
import sys, json, re, collections, difflib
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from common import norm_title, split_authors, lastname, fold, year_of

IGNORE_CONFLICT = re.compile(r'^(bdsk-file-\d+|bdsk-url-\d+|date-modified|date-added)$')


class UF:
    def __init__(s, n): s.p = list(range(n))
    def f(s, x):
        while s.p[x] != x:
            s.p[x] = s.p[s.p[x]]; x = s.p[x]
        return x
    def u(s, a, b):
        a, b = s.f(a), s.f(b)
        if a != b: s.p[max(a, b)] = min(a, b)


def authset(r):
    out = []
    for a in split_authors(r['fields'].get('author', '')):
        l = re.sub(r'\b(jr|sr|ii|iii)\b\.?', '', fold(lastname(a)).lower())
        l = re.sub(r'[^a-z]', '', l)
        if l: out.append(l)
    return tuple(sorted(out))


def authors_agree(x, y):
    """Same number of authors and each sorted pair equal, contained, or ≥0.8 similar."""
    if len(x) != len(y):
        return False
    used = set()
    for a in x:
        for k, b in enumerate(y):
            if k not in used and (a == b or a in b or b in a or difflib.SequenceMatcher(None, a, b).ratio() >= 0.8):
                used.add(k); break
        else:
            return False
    return True


def titles_agree(a, b):
    return bool(a and b) and (a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.8)


def fieldcount(r):
    return sum(1 for k in r['fields'] if not IGNORE_CONFLICT.match(k))


def same_value(k, a, b):
    if k in ('title', 'author', 'journal', 'fjournal', 'booktitle'):
        return norm_title(a) == norm_title(b)
    if k == 'mrnumber':
        da, db = re.search(r'\d+', a), re.search(r'\d+', b)
        return bool(da and db and int(da.group()) == int(db.group()))
    if k == 'doi':
        return a.strip().lower() == b.strip().lower()
    if k == 'pages':
        return re.sub(r'\D+', '-', a).strip('-') == re.sub(r'\D+', '-', b).strip('-')
    return re.sub(r'\s+', ' ', a).strip() == re.sub(r'\s+', ' ', b).strip()


def main(wd):
    R = json.load(open(f'{wd}/records.json'))
    n = len(R); uf = UF(n); why = collections.defaultdict(set)
    for r in R:
        r['_nt'] = norm_title(r['fields'].get('title', '')); r['_y'] = year_of(r); r['_a'] = authset(r)
    def link(i, j, rule):
        uf.u(i, j); why[(min(i, j), max(i, j))].add(rule)
    review = []
    # (a), (b)
    for attr, rule in (('mr', 'mr'), ('doi', 'doi')):
        idx = collections.defaultdict(list)
        for i, r in enumerate(R):
            if r[attr]: idx[r[attr]].append(i)
        for v, ii in idx.items():
            for j in ii[1:]:
                if titles_agree(R[ii[0]]['_nt'], R[j]['_nt']) or not (R[ii[0]]['_nt'] and R[j]['_nt']):
                    link(ii[0], j, rule)
                else:
                    review.append((rule, 'same id, different titles', ii[0], j))
    # (c), (d)
    byt = collections.defaultdict(list)
    for i, r in enumerate(R):
        if r['_nt']: byt[r['_nt']].append(i)
    for t, ii in byt.items():
        for x in range(len(ii)):
            for y in range(x + 1, len(ii)):
                i, j = ii[x], ii[y]; a, b = R[i], R[j]
                if a['_y'] and b['_y']:
                    dy = abs(a['_y'] - b['_y'])
                    if dy > 1: continue
                    rule = 'title+year' if dy == 0 else 'title+year±1'
                else:
                    rule = 'title(no year)'
                if uf.f(i) == uf.f(j):
                    why[(i, j)].add(rule); continue
                # conflicting identifiers -> definitely different records
                if (a['mr'] and b['mr'] and a['mr'] != b['mr']) or (a['doi'] and b['doi'] and a['doi'] != b['doi']):
                    reason = 'different mr/doi'
                elif len(t) < 20 and not (a['_a'] and authors_agree(a['_a'], b['_a']) and rule == 'title+year'):
                    reason = 'generic/short title'
                elif a['_a'] and b['_a'] and not authors_agree(a['_a'], b['_a']):
                    reason = 'different authors'
                elif not (a['_a'] and b['_a']) and rule != 'title+year':
                    reason = 'missing authors and year not exact'
                else:
                    link(i, j, rule); continue
                review.append((rule, reason, i, j))
    # (e) fuzzy title, same first author + year (guarded)
    def guard_words(t):
        t = fold(t).lower()
        return (set(re.findall(r'\b(?:i{1,3}|iv|v|vi)\b', t)) |
                set(re.findall(r'erratum|correction|addendum|corrigendum|nachtrag|announcement', t)))
    blk = collections.defaultdict(list)
    for i, r in enumerate(R):
        if r['_a'] and r['_y'] and len(r['_nt']) >= 25: blk[(r['_a'][0] if len(r['_a']) == 1 else r['_a'], r['_y'])].append(i)
    for ii in blk.values():
        for x in range(len(ii)):
            for y in range(x + 1, len(ii)):
                i, j = ii[x], ii[y]; a, b = R[i], R[j]
                if uf.f(i) == uf.f(j) or a['_nt'] == b['_nt']: continue
                if difflib.SequenceMatcher(None, a['_nt'], b['_nt']).ratio() < 0.95: continue
                if (a['mr'] and b['mr'] and a['mr'] != b['mr']) or (a['doi'] and b['doi'] and a['doi'] != b['doi']):
                    continue
                if guard_words(a['fields'].get('title', '')) != guard_words(b['fields'].get('title', '')):
                    review.append(('fuzzy-title', 'part/erratum words differ', i, j)); continue
                link(i, j, 'fuzzy-title')
    seen, rv = set(), []
    for rule, reason, i, j in review:
        k = tuple(sorted((uf.f(i), uf.f(j))))
        if k[0] == k[1] or k in seen: continue
        seen.add(k); rv.append((rule, reason, i, j))
    review = rv
    clusters = collections.defaultdict(list)
    for i in range(n): clusters[uf.f(i)].append(i)
    merged, log = [], []
    for root, ii in sorted(clusters.items()):
        ii.sort(key=lambda i: (-fieldcount(R[i]), R[i]['source'] != 'papers', i))
        prim = R[ii[0]]
        fields = dict(prim['fields']); conflicts = []
        urls = [v for k, v in sorted(prim['fields'].items()) if k.startswith('bdsk-url-')]
        dates = [prim['fields'].get('date-added')] if prim['fields'].get('date-added') else []
        for j in ii[1:]:
            for k, v in R[j]['fields'].items():
                if k.startswith('bdsk-url-'):
                    if v not in urls: urls.append(v)
                    continue
                if k == 'date-added': dates.append(v); continue
                if k not in fields: fields[k] = v
                elif not IGNORE_CONFLICT.match(k) and not same_value(k, fields[k], v):
                    conflicts.append(f'{k} [{R[j]["old_key"]}]: {v}')
        for k in [k for k in fields if k.startswith('bdsk-url-') or k.startswith('bdsk-file-')]:
            del fields[k]
        for c, u in enumerate(urls, 1): fields[f'bdsk-url-{c}'] = u
        if dates: fields['date-added'] = min(dates)
        if conflicts: fields['bdsk-merge-conflicts'] = ' || '.join(conflicts)
        files, seen = [], set()
        for j in ii:
            for f in R[j]['files']:
                tag = f['md5'] or f['rel']
                if tag not in seen:
                    seen.add(tag); files.append(f)
        old_keys = list(dict.fromkeys(R[j]['old_key'] for j in ii))
        mrs = {R[j]['mr'] for j in ii if R[j]['mr']}; dois = {R[j]['doi'] for j in ii if R[j]['doi']}
        merged.append(dict(cid=len(merged), type=prim['type'], fields=fields, old_keys=old_keys,
                           sources=sorted({R[j]['source'] for j in ii}), members=[R[j]['id'] for j in ii],
                           mr=sorted(mrs)[0] if mrs else None, doi=sorted(dois)[0] if dois else None,
                           files=files))
        if len(ii) > 1:
            rules = sorted({r for x in ii for y in ii if x < y for r in why.get((x, y), ())})
            sim = min(difflib.SequenceMatcher(None, prim['_nt'], R[j]['_nt']).ratio() for j in ii[1:])
            flag = []
            if sim < 0.8: flag.append(f'TITLES-DIFFER({sim:.2f})')
            if len(mrs) > 1: flag.append('SEVERAL-MR')
            if len(dois) > 1: flag.append('SEVERAL-DOI')
            if conflicts: flag.append(f'{len(conflicts)}-field-conflicts')
            log.append((len(merged) - 1, ','.join(rules), ' '.join(flag), prim['old_key'],
                        ', '.join(R[j]['old_key'] for j in ii[1:]), len([f for f in files if f['exists']]),
                        prim['fields'].get('year', ''), prim['fields'].get('title', '')[:120]))
    with open(f'{wd}/dedupe-log.tsv', 'w') as f:
        f.write('cluster\trules\tflags\tkept\tmerged_in\tn_pdfs\tyear\ttitle\n')
        for row in log: f.write('\t'.join(map(str, row)).replace('\n', ' ') + '\n')
    with open(f'{wd}/dedupe-review.tsv', 'w') as f:
        f.write('rule\treason\tkey_a\tkey_b\tyear_a\tyear_b\tauthors_a\tauthors_b\ttitle_a\ttitle_b\n')
        for rule, reason, i, j in review:
            a, b = R[i], R[j]
            row = (rule, reason, a['old_key'], b['old_key'], a['fields'].get('year', ''), b['fields'].get('year', ''),
                   a['fields'].get('author', '')[:80], b['fields'].get('author', '')[:80],
                   a['fields'].get('title', '')[:100], b['fields'].get('title', '')[:100])
            f.write('\t'.join(re.sub(r'\s+', ' ', str(x)) for x in row) + '\n')
    for r in merged: pass
    json.dump(merged, open(f'{wd}/merged.json', 'w'), ensure_ascii=False, indent=0)
    c = collections.Counter(tuple(m['sources']) for m in merged)
    print(f'records in: {n}; merged records: {len(merged)}; clusters merged: {len(log)}; review pairs: {len(review)}')
    print('by source:', dict(c))
    print('rules:', collections.Counter(r for row in log for r in row[1].split(',')))
    print('flags:', collections.Counter(fl.split('(')[0] for row in log for fl in row[2].split() if not fl[0].isdigit()),
          'with conflicts:', sum('conflicts' in row[2] for row in log))
    print('review reasons:', collections.Counter(x[1] for x in review))


if __name__ == '__main__':
    main(sys.argv[1])
