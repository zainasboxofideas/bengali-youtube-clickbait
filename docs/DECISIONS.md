# Methodology decisions log

Write down each decision as it is made, so the paper's methods section can cite them.

| Date | Decision | Rationale |
|---|---|---|
| 2026-11-22 | **Language scope: any Bengali-language channel, from any country** (Bangladesh and India/West Bengal, e.g. Kolkata channels). | The dataset is defined by language, not country. Report the country split in the dataset statistics. |
| 2026-11-22 | **Transcript source: YouTube Bengali auto-captions** (`bn-orig`). Gemini audio transcription is only a fallback for videos without captions. | Free, covers the full video, and read well in a pilot. Caption coverage to be reported. |
| 2026-11-22 | **Channel selection: search-based discovery across 15 categories, ranked by subscriber count, plus expert-curated seed channels** (`config/seed_channels.csv`). Seeds are always included and exempt from the Bengali-title filter. | Search ranks by relevance, so some large or culturally significant channels are missed. Seeds include satire channels as a deliberate stress test for clickbait. |
| 2026-11-22 | **Video selection: the most recent V regular uploads per channel** (Videos tab). Shorts and live streams are excluded. | Pending confirmation. |
| 2026-11-22 | **Annotation: each labeler rates criteria A–D (N/A/Low/Medium/High) and then gives a final binary label.** The final label is a majority vote of 3 labelers. | Ratings give richer signal, such as which kind of clickbait and how strong it is, at a somewhat higher labeling cost. |
| 2026-11-22 | **Language criterion is the spoken language, not the title script.** Titles may be Bengali, mixed, or romanised (Banglish). Channels are kept if their titles are mostly Bengali script or their recent videos are detected as spoken Bengali (YouTube `bn-orig` ASR track). Each video records `spoken_language`. | Bangladeshi YouTube often uses mixed or romanised titles (e.g. RnaR). Report the distribution of title scripts as a dataset statistic. |
| 2026-11-22 | **No separate satire field.** Satire is handled inside criteria A–D, with explicit guidance and examples in the rubric: satire is generally not clickbait because of its intent. | Keeps the annotation lighter. The A–D ratings already capture whether satirical packaging misleads. |
| 2026-11-22 | **Channels with fewer than V regular uploads contribute all of their uploads** (e.g. ButtFiXx: 97 videos, spanning several years), with no restriction to a particular series. | The same sampling rule applies to every channel. Report each channel's date range, because these channels reach much further back in time. |
| 2026-11-22 | **Correction to the language criterion:** YouTube's `-orig` caption label turned out to be unreliable (Hindi news channels were labelled `bn`). Channels are now auto-included only if their titles are mostly Bengali script, or if they are expert seeds. Channels supported only by speech detection go to manual review (`needs_review=1`). Channels whose titles are mainly another script are dropped. At the video level, Bengali is verified from the **transcript text's script**, not the caption label. | The speech detector over-reports Bengali. Checking the script of the transcript is verifiable. |
| 2026-11-22 | **Video listing and metadata come from the official YouTube Data API v3** (the `UULF` long-form uploads playlist, `videos.list`). yt-dlp is used only to download captions. | Scraping got the machine bot-blocked. The official API is reproducible, cheap (about 4 quota units per channel), and easier to defend in the paper. |
| 2026-11-22 | **Video sampling window: the 12 months up to and including each channel's most recent regular upload. V = 100 videos are sampled evenly in time within that window** (deterministic nearest-to-target selection). If the window has fewer than V uploads, all of them are taken. For the highest-volume channels the API's ~20k-item playlist cap shortens the window (e.g. SOMOY TV: 2026-06-11 onwards). Each video records its channel's `sample_window`. | Replaces "most recent V", which for news channels covered only one or two news cycles. Anchoring at the last upload handles inactive channels. Supersedes the earlier "whole channel if fewer than V" rule, pending confirmation for ButtFiXx. |
| 2026-11-22 | **ButtFiXx removed from the seed list. No exceptions to the sampling rule** (100 sampled evenly from the 12 months before each channel's last upload). The earlier "whole channel if fewer than V" rule is dropped. | Keeps the rules simple. One channel doesn't justify a special case. |
| 2026-11-22 | **Channel language check for Latin-script-title channels: Gemini 2.5 Flash** listens to the first 60 s of the 2 most recent regular uploads (from the YouTube URL), and the channel is kept only if both are Bengali. Channels with mostly Bengali-script titles are accepted directly. Channels with mainly other-script titles are dropped. Supplementary channel discovery via YouTube API `search.list` (order=viewCount) for thin categories. | YouTube's caption-language label mislabelled Hindi channels as Bengali and Bengali natok as English. Gemini got all validation channels right (KS Entertainment, Nadir On The Go, SOMOY TV → bn; ABP NEWS → hi; Fox Business → en). |
| 2026-11-22 | **Confirmed: the Gemini channel language check requires *both* sampled videos to be Bengali.** Channels with mixed results (e.g. one Bengali and one English video, the largest mixed group so far) are excluded. | Conservative and simple. It may drop a few code-switching Bengali channels, which the paper should report as a limitation together with the number of channels excluded this way (from `spoken_langs` in `config/channel_candidates.csv`). |
| 2026-11-22 | **Children's channels and music-only channels are excluded** (listed in `config/category_overrides.csv`). | Neither fits the 15 categories, and the rubric's promise-vs-delivery test with a transcript doesn't apply to songs or nursery rhymes. Confirmed by PI (list approved 2026-11-22). |
| 2026-11-22 | **Channel list frozen: `config/channels.csv`, 105 channels (15 categories × 7), including 6 PI seeds** (Prothom Alo, Jamuna TV, SOMOY TV, RnaR, Khalid Farhan, Learn with Sumit/LWS). Seeds take the first slots in their category and push out the lowest-ranked channel (Projukti and RETINA dropped). | PI approved. |
| 2026-11-22 | **YouTube Shorts are added as a separate format: 3,000 Shorts in total, split equally across the 105 channels** (from the `UUSH` Shorts playlist, the 12 months before each channel's latest Short, sampled evenly in time). A channel with fewer Shorts than its share gives the remainder to the others ("water-filling"). Every video has a `format` field (`long` / `short`). | Many large Bengali creators post mostly Shorts, so long-form-only sampling left categories such as comedy thin (128 videos). Results should be reported overall and per format. Limitation to state: in the Shorts feed, videos autoplay and the title is often seen after the video starts, so "clickbait" mainly applies where Shorts appear as thumbnail + title (channel pages, search, home-page shelf). |
| 2026-11-22 | **Fix:** the API's playlist cap is about 18k items, not 20k. Windows with 15k or more listed uploads are flagged as capped (`reached_since=false`). Affected long-form channels: Channel 24, Ekattor TV, Jamuna TV, SOMOY TV (Nagorik TV's window reached about 1 year). | Correct reporting of each channel's sampling window. |
| 2026-11-22 | **Labeling UI changes:** (1) **a "Watch on YouTube" link is shown** for each item, and clicks are logged per label (`video_opened`); (2) **the rating scale is Low / Medium / High.** N/A was removed, and Low now means "not present, or only a faint hint"; (3) **no confirmation step on submit.** A permanent notice says each video can be labeled only once; (4) the transcript sits in a fixed-height card that scrolls internally. | PI decision: the link lets labelers check videos with poor or missing transcripts. Trade-offs to report: on YouTube, labelers see the channel name, view counts and comments, which the labeling page hides. The link also makes it easier to paste the video into an AI tool. `video_opened` lets the analysis compare labels with and without the video being opened. |
| 2026-11-22 | **No AI-generated summary of the transcript is shown to labelers.** | It would anchor the human labels on a model's reading of the video. That contaminates the human ground truth that the frontier-AI benchmark is measured against, and summaries can be wrong. |
| 2026-11-22 | **Transcript fallback: Gemini 2.5 Flash, run straight from the YouTube URL** (low media resolution, temperature 0), **for videos whose YouTube auto-captions are unavailable, limited to the first 10 minutes.** Videos with no speech are marked `[NO_SPEECH]`. `transcript_source` in `data/dataset.csv` records `captions` or `gemini` for each video. | Captions are missing for about 8% of regular videos and perhaps a third of Shorts. Report the transcript source split, and the 10-minute cap for Gemini transcripts, as a limitation. |

## 2026-11-23 — Inclusion rule: YouTube captions required (Gemini fallback dropped)
- **Rule (one rule, both formats, no per-channel exceptions):** a sampled video enters the dataset only if
  (1) YouTube Bengali auto-captions exist, (2) they contain **≥ 20 words** after removing bracketed sound tags
  such as `[মিউজিক]`, and (3) they are mostly Bengali script (Bengali share of letters ≥ 0.5).
  Implemented once in `src/common.py::exclusion_reason` and used by both `src/transcribe.py` (dataset export)
  and `labeling_site/import_items.py`.
- **Why:** every transcript then comes from one source (YouTube ASR), so there is no mixed-source confound; and
  labelers always have real spoken content to compare against the title/thumbnail. The PI chose this over the
  Gemini transcription fallback (decided 2026-11-22, now superseded; never run at scale).
- **Outputs:** `data/dataset.csv` (kept videos, with `transcript_words`); `data/dataset_excluded.csv` (every
  dropped video with `reason` ∈ no_captions / too_short / not_bengali_script) for the paper's accounting.
- **Effect (long-form, all 7,074 checked):** 5,742 kept (81%). Retention by category ranges from 58% (food) to
  96% (health); 5 channels lose all videos (captions disabled channel-wide: Bong Luchcha, CINEMAWALA,
  Desi pola, Your BeautyTube - Bangla, bd travellers). Shorts: roughly 70% have captions, so ~2,100 of the
  3,000 sampled Shorts are expected to remain. We do **not** resample to refill quotas (keeps the sampling rule simple).
- **Paper limitations:** the dataset covers videos with auto-captions, which under-represents music-heavy,
  low-speech, and caption-disabled content; category balance shifts accordingly (report the table).

## 2026-11-23 — Labeling database built; capped-window flags fixed
- A 100-word minimum was tried and reverted at the PI's request; the inclusion rule stays at **≥ 20 words**.
- `sample_window.reached_since` set to false for every row whose channel playlist hit the API cap
  (`uploads_in_window ≥ 15000`; 500 rows: the long-form rows of Channel 24, Ekattor TV, Jamuna TV, SOMOY TV,
  plus one channel's Shorts). For these, the window actually covered is `from`–`to`, shorter than 12 months.
- Real labeling DB (`labeling_site/labels.sqlite3`) built from all videos meeting the rule so far (6,541:
  5,742 long-form + 799 Shorts); 100-item pilot set marked (seed 2026) before any labeler exists.
  The remaining Shorts are added by re-running `import_items.py` once their captions are fetched.

## 2026-11-23 — Prevalence pre-screen (diagnostic only)
- `src/prescreen.py`: Gemini 2.5 Flash sees title + thumbnail only (no transcript, no channel name), with the
  labeling page's one-line A–D criteria; outputs A–D levels, a 0/1 label and p(clickbait). Random sample of 600
  from data/dataset.csv (seed 2026); 572 scored (28 network errors). Results: data/prescreen.csv.
- Gemini called 46.7% clickbait (long 48%, Shorts 36%); by category from 12% (food) to 93% (religion); by channel
  from 0% (ABP Ananda, Channel 24, Rtv News, BTV) to 100% (Rose Tv24, Islamic Waz Bogra, News Times).
- Known biases: no access to the video, so "delivery" cannot be checked (likely over-flags); its knowledge
  cutoff makes it call real recent events false (e.g. Hamza Choudhury playing for Bangladesh, "Durga Puja 2026").
- Use: evidence that the sample contains plenty of candidate clickbait; NOT a label source, and NOT used to
  select or weight items for labeling (that would bias the human labels and the later AI benchmark toward Gemini).
- **v2 (2026-11-24):** same videos, now with release date, today's date, the transcript (≤ 50k chars), an
  instruction not to judge truth from the model's own knowledge, and "title OR thumbnail misleading = clickbait".
  570 scored: **26.3% clickbait** (long 28%, Shorts 13%); thumbnail misleading 16.7%. v1→v2: 159 of 267 v1
  positives flipped to not-clickbait, 42 negatives flipped to clickbait. Still unreliable on domain knowledge
  (e.g. treated actor Tisha vs her character's name as a mismatch). v1 kept in data/prescreen_v1*.

## 2026-12-02 — Single binary label + Bengali AI summary on the labeling page (rubric v0.5)
- **Label:** labelers give only Clickbait (1) / Not clickbait (0). The A–D criteria stay in the rubric as
  "the four ways a video can be clickbait" but are no longer rated (PI: faster, and the detailed
  questions move to a separate user-experience study on a subset, to be designed later).
- **Thumbnail rule made explicit:** an honest title with a misleading thumbnail is clickbait.
- **AI summary (PI decision; most labelers won't read raw ASR transcripts):** `src/summarize.py`,
  Gemini 2.5 Flash, temperature 0.2, ≤ 300 words, in Bengali, in the order things are said with rough
  position markers (শুরুতে / মাঝামাঝি / শেষের দিকে). The model sees **only the transcript** (first 50k chars),
  never the title, thumbnail or channel, and is told to stay neutral and not judge truth or clickbait, so
  the summary describes the content independently of the packaging. Labelers see the summary by default;
  the full transcript opens on request and its opening is logged (`transcript_opened`).
- **Disclose in the paper / risks:** (1) labels are partly informed by an LLM summary; summary errors
  can propagate (spot-check ~50 summaries against transcripts and report accuracy); (2) because the
  summaries come from Gemini, Gemini models may be advantaged in the AI benchmark; report this, and
  consider a benchmark condition that gives every model the same summaries.
- **Existing labels:** 16 pilot labels by labeler "maryam" (2026-11-24, old A–D interface, no summary) are
  kept; the labels table was migrated in place (A–D now nullable). Backup:
  data/cache/labels_backup_2026-12-02.sqlite3.
- **Revised same day (PI):** one single paragraph instead of three sections, strict chronological order,
  **≤ 200 words** (stated in the prompt only; no post-hoc shortening or truncation). All summaries regenerated;
  the earlier 3-part versions are kept in data/cache/summaries_v1_3part/.
- **Trial labels deleted (PI, 2026-12-02):** the 16 test labels by "maryam" were removed (labels + serve
  records); the labeler link still works and starts again from the first pilot item. Backup with the
  labels: data/cache/labels_backup_2026-12-02.sqlite3.

## 2026-12-02 — 10 labelers, 3 labels per item, hosting
- **Labelers:** 10 (PI hired). Everyone labels the same 100-item pilot (same order) → reliability with 10
  raters per item. Main set: each item is handed to exactly 3 different labelers (on demand, in one fixed
  random order, so a partial run is still a random sample with complete triples); majority vote = label.
  Per-labeler quota (`unlocked_count`) balances the load. Gold items (when set) go to everyone, 1 per 25.
- **Agreement metric:** Krippendorff's α (nominal), since different labelers see different items
  (validated against the `krippendorff` Python package).
- **No wait timer** before submitting (PI); time on item is still logged.
- **Hosting:** a small Ubuntu VPS in Singapore for the ~2-week labeling period; Caddy for HTTPS; hourly
  DB snapshots (deploy/). The server DB is the source of truth once labeling starts.
- **Summary length (PI, 2026-12-02):** the prompt states "at most 200 words"; Gemini overshoots on long
  videos (median 189 words, 90% ≤ 272, 448 of 7,721 > 300). The PI accepts this ("some going to 300 is
  fine"), so all summaries come from that one prompt with no filtering or regeneration. A test with a
  150-word prompt was discarded.
- **Deployed 2026-12-02:** a small cloud server (1 vCPU / 1 GB / 25 GB, Ubuntu 26.10), served over HTTPS.
  Admin token is on the server (/etc/clickbait.env) and in labeling_site/.admin_token_server (git-ignored).
  Quota 100 (pilot only) at launch; labels_per_item 3. Because long uploads from this PC get cut, the bundle
  was sent as 4 MB checksummed chunks (404/404 verified) and reassembled on the server.

## 2026-12-03 — Test links and full-run links (replaces the pilot/quota design)
- **Why:** we may need several trial rounds before settling on the final labelers, and in a trial every
  labeler must label the same items. (A "campaign" design was drafted the same day and dropped by the PI as
  unnecessary.)
- **Test link:** the same fixed **100** items for everyone, in the same order: 50 that the Gemini v2
  pre-screen called clickbait and 50 it called not clickbait, drawn at random (seed 2026) from items in the
  dataset (87 long, 13 Shorts; only 9 Gemini-clickbait Shorts exist, so format is not balanced).
  Stored in labeling_site/test_set.csv (make_test_set.py). The admin page shows each test link's agreement
  with Gemini and with the majority of the other test links, and α across test links.
- **Full-run link:** created with a number of items N. The site reserves N items for it at once from a
  pool of **3 × |data|** label slots (23,163 for 7,721 items): items that still have a free slot, in one
  fixed random order, so items are filled up to 3 labels first and a link never gets an item twice.
  **Marking a link done** closes it and returns its unlabeled items to the pool. The admin page shows the
  unassigned slots in the pool. Test-link labels never count toward the pool.
- **Fixed in code, not admin settings:** 3 labels per item, 100 test items.
- **Links are created unnamed**; the admin names them when handing them out.
- **Dropped:** the per-labeler quota, the 100-item pilot set marked in the items table, gold items (the
  test set does that job). Link ids are AUTOINCREMENT so a new link can never inherit an old link's rows.
- **Server migration:** the old "maryam" link (0 labels) was removed; backup
  /opt/clickbait/backups/pre_links_2026-12-04_0704.sqlite3.
- **Known limit:** the site can't tell if one person holds two full links, so it could give them the
  same item twice. Give each person one open full link at a time.

## 2026-12-04 — No data export from the admin site; front-end redesign
- **No export on the admin site (PI):** the admin page may be handed to a third party to manage, so it must
  not give access to the dataset. The CSV export endpoint and button were removed. Labels leave the server
  only over SSH: `labeling_site/export_labels.py` (run on the server) or the hourly DB snapshots. What the
  admin page still shows: counts, agreement, per-link quality signals and the link tokens. Anyone holding
  the admin link can still create a link and view videos one at a time, as a labeler would.
- **Labeling page redesign:** the Clickbait / Not clickbait choice and Submit sit in a bar pinned to the
  bottom of the screen (no scrolling per item); keyboard shortcuts 1 / 0 / Enter; a short definition card
  with the four ways (A–D) replaces the long paragraph; the summary area fades out at the bottom while there
  is more to scroll; "Saved" confirmation after each submit. The Bengali glosses on the A–D card need a
  native-speaker check.
- **Admin page redesign:** pool bar (labeled / set aside / free), α for test and full links shown
  separately, tables that fit the screen with Copy link / Mark done on each row, agreement colored
  (green ≥ 75%, red < 55%, shown once a link has ≥ 10 comparable labels).

## 2026-12-04 — Front-end rewrite (Impeccable)
- **Why:** the PI disliked the previous front-end (generic, wrong layout, cramped, lifeless). Rewritten with the
  Impeccable design skill (installed into this project's .claude/; PRODUCT.md written from the PI's answers).
- **Direction (PI's choice on Impeccable's decision page):** a Bangladeshi board-exam OMR answer sheet. One
  magenta guide ink for rules, labels and outlines; black ink only for what a person marks; square corners;
  boxed-digit counters (Bengali numerals on the labeling page); the Clickbait / Not clickbait choice as two
  identically styled bubbles, so the design does not nudge the label. Single light theme (long sessions).
- **Kept unchanged:** all behavior and API contracts, including the full-transcript toggle (PI asked
  explicitly), keyboard 1 / 0 / Enter, copy/focus signals, link creation / naming / Mark done, no export.
- **Admin quality flags** are shown as marks, not colors: a filled mark for ≥ 75% agreement, a ring for
  < 55% (and for > 30% of videos labeled in under 20 s).
- **Review:** two rounds of Impeccable's finish review (8 fixes, then 3); final disposition "ship" on the
  scored fixes. Design record: DESIGN.md (+ .impeccable/design.json); direction contract in .impeccable/surfaces/.
- The Bengali glosses on the A–D (ক–ঘ) key were written by Claude and need a native-speaker check.

## 2026-12-04 — Rubric v1.0 (labeler-facing, Bengali and English)
- docs/RUBRIC_BN.md (served at /rubric, the default) and docs/RUBRIC.md (/rubric?lang=en) replace the v0.5 draft
  (kept for history in docs/RUBRIC_DRAFT.md).
- **Removed from the labeler-facing text:** the draft status, process notes (pilot, gold items), references to
  cite, the "data collected" table, the YTClickbait21K and Webis background items, and the illustrative
  (invented) satire table.
- **Added:** working rules (label independently, no AI tools or search engines, no going back, no time limit,
  keyboard keys); a tie rule ("no clear gap between promise and delivery → Not clickbait"); 8 worked examples
  from real dataset videos (3 clickbait, 5 not, including one Short and one comedy skit), none from the
  100-video test set. Each example was checked against its AI summary, and the thumbnail example against the
  thumbnail. One example (the comedy skit) is one Gemini wrongly called clickbait.
- **Example videos are in the full-run pool**, so labelers have seen their answers. Exclude them from analysis:
  iY_Rsgb6CU8, 0BW3Q2ULkUk, G1WnjGXfmjM, qcsnIghDP1o, z5O-zmL4U2g, PeCagVMC77c, fQTiShlVDKs, _PpVuH2qtZ0.
- **Labeling page:** the four-kinds box (ক–ঘ) was removed (PI); the rubric is linked from the header. The
  "keep this tab open" line and the decision band's extra instruction were removed as unnecessary.
- The Bengali rubric was written by Claude and needs a native-speaker check before labelers start.

## 2026-12-07 — Test round: 10 links × 10 videos, email first
- **Test set is now 10 videos** (PI): 5 Gemini-clickbait + 5 Gemini-not, the first five of each class in the
  fixed order of the earlier 100-item set (labeling_site/test_set.csv; the 100-item set is kept as
  test_set_100.csv, and its Gemini labels stay loaded so older test links still show agreement).
  9 long, 1 Short. None are rubric examples.
- **Email before the first video:** a test link serves nothing (not even a thumbnail) until the labeler enters
  an email. Emails are stored lower-case and must be unique across test links (database unique index);
  a duplicate gets "This email has already been used for a test". Full-run links don't ask for an email,
  so a person who passed the test can be given one. Email appears on the admin page and in export_labels.py.
- **10 test links created on the server** (named Test 1 … Test 10). The links are in
  labeling_site/.test_links.txt (keep private). The earlier trial links (test-user, test-full-run,
  Test-user-2, Test-user-3; 30 labels) were left untouched. Backup before the change:
  /opt/clickbait/backups/pre_email_2026-12-08_0657.sqlite3 (server time).

- **2026-12-08: trial data cleared.** Deleted the four trial links (test-user, test-full-run, Test-user-2, Test-user-3), all 30 trial labels and all serves on the server. Kept the 10 empty test links. Backup: /opt/clickbait/backups/pre_reset_2026-12-08_0807.sqlite3.
- **2026-12-08: test links are shared, not per person (PI).** One test link is sent to many people. Each person
  enters an email, which starts their own attempt (own token, same 10 videos in the same order). One email, one
  attempt across all test links; entering the same email again on the same link continues an unfinished attempt,
  a finished one can't be retaken. Each attempt is scored by agreement with the Gemini pre-screen labels
  (admin "Test results" table, best score first). Test links have no "Mark done". The export has a test_link
  column. Backup before the change: /opt/clickbait/backups/pre_shared_tests_2026-12-08.sqlite3.
- **2026-12-08: fixed links; per-person answers; no explanatory copy (PI).** The 10 test links are fixed: the admin
  site can no longer create links (test or full-run; `create_link` in app.py exists for use over SSH only). The admin
  page shows only the test: totals, the 10 links, and a Results table with an "Answers" view per person (each test
  video, their label, Gemini's label, time, whether they opened the video/transcript, tab switches, submit time).
  Explanatory paragraphs were removed from the admin and labeling pages. Backup:
  /opt/clickbait/backups/pre_answers_2026-12-08.sqlite3.
- **2026-12-08 (later): main-run links back on the admin site (PI).** The admin page has two parts, Test and
  Main run. Main run: free label slots, videos with all labels, α, a create form (number of videos, optional name),
  and the links table with Copy link and Mark done. Test links stay fixed (the create endpoint makes full-run links
  only).
- **2026-12-08: test answer key is Claude's blind labels, not Gemini's (PI).** Claude labeled the 100-item set
  blind with rubric v1.0 (title, thumbnail, AI summary): 63% agreement with Gemini, κ = 0.26; Gemini called 50
  clickbait, Claude 15 (data/audit/test_set_100_claude_vs_gemini.csv). The test set was rebuilt as 10 clear-cut
  items, 5 clickbait and 5 not by the answer key (Gemini agrees on all 10): positions 6, 31, 47, 63, 80 and
  1, 5, 9, 12, 28 of the 100-item set, shuffled (seed 2026). test_set.csv now has answer_label; scores use it.
  Old set kept as test_set_v2_gemini10.csv. All test attempts and labels were reset (one attempt, 10 labels,
  deleted); the 10 links are unchanged. Backup: /opt/clickbait/backups/pre_answer_key_2026-12-08.sqlite3.
- **2026-12-08: each test link is its own question set; answer key = items where Claude and Gemini agree (PI).**
  The 10 test links are 10 different question sets (100 videos, no overlap), each 5 clickbait and 5 not.
  Claude labeled 336 videos blind with rubric v1.0 (title, thumbnail, AI summary; Gemini's label hidden) over
  four rounds until 50 clickbait and 50 not-clickbait items had Claude's label equal to Gemini's. Overall
  Claude–Gemini agreement on those 336: 47.6% (Gemini over-calls clickbait; candidates were drawn mostly from
  Gemini's clickbait calls). To find enough candidates, Gemini (prescreen v2 prompt) screened 2,500 more
  videos (scripts/prescreen_extra.py, data/prescreen_v2_extra.csv; 5.4% called clickbait). Items Claude
  marked uncertain or borderline were not used; at most 9 videos from one channel (SAIFUL TV) and none twice
  in a link where avoidable. Note: this uses Gemini output to choose test items, an exception to the rule in
  src/prescreen.py; the main-run pool is unaffected. All labels and reasons: data/audit/claude_vs_gemini_labels.csv.
  Sets: labeling_site/test_set.csv (link, position, answer_label). Backup:
  /opt/clickbait/backups/pre_link_sets_2026-12-08.sqlite3.

## 2026-12-11 — Leaderboard saved; combined 100-video test (PI)
- **Leaderboard saved** before any change: data/leaderboard/leaderboard_2026-12-11_1037.csv (193 attempts, scored
  against answer_label), all labels (labels_2026-12-11_1037.csv) and a full DB snapshot
  (pre_final_test_2026-12-11_1037.sqlite3; also on the server in /opt/clickbait/backups/). Contains emails: keep private.
- **Combined test:** one new shared test link ("Combined test", set 11) with all 100 videos of the 10 test links
  (50 clickbait, 50 not by the Claude+Gemini answer key), shuffled (seed 20261211;
  labeling_site/test_set_combined.csv). Same flow: email first, one attempt per email, scored against answer_label.
  Its own leaderboard: the admin page has a "Combined test" part (totals, link, leaderboard); the 10-video
  results are unchanged (checked: 193 attempts, 0 score changes).
- **Email rule is now per test link** (was: one email across all test links), so people who took a 10-video test
  can take the combined test. Same email on the same link: resume if unfinished, otherwise refused.
- Question-set membership moved to a table (test_set_items) so a video can be in its original set and the
  combined set. export_labels.py has a new column test_link_set (the set of the link an attempt came from).
- Backup before deploy: /opt/clickbait/backups/pre_combined_2026-12-11_1108.sqlite3.
- **Next (PI):** the dataset is only ~4% clickbait by Claude's labels. Target: ≥5,000 videos with Claude and Gemini
  agreeing, ≥3,750 not clickbait and ≥1,250 clickbait (3:1); find clickbait-heavy channels and scrape more.

## 2026-12-11 — Rebalancing: scraping more clickbait-prone videos (PI)
- **Why:** by Claude's labels the dataset is ~4% clickbait. Gemini (prescreen v2) has now screened all 7,721
  dataset videos: 7.1% flagged; Claude agrees with ~24% of Gemini's flags (28% when Gemini's p_clickbait ≥ 90).
  Flags concentrate in religion (26%), health (14%) and lifestyle vlogs (13%); agreed clickbait concentrates in
  SAIFUL TV and four waz channels.
- **Target (PI):** ≥ 5,000 videos with Claude and Gemini agreeing: ≥ 3,750 not clickbait, ≥ 1,250 clickbait.
- **Track 1, existing channels:** the 16 channels with a Gemini clickbait rate ≥ 12% (n ≥ 10), plus News Times
  (Claude agreed with 7 of its 8 flags): up to 400 regular uploads each from the 3 years before the latest upload
  (config/rebalance_existing.csv; metadata.scrape_batch = "rebalance_existing"). +3,749 videos.
- **Track 2, new channels:** scripts/discover_clickbait_channels.py searches YouTube (yt-dlp channel search) with
  queries for clickbait-prone genres (waz/amal/tabiz, home/herbal remedies, gossip and "viral" news, mystery,
  political "leaks", money-making, sports rumours, Free Fire, pranks), keeps channels with ≥ 20k subscribers and
  mostly Bengali-script titles, not already in the dataset: 179 channels (config/rebalance_candidates.csv).
  Pilot: 25 regular uploads each from the last year (scrape_batch = "rebalance_pilot"). Channels are then ranked by
  Gemini clickbait rate and the best expanded.
- **Processing:** scripts/run_rebalance_chain.sh — captions, dataset.csv rebuild (same inclusion rule), Bengali
  summaries, Gemini prescreen v2 on every new video. Claude labeling waits for an Anthropic API key (PI).
- Scraper fix: YouTube API calls now retry dropped connections (the first pilot run crashed on one).
- Backup of the video list before rebalancing: data/videos.jsonl.bak_2026-12-11.
- **Per-channel cap (PI, 2026-12-11): no channel may supply more than 5% of the final clickbait class**
  (≤ 62 of 1,250). Guards against a model learning "channel = label". Applied when the final agreed set is
  assembled; channels over the cap contribute a random sample of their agreed clickbait videos.
- **Starter target (PI, 2026-12-11):** a pool of 5,000 videos with ≥ 50% Gemini clickbait (2,500 flagged,
  2,500 not), counting at most 125 flags per channel (5% cap). Note: Claude agreed with ~24% of Gemini's flags
  so far (not ~50%), so 2,500 flags may give ~600-700 agreed clickbait; the loop can be rerun with a higher
  TARGET_CB once Claude's labels show the real rate.
- **scripts/rebalance_loop.py** runs unattended: wait for scrapes → captions (2 workers, 2 s pause each) →
  dataset.csv → summaries → Gemini prescreen → per-channel Gemini rates → expand channels with rate ≥ 20%
  (≥ 15% for politics, PI: politics very important) that are under the cap, up to +300 videos per round from
  their last 3 years (scrape_batch = rebalance_expandN) → repeat. Stops at the target or when no channel is left
  to expand (then new discovery is needed). Sleeps through YouTube quota resets and pauses on caption
  bot-blocks. Log: data_rebalance_loop.log; state: data/rebalance_status.json.
- **2026-12-11 20:48 — starter target reached.** Loop rounds: round 0 processed the ~8,500 new dataset videos
  (new channels flagged at ~21% vs 7% originally); round 1 (deficit-driven: highest-rate channels first, ≤ 75 new
  videos each, aiming at 1.5× the deficit) expanded 8 channels, whose new videos Gemini flagged at 83%.
  Totals: 21,329 scraped, 17,259 in dataset.csv, all screened; Gemini clickbait 3,164 (2,837 with the
  125-per-channel cap), not clickbait 14,095. YouTube-native political channels and gossip channels flag at
  70-96%; politics_talkshow is now the largest clickbait source.
- **Candidate set for Claude labeling:** data/rebalance/candidate_set_5000.csv (scripts/build_candidate_set.py):
  2,500 Gemini-clickbait (all p_clickbait ≥ 85, ≤ 125 per channel) + 2,500 Gemini-not-clickbait (drawn first
  from the same channels, ≤ 125 per channel); 344 channels; no test videos or rubric examples; 92 already have
  an in-session Claude label. Clickbait half: politics 835, religion 764, entertainment 431, health 153, others 317.
  Next: Claude labels all 5,000 blind via the Anthropic API (key pending from PI); keep the videos where Claude
  and Gemini agree, applying the 5% per-channel cap to the final clickbait class.

## 2026-12-12 — final dataset: 5,000 videos, Gemini 1:1

- **PI decision:** the final dataset is 5,000 videos that Gemini labels 2,500 clickbait : 2,500 not
  (data/final_dataset_5000.csv = data/rebalance/candidate_set_5000.csv; selection rules there: ≤ 125 per channel
  in each half, clickbait p_clickbait ≥ 85, no test videos or rubric examples). Claude–Gemini agreement is no
  longer a selection criterion.
- Claude's blind check on 100 random rows (labels in data/rebalance/sample100_review/): Claude calls 39%
  clickbait and agrees with 60% of Gemini's flags after rechecking thumbnails at full size (50% before: the first
  pass used 20-to-a-sheet contact sheets and under-weighted thumbnail text). Lesson: thumbnails must be read at
  full size; misleading thumbnail text alone makes a video clickbait.
- **Labeling site:** full-run links now draw only from the final dataset (items.in_pool, loaded from
  labeling_site/final_pool.csv; Gemini labels stored, never shown). 3,865 new videos added with
  labeling_site/add_items.py; the other 7,000-odd items stay in the database for the tests but are out of the pool.

## 2026-12-12 — test videos mixed into every full link
PI: every full link gets 5 videos from the 100-video test set so each labeler can be scored on that slice.
- `create_link` adds `CHECK_ITEMS = 5` test videos to each new full link: 2 or 3 clickbait by the answer key, drawn at random per link, at random positions among the first 50 items. The labeler cannot tell them apart.
- They use no pool slots and are left out of the pool counts and the agreement numbers. The admin page shows a "Test videos" column (correct / answered so far).
- In `export_labels.py`, rows from full links with `in_pool = 0` are these check videos. Drop them from the dataset.
- Link 233 was already marked done (11 labels), so no existing link was changed.

## 2026-12-14 — one person never labels the same video twice
Found: 178 videos had two labels from the same person, through two of their full links. The site only stopped a single link from getting a video twice. In 14 of the 178 the person contradicted themselves.
- Backup first: data/label_backups/labels_20261214_064033.{sqlite3,sqlite3.gz,csv} (local, private: holds emails), plus /opt/clickbait/backups/labels_20261214_064033.* and pre_dedupe_20261214_064350.sqlite3 on the server.
- Full links now have `person_key`: the email in the name, else the name, without a "12:" number prefix. Creating a full link requires it. A new link skips every video the person's other links hold, and prefers test videos they haven't seen.
- Naming or renaming a link runs `dedupe_person`. It removes repeat videos from the link and refills open links from the pool.
- Fixed the existing data with `dedupe_people.py`. For each repeat, the earliest label was kept. The second label was moved to `duplicate_labels` (kept, not counted, exported as link_kind `full_duplicate`), and its slot went back to the pool. 178 moved, 2 people, 89 each.
- Full-run alpha after the fix: 0.401 (was 0.424). The repeats inflated it, because people mostly agree with themselves.

## 2026-12-16 — "Discard unlabeled" / "Discard all" per link; person-key fix
- Each full link now has two buttons. **Discard unlabeled** is the old "Mark done": the link closes, its labels are kept, and its unlabeled videos go back to the pool. **Discard all** works on open or closed links: the link stops working, every label it gave is moved to `discarded_labels` (kept, but not used in the data, agreement or pool counts), and all its videos go back to the pool. Discarded labels are exported as link_kind `full_discarded` and still count toward the person's Total.
- Fix: `person_key` had used the older test-registration EMAIL_RE (anchored), because a second EMAIL_RE defined later in app.py replaced mine. Names like "spam: a@b.com" were not matched to a@b.com. My regex is now PERSON_EMAIL_RE. `rekey_people.py` re-keyed 8 links; the dedupe found no repeats. The labeler codes in data/labeled/*_2026-12-16.csv were merged to match.

## 2026-12-30 — Benchmark rubric frozen (v1.0)
- **File:** `docs/BENCHMARK_RUBRIC.md`, SHA-256 `0f51d038b2e6679fbc355c00a8da90860480cf3dd26e7e7a2c85f4ead4086c02`. Frozen before any benchmark experiment; any edit
  makes a new version, and results are reported per version.
- **Content:** the labelers' rubric (RUBRIC.md v1.0) regrouped into two checks, with no new criteria:
  Check 1 thumbnail vs. content (T1 is it there, T2 delivered, T3 real, T4 thumbnail text claims/exaggerates);
  Check 2 title vs. content (A–D). Context items H (sensational style only) and S (satire) are recorded but are
  not clickbait by themselves. Inputs: title, thumbnail, transcript (first 6,000 characters).
- **Figure:** `paper/figures/rubric.{pdf,png}` from `scripts/fig_rubric.py`.
- **Feasibility (OpenRouter, 2026-12-30):** all decision models tested (Jev 1.16, Gemini Decision 2, GPT-6 Luna
  Decisions, Liquid d1.3, Microsoft Decision 1.1, Perplexity decider 1.2) accept title + thumbnail + text and
  return probabilities in under about 1 s. None can transcribe text (`extract_text` unsupported). Probing
  Bengali thumbnail text with yes/no questions: Gemini Decision 2 read it correctly; the others caught the
  large word but missed a second phrase. GPT-6 Luna Decisions refused an image-only request (moderation not
  available for images on that endpoint). Generative models (Gemini Flash-Lite, GPT-6 Luna, Claude Haiku 5.5,
  Qwen3-VL-30B) transcribed the Bengali thumbnail text exactly.

## 2026-12-30 — Benchmark rubric v1.1 frozen (replaces v1.0 before any experiment ran)
- **File:** `docs/BENCHMARK_RUBRIC.md` (copy in `docs/rubric_versions/BENCHMARK_RUBRIC_v1.1.md`), SHA-256 `260bbbd6e1fa295a9650b247e590aa79929b315428be18b7492b32de2bd7baf5`.
- **Changes from v1.0 (PI):** descriptive feature names (thumbnail_content_absent, thumbnail_promise_unmet,
  thumbnail_image_fake, thumbnail_text_misleading, title_false_claim, title_withheld_payoff, title_overhyped,
  title_bait_and_switch; context: sensational_style, satire_or_comedy); every question phrased yes = clickbait
  signal; full transcript, capped at 100,000 characters as the first 70,000 + last 30,000 (33 videos affected);
  "no thumbnail text → no"; satire judged from content, not channel.
- **Evaluation design (PI):** 5 channel-grouped folds over all 5,000 videos; decision models run on all videos;
  the rubric classifier is evaluated by 5-fold cross-validation (train on 4 folds, predict the 5th); fold 5 is the
  official test set for expensive models and for others to compare against.

## 2026-12-30 — Benchmark run: input-limit fallback and failure policy

- **Length fallback (PI approved).** The 100,000-character transcript cap is in characters, but Bengali is ~3
  UTF-8 bytes per character, so a capped transcript is ~300 kB. Two decision models rejected 37 videos (the 33
  over the cap plus 4 just under it, from 97,754 characters): Liquid d1.3 (limit 65,536 tokens or 250,000 bytes of
  text) and Microsoft Decision 1.1 (64,000 tokens for state plus questions; it counted ~66,200). The cap was not
  tested against each model's limit before the freeze. Fix: when a model rejects a request as over its input limit,
  it is retried once with the transcript cut to the first 35,000 + last 15,000 characters. Applied to exactly those
  37 videos for those 2 models (flag `transcript_fallback` in the result files); all other models and videos keep
  the frozen input. Report in the methods section. The generative models accept ≥262k tokens and are not affected.
- **Failure policy (recommended to PI).** A refusal by the model (e.g. Gemini Decision 2's content filter: 6
  videos, 5 of them religious, at the time of writing; after all retries the final count is 9 videos, 8 religious) counts as a wrong answer in the headline results, because failures are not random
  and a deployed filter must answer every video. Coverage is reported per model, and answered-only scores and the
  common-subset comparison go in the appendix.
- **Generative lineup (PI, 2026-12-30).** Claude Sonnet 5.6 and GPT-6.2 Sol dropped on cost (Bengali tokenizes
  to ~3.5x more tokens on Claude than on Gemini; estimated $71 and $41 on fold 5). Final generative set: Claude
  Haiku 5.5, GPT-6 Luna, Gemini 3.1 Pro, Gemini 3.1 Flash-Lite, Qwen3-VL 235B, Gemma 4 31B. Their partial results
  (~90–255 videos each) are kept in bench/results/generative_dropped/ and are not analysed.
