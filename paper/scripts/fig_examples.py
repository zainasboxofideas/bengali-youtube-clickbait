"""Figure: three dataset videos with thumbnail, translated title, content, human votes and Gemini Decision 2 answers.

Non-sensitive examples chosen by hand (travel / sports / lifestyle). Titles and content lines are English translations
of the Bengali title and of the labelers' summary (native-speaker check pending).
    ../.venv/bin/python paper/scripts/fig_examples.py
"""
import textwrap

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Circle, FancyBboxPatch
from PIL import Image

from style import FEATS, RES, ROOT, TEXT, TEXT2, save, setup

setup()
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 7})
BLUE, RED, GRAYBAR = "#1f6fd1", "#d93a3b", "#e6e6e6"
EX = [
    ("X7D53AQmzkk", "Clickbait (3 of 3)",
     "The fight to survive 24 hours on a terrifying island | Living on an island for 24 hrs challenge",
     "A couple's relaxed island holiday: swimming with turtles, a drone tour, lunch on the beach, sandcastles. "
     "No shipwreck, fire or fight to survive."),
    ("DGF-NDR9pZM", "Not clickbait (0 of 3)",
     "Did Inter Milan hand Real Madrid the night at the Bernab\u00e9u themselves?",
     "Analysis of Real Madrid 2\u20131 Inter: both Madrid goals followed Inter errors, and the video goes through "
     "each one. Thumbnail text: \u201cAt the Bernab\u00e9u, more mistakes than goals!\u201d"),
    ("HUQHAFIgvAA", "Not clickbait (0 of 3)",
     "The only resort on a lonely hill in Bandarban | Ekhaitong Valley | Beware! Not for everyone",
     "A trek to a remote hilltop resort with no electricity or road; the route, costs, food and view are shown. "
     "Thumbnail text: \u201cIn Bangladesh: one hill, one resort!\u201d"),
]
SHORT = {"thumbnail_content_absent": "thumb: content absent", "thumbnail_promise_unmet": "thumb: promise unmet",
         "thumbnail_image_fake": "thumb: image fake", "thumbnail_text_misleading": "thumb: text misleading",
         "title_false_claim": "title: false claim", "title_withheld_payoff": "title: withheld payoff",
         "title_overhyped": "title: overhyped", "title_bait_and_switch": "title: bait and switch",
         "sensational_style": "sensational style", "satire_or_comedy": "satire or comedy"}

L = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv").set_index("video_id")
P = pd.read_csv(RES / "decisions_predictions.csv")
P = P[P.model == "google/gemini-decision-2"]

fig = plt.figure(figsize=(7.0, 5.0))
LEFT, gapx = 0.155, 0.022
W = (1 - LEFT - 2 * gapx) / 3
ROWS = {"thumb": (0.705, 0.285), "label": (0.645, 0.045), "title": (0.535, 0.10), "video": (0.385, 0.14),
        "probs": (0.345, 0.03), "bars": (0.035, 0.30)}
hdr = fig.add_axes([0, 0, LEFT - 0.01, 1]); hdr.set_axis_off(); hdr.set_xlim(0, 1); hdr.set_ylim(0, 1)
for key, lab in (("thumb", "Thumbnail"), ("label", "Human labels"), ("title", "Title\n(translated)"),
                 ("video", "What the\nvideo shows"), ("probs", "Gemini Decision 2:\nP(clickbait)")):
    y0, h = ROWS[key]
    hdr.text(0.0, y0 + h - 0.004 if key != "probs" else y0 + h / 2, lab, fontsize=6.6, color=TEXT2,
             va="top" if key != "probs" else "center", linespacing=1.2)
for k, (vid, verdict, title, content) in enumerate(EX):
    x0 = LEFT + k * (W + gapx)
    p = P[P.video_id == vid].set_index("method").p_clickbait
    votes = L.loc[vid, ["label_1", "label_2", "label_3"]].astype(int).tolist()
    col = RED if sum(votes) >= 2 else BLUE
    y0, h = ROWS["thumb"]
    ax = fig.add_axes([x0, y0, W, h]); ax.set_axis_off()
    ax.imshow(Image.open(ROOT / f"data/thumbnails/{vid}.jpg").convert("RGB").resize((640, 360)), aspect="auto")
    y0, h = ROWS["label"]
    t = fig.add_axes([x0, y0, W, h]); t.set_axis_off(); t.set_xlim(0, W * 7.0); t.set_ylim(0, h * 5.0)
    t.add_patch(FancyBboxPatch((0, 0.02), 1.15, 0.18, boxstyle="round,pad=0,rounding_size=0.05", fc=col, ec="none"))
    t.text(0.07, 0.11, verdict, color="white", fontsize=6.8, va="center")
    for j, v in enumerate(votes):
        t.add_patch(Circle((1.32 + j * 0.15, 0.11), 0.055, fc=RED if v else BLUE, ec="none"))
    for key, txt, size, wrap in (("title", title, 6.8, 44), ("video", content, 6.3, 47)):
        y0, h = ROWS[key]
        t = fig.add_axes([x0, y0, W, h]); t.set_axis_off()
        t.text(0, 1, "\n".join(textwrap.wrap(txt, wrap)), fontsize=size, color=TEXT, va="top", linespacing=1.3,
               transform=t.transAxes)
    y0, h = ROWS["probs"]
    t = fig.add_axes([x0, y0, W, h]); t.set_axis_off()
    t.text(0, 0.5, f"direct {p['direct']:.2f}", fontsize=6.8, color=TEXT, va="center", transform=t.transAxes)
    t.annotate("", xy=(0.47, 0.5), xytext=(0.31, 0.5), xycoords="axes fraction",
               arrowprops=dict(arrowstyle="-|>", color=TEXT2, lw=0.8, mutation_scale=6))
    good = (p["rubric_lr"] >= 0.5) == (sum(votes) >= 2)
    t.text(0.50, 0.5, f"rubric classifier {p['rubric_lr']:.2f}", fontsize=6.8, color=TEXT, va="center",
           transform=t.transAxes)
    y0, h = ROWS["bars"]
    b = fig.add_axes([x0, y0, W * 0.86, h])
    vals = [p[f"feature:{f}"] for f in FEATS]
    ys = list(range(len(FEATS)))
    b.barh(ys, [1] * len(ys), color=GRAYBAR, height=0.6)
    b.barh(ys, vals, color=[RED if not f.startswith(("sens", "sat")) else "#8c8c8c" for f in FEATS], height=0.6)
    for y, v in zip(ys, vals):
        b.text(1.03, y, f"{v:.2f}", va="center", fontsize=5.8, color=TEXT2)
    b.set_yticks(ys, [SHORT[f] for f in FEATS] if k == 0 else [""] * len(ys), fontsize=6.2)
    if k == 0:
        for lab in b.get_yticklabels():
            lab.set_color(TEXT2)
    b.invert_yaxis(); b.set_xlim(0, 1); b.set_xticks([])
    b.tick_params(length=0, pad=3)
    for sp in b.spines.values():
        sp.set_visible(False)
    b.grid(False)
fig.text(LEFT, 0.0, "Bars: the model's probability of \u201cyes\u201d to each rubric question (red: signs of deception; gray: "
         "context). Dots: the three labelers (red = said clickbait).", fontsize=6, color=TEXT2)
save(fig, "examples")
