# Paper: Bengali YouTube clickbait dataset and benchmark

Draft manuscript for a Q1 Elsevier journal (written for *Information Processing & Management*; to retarget to
*Expert Systems with Applications*, change `\journal{...}` in `main.tex` and re-check the highlights).

## Files

| Path | What it is |
|---|---|
| `main.tex` | The manuscript (`elsarticle`, `[preprint,12pt,authoryear]`, `elsarticle-harv` author-year citations) |
| `macros.tex` | Placeholder macros (`\pending`, `\tbd`, `\pitodo`, `\citeneeded`, all red) and notation |
| `references.bib` | 53 entries, each fetched from doi.org (CrossRef/DataCite) and cross-checked in OpenAlex on 2026-12-30 |
| `figures/` | `rubric.pdf` (from `scripts/fig_rubric.py` in the project root) and the figures below |
| `scripts/` | One script per figure; each reads the result files directly |
| `NOTES_FOR_PI.md` | Open questions, every placeholder, unsure claims |

## Building

Builds locally with Tectonic 0.17.0 (installed 2026-12-30 in `~/.local/bin`; it fetches LaTeX packages on first
use). The draft compiles without errors, undefined references or missing citations (34 pages in the `preprint,12pt`
layout); remaining warnings are overfull boxes to polish.

To build:

```bash
cd paper
tectonic -X compile main.tex   # or, with TeX Live: latexmk -pdf main.tex
```

or upload the `paper/` folder to Overleaf (it ships `elsarticle.cls` and `elsarticle-harv.bst`) and compile with
pdfLaTeX. The text avoids Bengali script so that pdfLaTeX works; if Bengali examples are added later, switch to
XeLaTeX or LuaLaTeX with a Bengali font (e.g. `fontspec` plus Noto Sans Bengali).

## Regenerating the figures

From the project root:

```bash
for f in labels direct_vs_rubric coefficients learning_curve calibration; do
  ../.venv/bin/python paper/scripts/fig_$f.py
done
```

| Figure | Script | Reads |
|---|---|---|
| `labels.pdf` | `fig_labels.py` | `data/labeled/labeled_3x_2026-12-30.csv`, `data/labeled/ds_2026-12-30_labelers.csv` (sens/spec/labels only) |
| `direct_vs_rubric.pdf` | `fig_direct_vs_rubric.py` | `bench/results/decisions_bootstrap.csv` |
| `coefficients.pdf` | `fig_coefficients.py` | `bench/results/decisions_bootstrap.csv` |
| `learning_curve.pdf` | `fig_learning_curve.py` | `bench/results/decisions_learning_curve.csv` |
| `calibration.pdf` | `fig_calibration.py` | `bench/results/decisions_predictions.csv`, labels |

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
