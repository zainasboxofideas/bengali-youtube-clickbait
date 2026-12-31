# What user-experience data to collect: a short literature review (2026-12-02)

**Proposal under discussion:** every item gets a single clickbait judgment. A random 10–20% subset also
gets a detailed questionnaire about how the viewer experiences the video.

**Status:** I wrote this from abstracts and web summaries, not full texts. Check each citation against the
paper before using it in the manuscript.

## 1. What the literature measures

### Clickbait strength, not just yes/no
The Webis Clickbait Corpus 2017 was labeled by 5 crowd workers per post on a 4-point scale: not, slightly,
considerably, heavily (0 / .33 / .66 / 1). It supports both a binary label and a "clickbait strength"
regression task ([Potthast et al., COLING 2018](https://aclanthology.org/C18-1127/);
[Clickbait Challenge 2017](https://arxiv.org/abs/1812.10847)).

The same one-click scale would work for our main label at no extra cost.

### Click intention and curiosity
- [Molina, Sundar et al., CHI 2021](https://pike.psu.edu/publications/chi21.pdf) ran three studies.
  Participants did **not** reliably click, read or share more for headlines that automated classifiers call
  clickbait, and clickbait did not raise curiosity more than non-clickbait. Four classifiers agreed only
  47% of the time.
- The theory behind measuring curiosity is Loewenstein's information-gap theory (1994), and the
  forward-reference account of clickbait language (Blom & Hansen, 2015).

So intention to click and curiosity are the standard outcome measures, and whether clickbait actually
raises them is an open question.

### Credibility and trust
- [Kaushal & Vemuri, IEEE Trans. Technology & Society, 2021](https://blogs.iiit.ac.in/?p=18460):
  clickbait headlines lowered perceived credibility (N=200, with article content held constant).
  Epistemic curiosity and age related to how readily people engage with clickbait. A Hindi follow-up
  found no effect on credibility or click-through, which is relevant to South Asian audiences.
- [Munger, Luca, Nagler & Tucker, Public Opinion Quarterly 2020](https://csmapnyu.org/research/academic-research/the-null-effects-of-clickbait-headlines-on-polarization-trust-and-learning):
  older and non-Democrat respondents prefer clickbait more. They found no effect of clickbait on
  polarization, trust in media, or learning.
- [Luca et al., J. Experimental Political Science 2022](https://ideas.repec.org/a/cup/jexpos/v9y2022i2p267-277_9.html):
  part of the population prefers clickbait outlets *because* they trust them more.

### Emotion and arousal
[Pengnate, Online Information Review 2019](https://unpaywall.org/10.1108%2FOIR-05-2018-0172) measured
arousal with pupil dilation and with the **Self-Assessment Manikin (SAM)** questionnaire. Clickbait was
more arousing than neutral headlines and less than news headlines, and arousal predicted intention to
read. SAM is a pictorial questionnaire that doesn't depend on language, so it suits Bengali respondents.

### Different headline styles cause different reactions
[Scacco & Muddiman, Engaging News Project 2016](https://engagingnewsproject.org/research/clickbait-headlines/)
compared headline styles. Question headlines drew more negative reactions and lower expected engagement
than traditional ones. Forward-reference headlines ("you won't believe…") did about as well as
traditional ones.

So it is worth recording *which* tactic is present, not only whether the item is clickbait.

### What happens after the click: disappointment and feeling betrayed
A representative Croatian survey (N=1,009) measured readers' satisfaction or disappointment with the
content behind clickbait headlines ([Hrčak/CEEOL](https://ceeol.com/search/article-detail?id=1083419)).
Other work describes clickbait as leaving users feeling betrayed.

Expectation–confirmation theory (Oliver 1980; Bhattacherjee 2001) provides the standard way to measure
this: what the viewer expected, whether it was confirmed, and how satisfied they were.

### How people think about clickbait, and warnings
[Shrestha et al. (N=770)](https://par.nsf.gov/servlets/purl/10524360) studied people's mental models of
clickbait and how they respond to clickbait warnings. Many users have simple mental models of clickbait.

### Misleading thumbnails
- [ThumbnailTruth / "Separating Clicks from Baits" (ICWSM 2027)](https://arxiv.org/abs/2607.23739) label
  whether a thumbnail is misleading relative to the video.
- I found **no peer-reviewed viewer study** of how YouTube thumbnails affect click decisions. That is a
  gap we could fill.

### Who the annotator is matters
The "perspectivist" literature argues that disagreement on subjective tasks is often signal, not noise,
and recommends releasing each annotator's label together with annotator background information instead
of only the majority vote. See [Cabitza et al. 2023](https://aclanthology.org/2022.nlperspectives-1.pdf),
the [overview of its assumptions and challenges](https://arxiv.org/abs/2405.05860), and
[Xu & Jurgens 2026](https://arxiv.org/abs/2601.09065).

## 2. What we could collect

### For every item (main labeling)
| Measure | Format | Why |
|---|---|---|
| Clickbait strength | 4-point: not / slightly / considerably / heavily | Webis standard; gives binary plus strength |
| *(already logged)* time on item, YouTube link opened, focus losses | automatic | data-quality checks |

### For the detailed subset (10–20%)
Ask these after the main label, so the questions can't influence it.

**Before the content, from the title and thumbnail:**
| # | Construct | Example item (7-point unless noted) | Source |
|---|---|---|---|
| 1 | Click intention | "How likely would you be to click this video?" | Molina 2021; Scacco & Muddiman 2016 |
| 2 | Curiosity | "How curious are you about what this video contains?" | Loewenstein 1994; Molina 2021 |
| 3 | Expected content | "In one line, what do you expect this video to show?" (free text) | expectation–confirmation |
| 4 | Arousal and valence | SAM pictorial scales | Pengnate 2019 |
| 5 | Credibility | "How believable is this title/thumbnail?" | Kaushal & Vemuri 2021 |
| 6 | Perceived manipulation | "This looks designed to make me click rather than to inform me" | persuasion knowledge |
| 7 | What drives the judgment | title / thumbnail / both / neither | ThumbnailTruth; our thumbnail question |
| 8 | Tactics present | multi-select: question, "you won't believe…", exaggeration, shocked face, arrows/circles, edited or fake image, numbers/lists, ALL CAPS/emojis, other | Scacco & Muddiman; Blom & Hansen |
| 9 | Familiarity | "Do you recognize the person/topic?" (yes/no) | domain knowledge (the Gemini "Tisha" error) |
| 10 | Confidence | "How sure are you of your clickbait label?" | perspectivist work |

**After the content (only if the transcript or video is shown):**
| # | Construct | Example item |
|---|---|---|
| 11 | Expectation met | "Did the video deliver what the title/thumbnail promised?" |
| 12 | Disappointment / feeling misled | "Would you feel misled if you had clicked?" |
| 13 | Trust in the creator | "Would you trust other videos from this creator?" |
| 14 | Harm | "Could believing this title cause harm (health, money, religion, safety)?" |

### Once per participant
Age band, gender, country (Bangladesh / India-West Bengal / other), education, daily YouTube time, Shorts
use, self-rated digital/media literacy, and a short epistemic curiosity scale (Kaushal & Vemuri link it to
clickbait). Avoid political or religious affiliation unless the study design needs it; these are sensitive
categories under most ethics rules.

## 3. Design notes
1. **Three labelers can't support claims about users.** Measures 1–14 describe *viewers*. With 3 hired
   labelers they can only be reported as "annotator perceptions". For real user-experience findings,
   recruit a separate, larger pool (e.g. 30–60 Bengali-speaking YouTube viewers) to complete only the
   detailed subset. Each would rate about 50–100 items, giving several ratings per item.
2. **Ethics approval.** Collecting perceptions and demographics is human-subjects research. Elsevier Q1
   journals will ask for IRB/ethics approval and informed consent. Get it before collecting.
3. **Same subset for everyone, chosen at random.** Draw it randomly, stratified by category and format, so
   that between-rater statistics are meaningful.
4. **Order effects.** Answering the detailed questions can prime later binary labels. Either always ask
   the detailed questions after the main label, or put the detailed subset in its own block. Test for
   contamination by comparing labels before and after.
5. **Keep it short.** The subset questionnaire should take ≤ 60–90 s: single-item measures, 7-point scales,
   1 free-text field. Include 1–2 attention checks per session.
6. **Bengali wording.** Translate and back-translate every item, and pilot it with 3–5 native speakers.
7. **Data release.** Release each participant's labels with anonymized background information, following
   the perspectivist recommendation.
