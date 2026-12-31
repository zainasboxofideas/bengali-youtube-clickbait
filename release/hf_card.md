---
language:
- bn
license: cc-by-nc-4.0
pretty_name: BanglaYouTubeBait
size_categories:
- 1K<n<10K
task_categories:
- text-classification
- image-text-to-text
tags:
- clickbait
- bengali
- bangla
- youtube
- multimodal
- crowdsourcing
configs:
- config_name: videos
  default: true
  data_files:
  - split: train
    path: data/videos-*.parquet
- config_name: annotations
  data_files:
  - split: train
    path: data/annotations.parquet
- config_name: labelers
  data_files:
  - split: train
    path: data/labelers.parquet
---

# BanglaYouTubeBait

5,000 Bengali YouTube videos, each labeled **clickbait / not clickbait** by 3 independent human labelers who had
the title, thumbnail and transcript available, with the title, thumbnail image, transcript and metadata of every
video.

Code, benchmark and paper: <https://github.com/zainasboxofideas/bengali-youtube-clickbait>

## Definition

A video is **clickbait** when its title or thumbnail is built to get a click by hiding, exaggerating or
misrepresenting what the video contains, so the video does not deliver what the packaging promises. The test is
the gap between promise and delivery: a dramatic title that is accurate is not clickbait. A misleading thumbnail
alone makes a video clickbait. Labelers were guided by four kinds of clickbait: (A) false or misleading claim,
(B) key point hidden with a trivial or missing payoff, (C) exaggeration beyond the content, (D) bait-and-switch.

## Contents

| Config | Rows | What it is |
|---|---|---|
| `videos` (default) | 5,000 | One row per video: metadata, thumbnail, transcript, AI summary, the 3 labels and aggregated labels |
| `annotations` | 15,000 | One row per human label |
| `labelers` | 25 | Per-labeler sensitivity / specificity estimated by Dawid–Skene |

### `videos` fields

- `video_id`, `url`, `title`, `channel`, `channel_id`, `category`, `format` (`long` / `short`), `published_at`,
  `duration_sec`, `view_count`, `like_count`, `comment_count`, `channel_subscribers`, `description`, `tags`,
  `hashtags`: from the YouTube Data API v3. Counts are as of collection (Nov–Dec 2026).
- `thumbnail`: the video's thumbnail image.
- `transcript`: YouTube Bengali auto-captions (every video has ≥ 20 words of Bengali captions).
- `summary`: the Bengali AI summary labelers were shown (Gemini 2.5 Flash, from the transcript only; the model
  never saw the title, thumbnail or channel and was told not to judge clickbait).
- `label`: **majority vote** of the 3 labels (1 = clickbait). `n_clickbait`: number of labelers (0–3) who said
  clickbait. `unanimous`: 1 if all 3 agreed.
- `dawid_skene_p_clickbait`, `dawid_skene_label`: posterior and label from a two-coin Dawid–Skene model that
  weights labelers by estimated reliability, fitted on the 15,000 labels in this release only (reproducible with
  `scripts/aggregate_labels.py --released`). It differs from the majority vote on 112 videos (2.2%).
- `label_1..3`, `labeler_1..3`, `seconds_1..3`: the individual labels in the order given, anonymous labeler
  codes (`L01`…), and seconds spent.
- `gemini_label`, `gemini_p_clickbait`: a Gemini 2.5 Flash pre-screen from title + thumbnail only, used to
  sample the dataset (see below). **Not a ground-truth label.**
- `fold` (1–5): channel-grouped cross-validation fold; all videos of a channel share a fold. **Fold 5 is the
  official test set** (997 videos, 59 channels); train on folds 1–4.
- `generative_train`: the 250 videos (from folds 1–4, stratified by label) used to train every predictor in the
  paper's cross-model comparison on fold 5.

### `annotations` fields

`video_id`, `labeler`, `label`, `seconds`, `video_opened` (labeler opened the YouTube video), `transcript_opened`
(labeler opened the full transcript), `submitted_at`.

## Statistics

- Majority-vote clickbait: **2,652 (53.0%)**. Votes for clickbait 0 / 1 / 2 / 3: 1,380 / 968 / 1,042 / 1,610.
- Unanimous: 2,990 (59.8%). Krippendorff's α (nominal): **0.46**.
- 344 channels; 4,693 long-form videos and 307 Shorts.
- Categories: religion 1,504; politics / talk show 1,397; entertainment 712; health 352; news 217;
  lifestyle / vlog 186; sports 167; gaming 93; education 79; tech 73; business / finance 73; drama / film 53;
  comedy 36; travel 31; food 27.
- 25 labelers; median 18.6 s per video.

## Collection

- **Channels:** Bengali-language channels from any country, found via seed lists and the YouTube Data API;
  Bengali was verified from the script of titles and transcripts.
- **Videos:** only videos with at least 20 words of Bengali auto-captions were kept.
- **Sampling:** clickbait is rare on YouTube, so the 5,000 videos were sampled to be about 1:1 by the Gemini
  pre-screen label, with at most 125 videos per channel in each half. The human clickbait rate (53%) is
  therefore **not** the rate on YouTube at large.
- **Labeling:** a custom web tool showed the title, thumbnail, AI summary, full transcript on request and a
  YouTube link. Each video got 3 labels from 3 different people. Batches from labelers who failed quality checks were
  discarded and relabeled by others.

## Known limitations

- Agreement is moderate (α ≈ 0.46): labelers differ mainly in **where they draw the line** (some are strict,
  some liberal; see `labelers`), so the 2–1 videos are genuinely borderline. `n_clickbait` and
  `dawid_skene_p_clickbait` can be used as soft labels.
- Labels were partly informed by a Gemini summary; summary errors could affect labels, and Gemini models may be
  advantaged on this data.
- Auto-captions contain ASR errors.

## License

The labels, annotations, summaries and documentation are released under
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): free to use and share for non-commercial
purposes with attribution.

Titles, thumbnails, descriptions and captions belong to their YouTube creators. They are included for
non-commercial research only and are not covered by the license above. Videos may be removed from YouTube over
time.

## Privacy

Labelers are identified only by anonymous codes. No labeler names or contact details are included. Video
descriptions are reproduced as published and may contain contact details that creators posted publicly.

## Citation

```bibtex
@misc{banglayoutubebait_2026,
  title        = {{BanglaYouTubeBait}: a multimodal {Bengali} {YouTube} clickbait dataset},
  author       = {Zaina, Maryam and Jani, Md. Rafsan},
  year         = {2026},
  publisher    = {Hugging Face},
  howpublished = {\url{https://huggingface.co/datasets/bruteforcebun/bengali-youtube-clickbait-5k}}
}
```
