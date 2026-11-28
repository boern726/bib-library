#!/usr/bin/env python3
"""Phase 3: assign keys LastnameYYYY / LastnameLastnameYYYY / LastnameEtAlYYYY (+a,b,… on
collision; every member of a colliding group gets a suffix, ordered by title).
No author -> editor; no editor -> first long title word. No year -> 'ND'.

Usage: phase3_keys.py WORKDIR   (reads merged.json; writes keyed.json, keymap.tsv, keymap.sed)
"""
import sys, json, re, collections, string
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from common import split_authors, lastname_key, year_of, norm_title, detex, fold

BARE_FIRST = False   # True: first of a colliding group keeps the bare key (Faran1982, Faran1982a, …)


def base_key(m):
    f = m['fields']
    names = split_authors(f.get('author', '')) or split_authors(f.get('editor', ''))
    names = [n for n in names if lastname_key(n) and n.lower() not in ('others', '{others}')]
    if not names:
        words = re.findall(r'[A-Za-z]{4,}', fold(detex(f.get('title', ''))))
        stem = words[0].capitalize() if words else 'Anon'
    elif len(names) == 1:
        stem = lastname_key(names[0])
    elif len(names) == 2:
        stem = lastname_key(names[0]) + lastname_key(names[1])
    else:
        stem = lastname_key(names[0]) + 'EtAl'
    y = year_of({'fields': f})
    return f'{stem}{y if y else "ND"}'


def suffixes():
    for c in string.ascii_lowercase: yield c
    for c in string.ascii_lowercase:
        for d in string.ascii_lowercase: yield c + d


def main(wd):
    M = json.load(open(f'{wd}/merged.json'))
    groups = collections.defaultdict(list)
    for m in M: groups[base_key(m)].append(m)
    for b, ms in groups.items():
        if len(ms) == 1:
            ms[0]['key'] = b; continue
        ms.sort(key=lambda m: (norm_title(m['fields'].get('title', '')), m['cid']))
        sfx = suffixes()
        for i, m in enumerate(ms):
            m['key'] = b if (BARE_FIRST and i == 0) else b + next(sfx)
    assert len({m['key'] for m in M}) == len(M)
    old = collections.defaultdict(set)
    for m in M:
        m['fields']['bdsk-old-key'] = ','.join(m['old_keys'])
        for k in m['old_keys']: old[k].add(m['key'])
    with open(f'{wd}/keymap.tsv', 'w') as f:
        f.write('old_key\tnew_key\tnote\n')
        for k in sorted(old, key=str.lower):
            note = 'AMBIGUOUS: old key used by several records' if len(old[k]) > 1 else ''
            for n in sorted(old[k]): f.write(f'{k}\t{n}\t{note}\n')
    # sed -E -f keymap.sed paper.tex  — replaces keys delimited by { , [space] }
    with open(f'{wd}/keymap.sed', 'w') as f:
        f.write('# usage: sed -E -i.bak -f keymap.sed file.tex   (BSD/GNU sed). Ambiguous old keys omitted.\n')
        for k in sorted(old, key=lambda k: -len(k)):
            if len(old[k]) != 1 or k == next(iter(old[k])): continue
            e = re.sub(r'([.^$*+?()\[\]{}|\\/&])', r'\\\1', k)
            f.write(f's/([{{,[:space:]]){e}([}},[:space:]])/\\1{next(iter(old[k]))}\\2/g\n')
    json.dump(M, open(f'{wd}/keyed.json', 'w'), ensure_ascii=False, indent=0)
    amb = sum(len(v) > 1 for v in old.values())
    c = collections.Counter(len(ms) for ms in groups.values())
    print(f'records: {len(M)}; old keys: {len(old)} (ambiguous: {amb}); collision groups: '
          f'{sum(v for k, v in c.items() if k > 1)}; no-year keys: {sum(m["key"].rstrip(string.ascii_lowercase).endswith("ND") for m in M)}')
    print('largest groups:', sorted(((len(ms), b) for b, ms in groups.items()), reverse=True)[:8])


if __name__ == '__main__':
    main(sys.argv[1])
