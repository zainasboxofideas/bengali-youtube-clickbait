"""Figure: benchmark overview -- inputs, the two requests (direct and ten rubric questions), and the predictors.

Replaces the earlier rubric diagram. Question wording abbreviated from the frozen rubric v1.1.
    ../.venv/bin/python paper/scripts/fig_method.py
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image

from style import ROOT, TEXT, TEXT2, save, setup

setup()
plt.rcParams.update({"font.family": "Ubuntu Sans", "font.size": 7})
BLUE, RED, GRAY = "#1f6fd1", "#d93a3b", "#8c8c8c"
FILL = {"in": "#f4f6f9", "thumb": "#eaf2fc", "title": "#fdecec", "ctx": "#f2f2f2", "out": "#ffffff"}
MONO = "Ubuntu Sans Mono"

fig = plt.figure(figsize=(7.0, 3.05))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 70); ax.set_ylim(0, 30.5); ax.set_axis_off()


def box(x, y, w, h, fc, ec="#c9ced6", ls="-", r=0.6, lw=0.7):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls))


def arrow(x0, y0, x1, y1, color=TEXT2, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=7, lw=0.8, color=color,
                                 ls=ls, connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))


def head(x, y, s, size=7.6, color=TEXT, **kw):
    ax.text(x, y, s, fontsize=size, color=color, va="top", **kw)


# --- column 1: inputs
head(0.5, 30.0, "Model inputs", 7.2, TEXT2)
box(0.5, 18.2, 13.5, 10.6, FILL["in"])
im = Image.open(ROOT / "data/thumbnails/X7D53AQmzkk.jpg").convert("RGB").resize((320, 180))
ax.imshow(im, extent=(1.3, 13.2, 21.0, 27.7), zorder=3)
head(1.3, 20.8, "Thumbnail (up to 1280\u00d7720),\nincl. text written on it", 6.3, TEXT, linespacing=1.2)
box(0.5, 13.0, 13.5, 4.3, FILL["in"])
head(1.3, 16.6, "Title", 7.2); head(1.3, 15.1, "Bengali, as published", 6.3, TEXT2)
box(0.5, 4.8, 13.5, 7.3, FILL["in"])
head(1.3, 11.4, "Transcript", 7.2)
head(1.3, 9.9, "full Bengali auto-captions,\nunpunctuated; median 8.7k\ncharacters (head + tail if\n> 100k)", 6.3, TEXT2,
     linespacing=1.2)
ax.text(0.5, 3.6, "labelers also had a summary and the\nvideo link; models never see these,\nthe channel or engagement counts", fontsize=6, color=TEXT2, va="top", linespacing=1.2)

# --- column 2: the two requests
head(17.0, 30.0, "Two separate requests to each LLM", 7.2, TEXT2)
box(17.0, 24.2, 27.0, 4.6, "#ffffff")
head(17.8, 28.1, "Direct question", 7.6)
head(17.8, 26.6, "\u201cIs this video clickbait?\u201d, with the definition and\nboth checks summarized", 6.3, TEXT2, linespacing=1.2)

box(17.0, 1.0, 27.0, 22.3, "#ffffff")
head(17.8, 22.6, "Rubric: ten yes/no questions (frozen v1.1)", 7.6)
groups = [("Check 1  \u00b7  thumbnail vs. content", FILL["thumb"], BLUE,
           [("content absent", "people, objects or events missing or minor?"),
            ("promise unmet", "promised outcome not delivered?"),
            ("image fake", "fake, edited or out-of-context image?"),
            ("text misleading", "text on it exaggerates the video?")]),
          ("Check 2  \u00b7  title vs. content", FILL["title"], RED,
           [("false claim", "claim the video contradicts?"),
            ("withheld payoff", "holds back the point, then little?"),
            ("overhyped", "alarm the video does not justify?"),
            ("bait and switch", "promised topic only in passing?")]),
          ("Context  \u00b7  not clickbait on its own", FILL["ctx"], GRAY,
           [("sensational style", "caps, emoji, urgency words?"), ("satire or comedy", "obvious joke or parody?")])]
y = 20.9
for title, fc, ec, items in groups:
    hgt = 1.8 + 1.35 * len(items)
    box(17.6, y - hgt, 25.8, hgt, fc, ec="none", r=0.4)
    ax.add_patch(plt.Rectangle((17.6, y - hgt + 0.25), 0.35, hgt - 0.5, fc=ec, ec="none"))
    ax.text(18.5, y - 0.35, title, fontsize=6.5, color=TEXT, va="top")
    for k, (name, q) in enumerate(items):
        yy = y - 1.8 - k * 1.35
        ax.text(18.5, yy, name, fontsize=6.3, color=TEXT, va="top")
        ax.text(26.2, yy, q, fontsize=6.0, color=TEXT2, va="top")
    y -= hgt + 0.45

# arrows inputs -> requests
for yy in (23.5, 15.1, 8.5):
    ax.plot([14.0, 15.3], [yy, yy], color=TEXT2, lw=0.8)
ax.plot([15.3, 15.3], [8.5, 26.5], color=TEXT2, lw=0.8)
arrow(15.3, 26.5, 16.95, 26.5)
arrow(15.3, 12.0, 16.95, 12.0)
ax.plot([15.3, 15.3], [12.0, 12.0], color=TEXT2)

# --- column 3: predictors
head(47.6, 30.0, "Predictors", 7.2, TEXT2)
box(47.6, 23.2, 21.9, 5.6, "#ffffff")
head(48.4, 28.1, "Direct", 7.4)
head(48.4, 26.6, "cutoff 0.5, or a cutoff tuned on\ntraining videos", 6.3, TEXT2, linespacing=1.2)
box(47.6, 15.8, 21.9, 6.2, "#ffffff")
head(48.4, 21.3, "Any feature (literal rule)", 7.4)
head(48.4, 19.8, "clickbait if any of the eight\ndeception features \u2265 0.5", 6.3, TEXT2, linespacing=1.2)
box(47.6, 3.6, 21.9, 11.0, "#fbf3f3", ec=RED, lw=0.9)
head(48.4, 13.9, "Rubric classifier", 7.6)
ax.text(48.4, 11.6, r"$P(\mathrm{clickbait}\mid\mathbf{x}) = \sigma(w_0 + \mathbf{w}^{\top}\mathbf{x})$", fontsize=7.2,
        color=TEXT, va="top")
head(48.4, 9.1, "logistic regression on the ten answer\nprobabilities: 11 parameters, L2 chosen by\n"
     "channel-grouped inner CV; calibrated,\ninterpretable coefficients", 6.3, TEXT2, linespacing=1.2)
box(47.6, 0.3, 21.9, 2.5, FILL["in"], ls=(0, (3, 2)))
ax.text(58.55, 1.55, "human majority labels (training folds)", fontsize=6.2, color=TEXT2, ha="center", va="center")
arrow(58.55, 2.85, 58.55, 3.55, ls="-")

arrow(44.1, 26.5, 47.5, 26.5)
ax.text(45.8, 27.0, "p(yes)", fontsize=6.2, color=TEXT2, ha="center", va="bottom")
ax.plot([44.1, 45.8], [11.5, 11.5], color=TEXT2, lw=0.8)
ax.plot([45.8, 45.8], [9.0, 18.9], color=TEXT2, lw=0.8)
arrow(45.8, 18.9, 47.5, 18.9)
arrow(45.8, 9.0, 47.5, 9.0)
ax.text(45.05, 14.0, "10 \u00d7 p(yes)", fontsize=6.2, color=TEXT2, ha="center", va="center", rotation=90)
save(fig, "method")
