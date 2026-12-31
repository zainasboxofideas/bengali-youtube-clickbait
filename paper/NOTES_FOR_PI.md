# Notes for the PI

Draft of 2026-12-30. All placeholders show in red in the PDF (`\pending`, `\tbd`, `\pitodo`, `\citeneeded`).

## Decisions needed

1. **Dataset name.** Named BanglaYouTubeBait (Bangla + YouTube + clickbait, after BanglaBait and BanClickThumb; renamed from BanglaTubeBait on 2026-12-31), one macro in `macros.tex`. The HF repo id is unchanged.
   a working name I made up; pick the real one (the HF card says "Bengali YouTube Clickbait (5K)").
2. **Failure policy in the 5-fold results.** DECISIONS.md says refusals count as wrong in headline results.
   `bench/analyze_decisions.py` drops unanswered videos instead (Gemini Decision 2: n = 4,991; GPT-6 Luna
   Decisions: 4,998). `bench/analyze_fold5.py` does apply the policy. Choose one rule for both, or keep the 5-fold
   table answered-only and say so (the draft says so via the n column).
3. **Rerun the decision-model analysis.** `decisions_analysis.txt` (15:48) predates the Liquid/Microsoft
   transcript-fallback retries (17:28): those rows use 4,963 videos. All numbers in the draft come from the 15:48
   files. After a rerun, update `tab:decision`, the prose ranges in Sections 6–7, the abstract (0.03–0.17,
   0.788, 0.023) and the figures (`paper/scripts/`).
4. **Dawid–Skene fit.** `scripts/aggregate_labels.py` fits the model on all main-run labels, which include labels on
   videos that are not in the released 5,000. The paper must not describe those videos, so the draft says
   "fitted on all labels collected in the main labeling run". Cleaner: refit on the 15,000 released labels only,
   so the paper can say exactly that and readers can reproduce the posterior from the release. The 65 changed
   labels and the sensitivity/specificity numbers would then need updating.
5. **Fold-5 comparison protocol.** The draft says all models are compared on fold 5 with the same 250-video
   training sample (as `analyze_fold5.py` does). The 5-fold decision results use about 4,000 training videos.
   Both are described; confirm this is what you want reported as "official".
6. **Venue.** Written for IP&M (elsarticle, author-year). ESWA would need only the journal name changed.

## Facts I could not confirm from the repository (marked `\pitodo` in the text)

- Labeler recruitment, payment, language background and demographics; ethics approval/exemption and consent.
- What "quality screening" discarded batches failed, and how many labels were discarded. The draft says only
  that batches failing quality screening were discarded and relabeled (from the HF card). I did not describe
  how labeler quality was checked, by design.
- Whether the planned spot-check of ~50 Gemini summaries against transcripts was done, and its result.
- Channel accounting: the paper reports 344 channels in the final set. Whether to also report the 105-channel
  initial frame and the clickbait-prone additions separately (Section 3.1).
- BanglaBait and ThumbnailTruth agreement figures and what ThumbnailTruth's annotators saw (`tab:datasets`);
  I only had their abstracts.
- **BanClickThumb comparison** (Section 2, last paragraph): the three statements (kappa before/after the
  structured discussion not stated; annotators saw thumbnail+title only; pre-curation pool size not reported)
  come from the project's plan notes. I verified only the abstract (7,147 pairs, ten annotators, Cohen's kappa
  0.83–0.93, five domains). Please re-check these against the PDF. The wording is neutral and says the numbers are
  not directly comparable; it does not accuse anyone.
- OpenRouter decisions API: no citable document found; `\citeneeded` placeholder in Section 5.1. A stable docs
  URL (with access date) would do.
- Provider documentation for Jev 1.16, Gemini Decision 2, GPT-6 Luna Decisions, Microsoft Decision 1.1,
  Liquid d1.3, Perplexity decider 1.2, Claude Haiku 5.5, GPT-6 Luna and Gemini 3.1 Pro/Flash-Lite is not cited
  (only Qwen3-VL and Gemma 4 have technical reports in the bib). Journals usually accept model name + version +
  access date; add model cards if the journal wants them.

## Claims I was unsure about (check wording)

- Intro example: the "Zara Gaming face reveal" video comes from the labeler rubric's worked examples (not in the
  5,000). The English translation of its title is mine ("Did I reveal Zara Gaming's face?"); a native speaker
  should check it.
- Section 3.2: "the pre-screen flagged 7.1% of the 7,721 videos in our initial sample (105 channels across 15
  categories)" is from DECISIONS.md (2026-12-11 entry). The 7,721 include Shorts; check that this is the right
  description of that pool.
- Section 3.2 lists the genres searched for clickbait-prone channels from DECISIONS.md; trim if too detailed.
- Section 5.1 reports the feasibility probe on Bengali thumbnail text (Gemini Decision 2 read it, others missed a
  second phrase) and the Claude vs Gemini tokenisation ratio (~3.5x). Both are from DECISIONS.md, based on small
  probes; keep or cut.
- The "human reference" comparison (Section 6.1): five of six rubric classifiers are above one labeler's macro-F1
  on the leave-one-out pairs. I added a caveat (models predict the majority; a held-out human is one person), but
  reviewers may still push back. Consider keeping it in the appendix.
- `title_false_claim` gets negative weights for three models; I attribute this to collinearity with
  `title_overhyped`. I did not compute the correlation; a quick check (correlation of the two feature
  probabilities per model) would back the sentence.
- `sensational_style` is positive for all six models but removing it does not change macro-F1. The draft avoids
  saying labelers responded to style.
- Calibration paragraph: "under-call clickbait for five of six models" is read off the reliability diagram.

## Every placeholder in main.tex

| Where | Placeholder |
|---|---|
| Front matter | authors, affiliations, email |
| Abstract | sentence on generative LLMs (fold 5); sentence on thumbnail/fusion baselines |
| Contributions (iii) | generative and supervised findings |
| `tab:datasets` | BanglaBait agreement; ThumbnailTruth "annotators saw" and agreement |
| Section 2 | BanClickThumb comparison: re-check against PDF |
| 3.1 | channel accounting (105 initial vs 344 final) |
| 3.3 | labeler recruitment/payment/background; quality-screening criteria and number discarded |
| 3.5 | Dawid–Skene refit decision |
| 5.1 | OpenRouter decisions API citation; fusion-model design |
| 5.3 | failure policy for the 5-fold table |
| `tab:decision` | dagger note: rerun analysis (Liquid, Microsoft rows) |
| 6.2 | generative results paragraph |
| `tab:fold5` | entire table (all 12 models, best supervised, human) |
| 6.3, `tab:supervised` | thumbnail probes and fusion results |
| 6.4 | generative cost per 1,000 videos |
| 7.4 | error analysis |
| Limitations | summary spot-check; labeler demographics |
| Ethics | recruitment/payment; ethics approval; AI-assistance disclosure |
| Conclusion | sentence on generative and supervised results |
| Data availability | dataset URL; code URL |
| CRediT, competing interests, acknowledgements | to fill |

## References

- 53 entries in `references.bib`, all fetched programmatically from doi.org (CrossRef/DataCite BibTeX) and found
  in OpenAlex; none typed from memory. All 53 are cited. Author lists longer than six names are truncated to three
  plus "others".
- Entries for arXiv preprints whose OpenAlex record gives a conference (CLIP, EfficientNet, calibration, concept
  bottleneck models, LLM-as-a-judge, hateful memes, post-hoc and label-free CBMs) carry the venue and year as the
  booktitle, plus the arXiv ID. Proceedings page numbers were not added because the records did not have them.
- Dawid & Skene (1979): CrossRef gives only the first page (20); the full range was not available from the
  record, so it is left as is.
- Several cited works are recent arXiv preprints (2026): BanClickThumb, YTClickbait21K, the temporal Bangla
  clickbait paper, XDecideBench, Decision Models on Bengali, Literal Lock-In, the Jev evaluation, BanglaWild.
  Check for published versions before submission.
- Not found / not cited: the TikTok GPT-4o clickbait study and the older "zero-shot LLMs unreliable on headlines"
  study mentioned in the plan (I could not identify them with confidence); the Krippendorff textbook (no DOI;
  Hayes & Krippendorff 2007 is cited instead). The citation-management and literature-review skills ask to cite
  "Scientific Agent Skills" (arXiv:2609.00065) if they materially contributed; I did not add it. Your call.

- 2026-12-30: BanClickThumb statements checked against arXiv:2607.17182 (Sec. 4.1-4.2): disagreements 'resolved through structured discussion'; kappa 0.83-0.93 reported without saying before/after discussion; annotators saw thumbnail+title; class balance kept during collection, pool size not reported.
- 2026-12-30: BanglaBait (arXiv:2311.06204, Sec. 3.2): three annotators, majority vote, Fleiss kappa 0.62; annotators label article titles (publisher hidden).
