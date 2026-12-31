"""Figure: three dataset videos with thumbnail, translated title, content, human votes and Gemini Decision 2 answers.

Non-sensitive examples chosen by hand (travel / sports / lifestyle). Titles and content lines are English translations
of the Bengali title and of the labelers' summary (native-speaker check pending).
    ../.venv/bin/python paper/scripts/fig_examples.py
"""
import textwrap
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle
from PIL import Image, ImageDraw, ImageFont

from style import FEATS, GROUPS, QUESTION, RES, ROOT, TEXT, TEXT2, feature_style, save, setup

setup()
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "hatch.linewidth": 0.5})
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
# Bengali titles as published, with the channel / creator name and an emoji removed (channels are not named)
BN = {"X7D53AQmzkk": "ভয়ংকর দ্বীপে ২৪ ঘণ্টা বেঁচে থাকার লড়াই | Living On A Island For 24 Hrs Challenge",
      "DGF-NDR9pZM": "ইন্টার মিলান নিজ হাতে বার্নাব্যুর রাতটা রিয়াল মাদ্রিদকে উপহার দিয়েছে?",
      "HUQHAFIgvAA": "বান্দারবানে নির্জন পাহাড়ে একটাই রিসোর্ট | Ekhaitong Valley | সাবধান ! সবার জন্য না"}
BN_FONT = Path(__file__).parent / "fonts/NotoSansBengali-Regular.ttf"   # SIL Open Font License


def bengali(text, width_in, pt, dpi=600):
    """Render a Bengali title with proper shaping (Pillow + raqm), wrapped to width_in inches; Bengali words use
    Noto Sans Bengali, other words (Latin, '|') use DejaVu Sans like the rest of the figure. Returns an RGBA image."""
    from matplotlib import font_manager
    px = round(pt / 72 * dpi)
    bn = ImageFont.truetype(str(BN_FONT), px, layout_engine=ImageFont.Layout.RAQM)
    la = ImageFont.truetype(font_manager.findfont("DejaVu Sans"), round(px * 0.86), layout_engine=ImageFont.Layout.RAQM)
    pick = lambda w: bn if any("\u0980" <= ch <= "\u09ff" for ch in w) else la
    space, maxw = la.getlength(" "), width_in * dpi
    lines, cur, x = [], [], 0.0
    for w in text.split():
        wl = pick(w).getlength(w)
        if cur and x + space + wl > maxw:
            lines.append(cur); cur, x = [], 0.0
        x = x + (space if cur else 0) + wl
        cur.append(w)
    lines.append(cur)
    lh = round(px * 1.55)
    img = Image.new("RGBA", (round(maxw), lh * len(lines) + round(px * 0.5)), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    for i, ws in enumerate(lines):
        x = 0.0
        for w in ws:
            f = pick(w)
            d.text((x, i * lh + round(px * 1.15)), w, font=f, fill=(25, 25, 25, 255), anchor="ls")
            x += f.getlength(w) + space
    return img


L = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv").set_index("video_id")
P = pd.read_csv(RES / "decisions_predictions.csv")
P = P[P.model == "google/gemini-decision-2"]

fig = plt.figure(figsize=(7.0, 6.4))
LEFT, gapx = 0.155, 0.022
W = (1 - LEFT - 2 * gapx) / 3
ROWS = {"thumb": (0.78, 0.215), "label": (0.737, 0.034), "bn": (0.655, 0.075), "title": (0.592, 0.07),
        "video": (0.47, 0.1), "probs": (0.437, 0.03), "bars": (0.262, 0.16), "final": (0.215, 0.03)}
hdr = fig.add_axes([0, 0, LEFT - 0.01, 1]); hdr.set_axis_off(); hdr.set_xlim(0, 1); hdr.set_ylim(0, 1)
for key, lab in (("thumb", "Thumbnail"), ("label", "Human labels"), ("bn", "Title\n(Bengali)"), ("title", "Title\n(translated)"),
                 ("video", "What the\nvideo shows"), ("probs", "P(is this clickbait)"), ("bars", "P(yes) for each\nrubric question"),
                 ("final", "P(is this clickbait\n| rubric scores)")):
    y0, h = ROWS[key]
    mid = key in ("probs", "final")
    hdr.text(0.0, y0 + h / 2 if mid else y0 + h - 0.004, lab, fontsize=6.6, color=TEXT if mid or key == "bars" else TEXT2,
             va="center" if mid else "top", linespacing=1.2)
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
    y0, h = ROWS["bn"]
    t = fig.add_axes([x0, y0, W, h]); t.set_axis_off()
    im = bengali(BN[vid], W * 7.0, 6.6)
    t.imshow(im, extent=(0, im.width, im.height, 0)); t.set_xlim(0, im.width)
    t.set_ylim(h * 6.4 * 600, 0)
    for key, txt, size, wrap in (("title", title, 6.8, 40), ("video", content, 6.3, 41)):
        y0, h = ROWS[key]
        t = fig.add_axes([x0, y0, W, h]); t.set_axis_off()
        t.text(0, 1, "\n".join(textwrap.wrap(txt, wrap)), fontsize=size, color=TEXT, va="top", linespacing=1.3,
               transform=t.transAxes)
    for key, val in (("probs", p["direct"]), ("final", p["rubric_lr"])):
        y0, h = ROWS[key]
        t = fig.add_axes([x0, y0, W, h]); t.set_axis_off(); t.set_xlim(0, 1); t.set_ylim(0, 1)
        t.text(0, 0.5, f"{val:.2f}", fontsize=7.6, color=TEXT, va="center", fontweight="bold")
        t.add_patch(Rectangle((0.16, 0.3), 0.8, 0.4, facecolor="#ececec", edgecolor="none"))
        t.add_patch(Rectangle((0.16, 0.3), 0.8 * val, 0.4, facecolor=RED if val >= 0.5 else BLUE, edgecolor="none"))
        t.plot([0.56, 0.56], [0.18, 0.82], color=TEXT, lw=0.6)
        t.text(0.56, 0.95, "0.5", fontsize=5, color=TEXT2, ha="center", va="bottom")
    y0, h = ROWS["bars"]
    b = fig.add_axes([x0, y0, W, h])
    xs, x = [], 0.0
    for g, fs in GROUPS:
        for f in fs:
            xs.append(x); x += 1
        x += 0.6
    for xi, f in zip(xs, FEATS):
        face, edge, hatch = feature_style(f)
        b.bar(xi, p[f"feature:{f}"], width=0.86, color=face, edgecolor=edge, hatch=hatch, linewidth=0.6, zorder=3)
    b.set_xlim(-0.7, xs[-1] + 0.7)
    b.set_ylim(0, 1)
    b.set_xticks([])
    b.set_yticks([0, 0.5, 1], ["0", "0.5", "1"] if k == 0 else ["", "", ""], fontsize=6)
    b.grid(axis="y", color="#d0d0d0", linestyle=":", linewidth=0.6, zorder=0)
    b.grid(axis="x", visible=False)
    for sp in ("top", "right"):
        b.spines[sp].set_visible(False)
    b.spines["left"].set_linewidth(0.6)
    b.spines["bottom"].set_linewidth(0.6)
    b.tick_params(axis="y", length=2, width=0.6)

# legend: one column per check, bold header, one sentence per question (Terminal-Bench Fig. 8 style)
lg = fig.add_axes([LEFT, 0.0, 1 - LEFT, 0.2]); lg.set_axis_off(); lg.set_xlim(0, 3); lg.set_ylim(0, 5.4)
for c, (g, fs) in enumerate(GROUPS):
    lg.text(c * 1.03, 5.15, g, fontsize=6.6, fontweight="bold", color=TEXT, va="center")
    for i, f in enumerate(fs):
        face, edge, hatch = feature_style(f)
        y = 4.25 - i * 1.2
        lg.add_patch(Rectangle((c * 1.03, y - 0.3), 0.075, 0.6, facecolor=face, edgecolor=edge, hatch=hatch, lw=0.6))
        lg.text(c * 1.03 + 0.1, y, "\n".join(textwrap.wrap(QUESTION[f], 37)), fontsize=6, color=TEXT, va="center",
                linespacing=1.1)
save(fig, "examples")
