# Paper: Bengali YouTube clickbait dataset and benchmark

Draft manuscript for a Q1 Elsevier journal (written for *Information Processing & Management*; to retarget to
*Expert Systems with Applications*, change `\journal{...}` in `main.tex` and re-check the highlights).

## Files

| Path | What it is |
|---|---|
| `main.tex` | The manuscript (Elsevier CAS single-column template `cas-sc`, author-year citations with `cas-model2-names`) |
| `cas-sc.cls`, `cas-common.sty`, `cas-model2-names.bst`, `thumbnails/` | Unmodified files from the official `els-cas-templates` package (CTAN) |
| `macros.tex` | Placeholder macros (`\pending`, `\tbd`, `\pitodo`, `\citeneeded`, all red) and notation |
| `references.bib` | 54 entries: 53 fetched from doi.org (CrossRef/DataCite) and cross-checked in OpenAlex, plus BGE-M3 from the arXiv API (2026-12-30) |
| `figures/` | Figures, each produced by the script of the same name in `scripts/` (table below) |
| `scripts/` | One script per figure; each reads the result files directly |
| `NOTES_FOR_PI.md` | Open questions, every placeholder, claims checked against sources |
| `main_long_draft.tex` | The earlier 34-page single-column draft, kept for reference |

## Building

Elsevier CAS single-column layout (`cas-sc`, the template used by IP&M, ESWA and KBS), compiled with Tectonic 0.17.0 (XeTeX):

```bash
cd paper
tectonic -X compile main.tex
```

The main text is 11 pages, references 2. Figures use DejaVu Sans in a plain seaborn-like style (`scripts/style.py`); Bengali titles in Figure 1 use Noto Sans Bengali (`scripts/fonts/`, SIL Open Font License) shaped with Pillow + raqm; thumbnails in Figure 1 are read from
`data/thumbnails/` (on a fresh clone, run `scripts/export_from_hf.py` in the project root to get them from the HF release).

## Regenerating the figures

From the project root:

```bash
for f in examples labels method benchmark coefficients; do ../.venv/bin/python paper/scripts/fig_$f.py; done
```

| Figure in paper | File | Script | Reads |
|---|---|---|---|
| 1 | `examples.pdf` | `fig_examples.py` | thumbnails, labels, `bench/results/decisions_predictions.csv` |
| 2 | `labels.pdf` (labeler strictness) | `fig_labels.py` | `data/labeled/labeled_3x_2026-12-30.csv`, `data/labeled/ds_2026-12-30_labelers.csv` |
| 3 | `method.pdf` | `fig_method.py` | one thumbnail (illustration only) |
| 4 | `benchmark.pdf` | `fig_benchmark.py` | `bench/results/fold5_metrics.csv`, `bench/results/fusion_metrics.csv` |
| 5 | `coefficients.pdf` | `fig_coefficients.py` | `bench/results/decisions_bootstrap.csv` |
| not in paper | `direct_vs_rubric.pdf`, `learning_curve.pdf`, `calibration.pdf` | `fig_*.py` | result files (dropped when the paper was shortened) |

Colours are the dataviz skill's reference categorical palette (first six slots), validated with its
`validate_palette.js` (light mode: no failures; four slots below 3:1 contrast, so every series also has its own
marker shape and a legend).

## What is pending

Everything pending is red in the PDF. Search `main.tex` for `\pending`, `\tbd`, `\pitodo` and `\citeneeded`.

1. **Decision-model table needs a rerun.** `bench/results/decisions_analysis.txt` (15:48 on 2026-12-30) predates
   the transcript-length retry for Liquid d1.3 and Microsoft Decision 1.1 (finished 17:28), so those two rows use
   4,963 videos instead of 5,000. Rerun `bench/analyze_decisions.py`, then update `tab:decision`, the prose numbers in
   Sections 6–7 and the figures (rerun the scripts above).
2. **Generative models** (Section 6.2, `tab:fold5`): from `bench/analyze_fold5.py` → `bench/results/fold5_metrics.csv`.
3. **Supervised baselines** (Section 6.3, `tab:supervised`): thumbnail probes from `bench/thumb_baselines.py` →
   `bench/results/thumb_metrics.csv`; text+image fusion design and results.
4. **Fold-5 comparison table** (`tab:fold5`) for all twelve models plus the human reference.
5. Abstract, contributions and conclusion sentences on generative and supervised results.
6. Error analysis (Section 7.4).
7. Authors, affiliations, ethics approval, labeler recruitment/payment, CRediT, data and code URLs.
