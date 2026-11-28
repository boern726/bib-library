# bib-library — merge and clean Börn's two BibTeX libraries

Owner: Börn (B. Lamel). Written 2026-11-21 as the brief for a fresh session.
**This work runs on Börn's Mac** (the PDFs live there) — the session must be linked
to the computer with these two folders connected:

- `~/Documents/Papers` — BibDesk library. `Mainbibliography.bib` (1,226 entries;
  1,077 with `bdsk-file` links, 493 with DOI; keys mixed: Papers3-style
  `Huang:2001gfa` and 137 `MR…` keys). PDFs in `Papers/<Author>/<Title>.pdf`
  (1,059 files) plus **105 loose PDFs at the top level with no record**.
- `~/Documents/SCV-Articles-old` — old trove. `MRbasenew.bib` (1,892 entries,
  **all** MR-keyed with `mrnumber`, 0 DOIs; `Local-Url` = relative path, 1,888 of
  them exist). 4,060 PDFs in total, i.e. **≈2,100 PDFs without a record**, mostly
  in `SCV-Articles-ordered/<Letter>/author_year_Title.pdf` (likely duplicates of
  the MR-keyed ones). `MRbase3.bib`, `bibtex_papers.bib` are copies of the same
  1,906-entry export.
- Overlap between the two: 147 titles, 0 DOIs. Combined ≈ 2,970 distinct records,
  ≈ 13 GB of PDFs.

`scripts/analyze.py` reproduces these numbers; run it first and after each phase.

## Decisions already taken (Börn, 2026-11-21)
- Merge into **one** library, one `.bib`, one key scheme.
- Keys: `LastnameYYYY`, two authors `LastnameLastnameYYYY`, three+ `LastnameEtAlYYYY`,
  suffix `a,b,…` on collision. ASCII only (strip accents: Forstnerič → Forstneric).
  Same convention as his research repos (`refs/refs.bib`), so `\cite{Faran1982}` works
  everywhere. Old keys preserved in a `bdsk-old-key` field (comma-separated if several).
- Keep `mrnumber`, `doi`, `zbl` as fields. Never drop a field that has content.
- Files: `~/Documents/Library/<Lastname>/<YYYY> - <short title>.pdf`, relative
  `bdsk-file` links made by BibDesk's AutoFile — do not hand-craft `bdsk-file`
  base64 blobs.
- The `.bib` lives in this git repo; **PDFs are not committed** (13 GB). Backup of
  the PDFs is Time Machine / iCloud, not git.

## Phases (each ends with `analyze.py`, a commit, and a one-paragraph report)
0. **Backup.** `cp -a` both folders to `~/Documents/_bib-backup-YYYYMMDD/` (or confirm
   a Time Machine snapshot exists). Nothing below starts without this.
1. **Parse + normalise** both bibs into one JSON (`work/records.json`): one record per
   entry with source, old key, fields, resolved absolute file path(s), file exists?
   Use `bibtexparser` (v2) or a tolerant hand parser — the trove has one broken entry
   (`\def\cprime` in the key).
2. **Dedupe.** Match on (a) `mrnumber`, (b) `doi`, (c) normalised title + year
   (ASCII-folded, alphanumerics only), (d) normalised title alone with a year ±1.
   For each cluster keep the record with the most non-empty fields; union the rest;
   keep *all* distinct PDFs (different md5) as `bdsk-file-1`, `-2`. Write every
   merge decision to `work/dedupe-log.tsv` for Börn to skim. Ambiguous (c)/(d)
   matches with different authors → `work/dedupe-review.tsv`, do not merge.
3. **Keys.** Assign new keys per the scheme; write `work/keymap.tsv` (old → new).
   Also emit `work/keymap.sed` so old `.tex` files can be migrated if ever needed.
4. **Enrich.** DOIs via Crossref `works?query.bibliographic=` (title + first author +
   year; accept only if normalised title similarity ≥ 0.9 and year matches). MR numbers
   for the Papers side: MathSciNet needs Börn's Uni login — leave a list
   `work/needs-mr.tsv` for him, or use the built-in browser with him present.
5. **Write the merged bib** (`Mainbibliography.bib` in the repo; copy to
   `~/Documents/Library/`) and **move PDFs** into the new layout with a dry-run first
   (`work/moves.tsv`), then for real. Never delete; sources stay until Börn says.
   Then open in BibDesk, run AutoFile once to regenerate `bdsk-file` links, save.
6. **Unindexed PDFs** (≈2,100 trove + 105 Papers): md5 against indexed PDFs first
   (most will be duplicates → `work/duplicates.tsv`). For the rest, `pdftotext -l 1`,
   extract title-like lines / DOI regex / "MR" numbers, match to the merged bib, then
   Crossref. Matches → new records; no match → `~/Documents/Library/_unmatched/`
   with a `README.tsv` (file, first lines) for Börn.
7. **Report**: counts before/after, what's in `_unmatched`, what needs MR numbers.

## Rules
- Dry-run every destructive step (moves) and show Börn the TSV before executing.
- Nothing is deleted in this project; "cleanup" = move to `_duplicates/` or `_unmatched/`.
- Don't touch `~/Documents/Papers/Mainbibliography.bib` in place; BibDesk may have it open.
  Write to the repo / `~/Documents/Library/` and let Börn switch BibDesk over.
- Crossref is reachable from the cloud container? Unknown — it was *not* on the
  allowlist on 2026-11-21 from the sphere-maps session. Try from the Mac shell first;
  if neither works, phase 4 waits.

## Model note
Phases 0–3, 5, 7 are mechanical: Sonnet is fine. Phases 2 (conflict review) and 6
(matching unindexed PDFs) benefit from a stronger model or from Börn in the loop.
