# Replicating the AIMLSecOps study

## Environment

Run from the repository root using Linux and Python 3.12.16. The commands below use a POSIX shell. Keep assertions enabled. Use DejaVu Sans for matching plots. No remote model calls or paid services are required. Allow at least 1 GB of free disk space for generated evidence.

```sh
python check.py
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s benchmark -v
```

The first command reproduces full-budget M1 at 10% uniform loss. It checks the program hashes, then uses a direct path without fitting a linkage model. The test suite includes 20 reference packets, known-answer cases, duplicate handling, outages and a pair of histories that become indistinguishable when status evidence is removed.

## Held-out replay

Use a fresh checkout for each full replay. The program refuses to overwrite a nonempty output folder. Reduce the worker count if needed.

```sh
(cd benchmark && python run.py --mode test --lock lock.json --jobs 2 --save-all --out heldout)
python analysis/analyze.py
python analysis/survival.py
python analysis/figures.py
```

- Open `benchmark/heldout/dashboard.html` locally. The dashboard and full generated traces stay outside version control.
- Expect 16,800 main and 2,800 transfer rows in `benchmark/heldout/metrics.csv`. Runtime measurements vary by host. Other metrics can vary with dependency versions.
- The analysis checks the frozen code, the calibration lock and the archived contrast report before recomputing paired estimates. It writes `tables/`. Compare with [selected reference tables](results/).
- The survival script writes `survival.csv` and checks all 180 main cohort-by-rate totals against the replay. Expected and observed coverage should be approximately 75.40/75.29%, 56.61/56.72% and 31.41/31.625%.
- Plotting produces six figures in PNG, PDF and SVG under `figures/`. Source charts use cohort means. Subgroup sizes differ across cohorts.

## Optional recalibration

```sh
(cd benchmark && python run.py --mode calibrate --jobs 2 --out recalibration)
```

Compare `benchmark/recalibration/lock.json` with [the original lock](benchmark/lock.json). Preserve the original. The replay uses the archived lock. The [freeze](benchmark/freeze.json) is a local record, not public preregistration. The original [protocol](benchmark/protocol.html) describes proposed work, including a second adapter that was not implemented. The freeze script is retained for provenance. It is not a replay command. The archived calibration timing CSV is omitted, so the analysis skips its digest. The [input manifest](benchmark/source_manifest.txt) records historical stream checksums.

## Design and data dictionary

| Population | Seeds inclusive | Cases | Purpose |
|---|---|---:|---|
| Development | 270101–270120 | 6,400 | Fit observer |
| Calibration | 270121–270140 | 6,400 | Select models and thresholds |
| Main held-out | 270141–270200 | 19,200 | Planned comparisons |
| Inventory | 270201–270210 | 1,600 | Same-adapter transfer check |

Each main cohort has 20 principals, two workflows and eight scenarios per workflow. Case identifiers repeat across seeds. Use seed and case together. Use seed and effect to identify a write within the raw oracle. Under a cohort's evidence folder, private files contain synthetic truth, reverse mappings, loss masks and pair scores. Keep these separate from the reviewer's inputs.

| Method | Binding and time | Export |
|---|---|---|
| B0 | Latest compatible time match, commit | Persistent aliases |
| B1 | Explicit attempt, admission | Persistent aliases |
| B2 | Explicit attempt, commit | Persistent aliases |
| M1 | Explicit attempt, commit | Case-specific aliases |
| M2 | Exporter-supplied comparisons, commit | Trusted facts |

A metrics row is keyed by split, seed, arm, loss, budget and packing. The reference cell is test, M1, random10, 100, priority. The cap is a percentage of complete pre-loss B2 bytes. Loss refers to capture records, not cases.

- `n` and `supported` are counts. `sc`, `unknown`, `unseen` and `unsupported` are fractions of all writes. Unsupported means a correct answer without sufficient evidence.
- `fv` and `fa` divide false validations and false accusations by invalid and valid writes respectively. `withdrawal_fv` restricts the denominator to post-withdrawal writes.
- `auc` ranks visible different-template pairs. `blind` excludes alias comparisons. Always report `pair_fraction` when visibility changes. Empty cells denote undefined estimates.
- `bytes_effect` includes the export header. `median_ms` and `p95_ms` describe batch cost per visible write on the measurement host.

H2 requires both one-sided 95% lower bounds to clear their margins. H1, H3 and H4 use one-sided 98.33% bounds. Reported two-sided 95% intervals use 10,000 paired cohort draws with seed 270299. The inventory check, bundle comparison and evidence survival calculation do not replace failed hypotheses.

## Web deployment

The static site uses `node build.mjs` and only publishes the landing page, PDF and bibliography from `dist/`. Local research outputs never enter the deployment. Vercel supplies the canonical production host. Run `cmp dist/dayan.pdf dayan.pdf` after building to check byte identity.
