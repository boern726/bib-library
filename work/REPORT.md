# Progress report

## 2026-11-28 — phases 1–3 (session in the cloud, Mac linked)

**Phase 0 (backup): not done.** The session could not get access to `~/Documents` (only
`Papers` and `SCV-Articles-old` are connected), so no copy to `~/Documents/_bib-backup-…`
was made. Phases 1–3 only *read* the two folders; the one thing written on the Mac is a
scratch folder `SCV-Articles-old/_bib-work/` (checksum inventory). Phase 5 (moves) must not
start before a backup / Time Machine snapshot is confirmed.

**Phase 1 (parse).** `scripts/phase1_parse.py` → `work/records.json`, `work/unindexed.tsv`.
Papers: 1,225 entries (+1 `@comment`); trove: 1,892. bibtexparser v2 with three repairs:
duplicate key `cite-key` (Papers) and `MR0220171` (trove) kept as separate records;
`Tumanov:1997hx` has a broken booktitle (`S\{\textasciitilde}ao` → `S\~{a}o`, in memory
only); 6 Papers3-mangled accents (`Forstneri v c` → `Forstneri\v{c}`).
PDF inventory (`scripts/mac/md5inv.py`, `work/md5.tsv`): **7,091 PDFs, not 5,119** — 1,972
are PDFs without a `.pdf` extension (mostly trove `SCV-Books-byMR/MR…` and Dropbox
"conflicted copy" files). 2,859 are linked from a record, **4,232 are not** (2,185 distinct
md5s among them). 116 links dangle: old Dropbox/Papers-era paths whose folders are now empty,
plus a few into Mail Downloads / iCloud / Downloads.

**Phase 2 (dedupe).** `scripts/phase2_dedupe.py` → `work/merged.json`, `dedupe-log.tsv`
(197 clusters merged), `dedupe-review.tsv` (22 pairs *not* merged — please skim).
3,117 records → **2,917** (159 merge Papers+trove). Rules: title+year 176, MR 23,
title+year±1 14 (arXiv vs journal), DOI 8, guarded fuzzy title 4, title without year 3.
Titles are compared markup-blind (`$bf C^n$` = `{${\bf C}\sp n$}`, `∂̄` = `\overline\partial`).
MR/DOI matches with different titles are not merged (one DOI is the whole *Contemporary
Mathematics* series DOI). Conflicting field values are never dropped: they go into
`bdsk-merge-conflicts` (189 records; mostly journal abbreviation vs full name and legacy
Papers3 `local-url`/`file` paths). 130 records now carry more than one distinct PDF.

Review list highlights: 10 same-title pairs with different MR numbers (announcement vs
paper, e.g. Bedford–Taylor 1976/77 ×3); several Papers3 junk records whose "title" is a
journal name (*The Journal of Geometric Analysis*, *Monatshefte*), `DIPLOMARBEIT`, `Pang`,
`bcp3419`, `Analytic_positive`.

**Phase 3 (keys).** `scripts/phase3_keys.py` → `work/keyed.json`, `keymap.tsv`,
`keymap.sed` (`sed -E -i.bak -f keymap.sed paper.tex`). 2,917 unique keys, all
`[A-Za-z]+(YYYY|ND)[a-z]*`. 327 collision groups; **every** member of a collision group gets
a suffix (`Ohsawa1991a…g`), ordered by title — set `BARE_FIRST = True` in the script if
the first one should stay bare. 40 keys have no year (`…ND`), 13 records have neither
author nor title (`AnonNDa…m`, Papers3 debris). Old keys are in `bdsk-old-key`; the only
ambiguous old key is `cite-key`.

Identifiers after merge: MR 2,005, DOI 485, neither 601; 912 Papers-only records lack an MR
number (→ phase 4).

**Phase 4 (enrich): blocked.** `api.crossref.org` is unreachable both from the Mac shell
and from the cloud container (2026-11-28).
