# Bengali YouTube clickbait: dataset and rubric-based benchmark

Code, frozen rubric, prompts and model outputs for the paper *Promise versus delivery: a multimodal Bengali
YouTube clickbait dataset and a rubric-based benchmark of decision models and multimodal LLMs*.

The dataset itself (5,000 videos, thumbnails, titles, transcripts, metadata, 15,000 labels, Dawid–Skene
posteriors, folds) is on Hugging Face:
<https://huggingface.co/datasets/bruteforcebun/bengali-youtube-clickbait-5k> (CC BY-NC 4.0).

## What is here

| Path | Contents |
|---|---|
| `docs/BENCHMARK_RUBRIC.md`, `docs/rubric_versions/` | The frozen benchmark rubric v1.1 (SHA-256 `260bbbd6…baf5`) and its earlier draft |
| `docs/RUBRIC.md`, `docs/RUBRIC_BN.md` | The labelers' guidelines (English and Bengali) |
| `docs/DECISIONS.md` | Dated log of design decisions and protocol deviations |
| `src/` | Collection pipeline: channel discovery, scraping, caption language check, pre-screen, summaries, release |
| `scripts/` | Sampling and rebalancing, label aggregation (Dawid–Skene), folds, release builders |
| `labeling_site/` | The FastAPI labeling tool (one video at a time, no going back) |
| `data/splits/` | Channel-grouped folds (`folds_v1.csv`) and the 250-video training sample for generative models |
| `bench/run_decisions.py` | Decision-model requests (direct and rubric), including the transcript length fallback |
| `bench/run_generative.py` | Generative-LLM requests with the same inputs and question wording |
| `bench/analyze_decisions.py` | 5-fold evaluation: predictors, rubric classifier, bootstrap intervals, coefficients, learning curve |
| `bench/analyze_fold5.py` | Cross-family comparison on fold 5 (Table 3 of the paper) |
| `bench/analyze_categories.py` | Per-category agreement (Table 5) and the error analysis of Section 6 |
| `bench/thumb_baselines.py`, `bench/embed_text.py`, `bench/fusion_baselines.py` | Supervised baselines on frozen embeddings (Table 4) |
| `bench/results/` | Metric tables and printed analyses behind the numbers in the paper (each written by the script named above); `model_outputs/` holds every raw model answer (gzipped JSON lines, one per model, task and video) |
| `paper/` | LaTeX source, figure scripts and the compiled PDF |

## Reproducing the benchmark

Python 3.12. Install:

```bash
pip install pandas numpy scipy scikit-learn pyarrow huggingface_hub python-dotenv requests pillow \
            torch torchvision timm transformers sentencepiece matplotlib
```

On a fresh clone, first rebuild the label files, thumbnails and transcripts from the Hugging Face release, and
unpack the raw model answers:

```bash
python scripts/export_from_hf.py
mkdir -p bench/results/decisions bench/results/generative
for d in decisions generative; do
  for f in bench/results/model_outputs/$d/*.gz; do gunzip -c "$f" > bench/results/$d/$(basename "$f" .gz); done
done
```

Then, from the cached answers (no API calls):

```bash
python bench/analyze_decisions.py      # Table 2, coefficients (Figure 4), learning curve
python bench/analyze_fold5.py          # Table 3
python bench/analyze_categories.py     # Table 5 and the error analysis in Section 6
python bench/thumb_baselines.py --backbones efficientnet_b0 resnet50 convnext_tiny clip_vit_b16 siglip_vit_b16
python bench/embed_text.py --encoder bge_m3 --field title
python bench/embed_text.py --encoder bge_m3 --field transcript      # slow on CPU; we used one A40 GPU
python bench/embed_text.py --encoder banglabert --field title
python bench/fusion_baselines.py --thumb clip_vit_b16                # Table 4 (with thumb_baselines)
```

New model requests (`bench/run_decisions.py`, `bench/run_generative.py`) need `OPENROUTER_API_KEY` in `.env`.

## Citation

See `release/hf_card.md` for the dataset citation. License: CC BY-NC 4.0 for labels and annotations; titles,
thumbnails and captions remain the property of their creators.
