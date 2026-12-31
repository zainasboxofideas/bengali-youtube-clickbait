# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
- **Labelers** (about 10, hired by the PI; Bengali speakers). Each opens a personal link and labels Bengali
  YouTube videos one at a time as Clickbait or Not clickbait, over a ~2-week labeling period, for hours at a
  stretch. They use a mix of laptops and phones, so both must work equally well.
- **Admin / manager** (mostly a third-party manager, day to day; the PI checks in occasionally). Creates
  test links and full-run links, names them when handing them out, watches progress and labeler quality,
  and marks links done.

## Product Purpose
A labeling site for the first Bengali YouTube clickbait dataset (title, thumbnail, transcript), built for a
journal paper. It collects 3 independent human labels per video (majority vote) and screens labelers with a
fixed 100-video test round first. Success: accurate, independent labels from attentive labelers, and a
manager who can run the labeling without the research team.

## Operating Context
- Labeling page: one video at a time; shows the title, thumbnail, a Bengali AI summary of the transcript,
  the full transcript on request, and a YouTube link (never the channel). No going back, no relabeling.
  Rubric page at `/rubric` (Bengali and English).
- Admin page: test links (same 100 videos for everyone; agreement with Gemini and with other labelers) and
  full-run links (a set number of videos reserved from a pool of 3 × |data| label slots; "Mark done"
  returns unlabeled videos to the pool).
- Hosted on a small VPS (FastAPI + SQLite, plain HTML/CSS/JS, no build step) at an sslip.io HTTPS address.

## Capabilities and Constraints
- Server-enforced rules: only the current item is ever sent; labels can't be changed; time on item is
  measured on the server. Copy/selection on item content is blocked and counted (a signal, not proof).
- **The admin page must not expose the dataset**: no export or bulk data view, because a third party runs
  it. Labels leave the server only over SSH.
- Constants fixed in code: 3 labels per video, 100 test videos.
- Bilingual UI: English with Bengali alongside on the labeling page; text must render well in Bengali script.

## Brand Commitments
None. A neutral research tool: no institution name, logo, or branding.

## Evidence on Hand
Real data only: 7,721 videos (5,742 long, 1,979 Shorts), Bengali AI summaries, Gemini pre-screen labels for
the test set (`labeling_site/test_set.csv`). No labels collected yet.

## Product Principles
1. Labeling speed without carelessness: the decision is always one click or key away, and nothing on the
   page pushes the labeler toward an answer.
2. Independence of labels: never show other people's labels, AI verdicts, or the channel to labelers.
3. The manager sees quality at a glance (who is fast, who disagrees, who is done) without seeing the data.
4. Bengali first-class: Bengali text is never an afterthought in type, size, or line height.
