#!/usr/bin/env python3
"""Run on the Mac (device shell, folders mounted under ~/mnt). Resumable: appends to
SCV-Articles-old/_bib-work/md5.tsv (md5 <TAB> size <TAB> path) and stops after ~160 s;
rerun until it prints 'complete'. Counts .pdf files and extensionless files that start
with %PDF- (there are ~2,000 of those in the trove)."""
import os, hashlib, time, sys
os.chdir(os.path.expanduser('~/mnt'))
out = 'SCV-Articles-old/_bib-work/md5.tsv'
done = set()
if os.path.exists(out):
    done = {l.split('\t')[2].rstrip('\n') for l in open(out, encoding='utf-8')}
t0 = time.time(); n = 0
with open(out, 'a', encoding='utf-8') as f:
    for root in ('Papers', 'SCV-Articles-old'):
        for d, ds, fs in os.walk(root):
            ds[:] = [x for x in ds if x != '_bib-work']
            for fn in fs:
                p = os.path.join(d, fn)
                if not fn.lower().endswith('.pdf'):
                    try:
                        with open(p, 'rb') as g:
                            if g.read(5) != b'%PDF-': continue
                    except OSError:
                        continue
                if p in done: continue
                h = hashlib.md5()
                with open(p, 'rb') as g:
                    for b in iter(lambda: g.read(1 << 20), b''): h.update(b)
                f.write(f"{h.hexdigest()}\t{os.path.getsize(p)}\t{p}\n"); n += 1
                if time.time() - t0 > 160:
                    print('partial', n, len(done) + n); sys.exit()
print('complete', n, len(done) + n)
