# Progress report

## 2026-11-28 — phases 1–3 (session in the cloud, Mac linked)

**Phase 0 (backup): done 2026-11-28 10:40** — `~/Documents/_bib-backup-20261128/` (13 GB,
`rsync -a` of both folders). Verified: file counts equal (Papers 13,260, trove 5,992), all
7,091 PDF md5s match. Only folder timestamps and symlink modes differ (not settable through the
mount). Note: 48 trove "conflicted copy" entries in `SCV-Articles-byMR/` are *symlinks* into
`SCV-Articles-ordered/`, not real copies.

*Earlier note:* **Phase 0 (backup) was initially not done.** The session could not get access to `~/Documents` (only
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

**Phase 5 (dry run only).** `scripts/phase5_write.py` → `Mainbibliography.bib` (2,917
entries; re-parses cleanly) and `work/moves.tsv` — a **copy** plan for 2,841 PDFs into 749
first-author folders, `Library/<Lastname>/<YYYY> - <short title>.pdf` (math made readable:
`dbar`, `Cn`, `Ainfinity`). Nothing was copied: no backup yet and no access to
`~/Documents/Library`. Linking: the bib carries `local-url` (relative to `~/Documents/Library`)
instead of `bdsk-file` blobs; further PDFs of a record are listed in `bdsk-extra-files`.
**Assumption to test first:** that BibDesk converts `local-url` to a linked file on open
(try a 3-entry excerpt before switching over). Legacy Papers3 `local-url`s are kept as
`bdsk-old-local-url`.

**Phase 6 (dry run).** `scripts/phase6_match.py` → `duplicates.tsv`, `unindexed-matches.tsv`,
`unmatched.tsv`. Of the 4,232 unlinked PDFs, **3,842 are byte-identical to a linked PDF**
(→ `_duplicates/` candidates). The remaining **281 distinct PDFs**: 62 matched to an existing
record (MR in file name 6, DOI 5, title in file name 10, title near the top of page 1 41;
11 of these give a PDF to a record that had none; 1 flagged CHECK); **219 unmatched**
(39 have no text layer; 44 show an arXiv id on page 1). These need Crossref/arXiv to become
new records.

**Network (2026-11-28):** api.crossref.org, export.arxiv.org, api.openalex.org, zbmath.org all
unreachable from both the Mac shell and the cloud container.

## 2026-12-11 — one PDF per record, phase 5 executed

- `scripts/mac/classify_multi.py` → `work/multi-pdf-plan.tsv` for the 130 records with several
  PDFs (20 arXiv+published → published kept; 6 two arXiv-stamped copies; 104 copies of the
  same version → text layer / larger file kept). No dropped copy had user annotations.
- Börn's decisions in `work/manual.json`: KolarLamel2015 → the 42-page published `2015.pdf`;
  Zaitsev2006 → the published scan; `Papers/H ormander/1990.pdf` is the Van Nostrand 1st
  edition (= trove `SCV-Books-byMR/MR0203075`) → new record `Hormander1966`.
- arXiv ids read from page 1 written as `eprint`/`eprinttype`/`eprintclass`.
- **Executed** (`scripts/mac/do_copy.py`, copies — sources untouched): 2,710 linked PDFs into
  `~/Documents/Library/<Lastname>/`, 131 superseded copies into `Library/_superseded/`, all
  md5-verified; `~/Documents/Library/Mainbibliography.bib` (2,918 entries), every `local-url`
  resolves. 5.0 GB (APFS clones).
