"""Figure: the two-check clickbait rubric (docs/BENCHMARK_RUBRIC.md v1.1), for the paper.

    ../.venv/bin/python scripts/fig_rubric.py      ->  paper/figures/rubric.{pdf,png}
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parent.parent / "paper/figures"
INK, MUTED = "#1f2937", "#6b7280"
THUMB, TITLE, CONTENT, CTX, DEC = "#dbeafe", "#fde68a", "#e5e7eb", "#f3f4f6", "#fee2e2"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
fig, ax = plt.subplots(figsize=(10, 6.8))
ax.set_xlim(0, 100)
ax.set_ylim(0, 72)
ax.axis("off")


def box(x, y, w, h, fc, title, lines=(), dashed=False, tsize=10):
    """lines: strings, or (feature_name, question) pairs; a pair takes two rows (name, then the question)."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec=INK,
                                lw=1.1, ls="--" if dashed else "-"))
    ax.text(x + w / 2, y + h - 2.0, title, ha="center", va="top", fontsize=tsize, weight="bold", color=INK)
    yy = y + h - 6.4
    for ln in lines:
        text, sig = ln if isinstance(ln, tuple) else (ln, "")
        step = 5.4 if sig else 3.2
        if sig:
            ax.text(x + 1.4, yy, text, ha="left", va="top", fontsize=8.2, color=INK, family="DejaVu Sans Mono",
                    weight="bold")
            ax.text(x + 1.4, yy - 2.6, sig, ha="left", va="top", fontsize=7.8, color=MUTED)
        else:
            ax.text(x + 1.4, yy, text, ha="left", va="top", fontsize=8.3, color=INK,
                    family="DejaVu Sans Mono" if "_" in text else "DejaVu Sans")
        yy -= step


def arrow(p, q, **kw):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=11, lw=1.1, color=INK,
                                 shrinkA=2, shrinkB=2, **kw))


# inputs
box(1, 52, 16, 12, THUMB, "Thumbnail", ["image, and any", "text written on it"])
box(1, 31, 16, 10, TITLE, "Title", ["Bengali"])
box(1, 8, 16, 12, CONTENT, "Video content", ["full transcript", "(auto-captions)"])

# checks
box(26, 38, 41, 29, THUMB, "Check 1: thumbnail vs. content", [
    ("thumbnail_content_absent", "people / objects / events missing or minor in the video?"),
    ("thumbnail_promise_unmet", "promised outcome not delivered?"),
    ("thumbnail_image_fake", "fake, or old / edited image shown out of context?"),
    ("thumbnail_text_misleading", "text on it claims or exaggerates beyond the video?"),
    ])
box(26, 3, 41, 31, TITLE, "Check 2: title vs. content", [
    ("title_false_claim", "a claim the video contradicts or never supports?"),
    ("title_withheld_payoff", "holds back the point, then little or nothing?"),
    ("title_overhyped", "alarm or superlatives the video does not justify?"),
    ("title_bait_and_switch", "promised topic in passing, at the end, or replaced?"),
    "A question title that the video answers is fine."])

# decision
box(74, 27, 25, 19, DEC, "Overall label", [
    "Clickbait if any feature",
    "clearly signals it:",
    "\u201cWould a typical viewer",
    "who clicked feel fooled?\u201d"])
box(74, 3, 25, 15, CTX, "Context (not clickbait alone)", [
    "sensational_style",
    "satire_or_comedy"], dashed=True, tsize=8.6)

# arrows: inputs -> checks
arrow((17.8, 58), (25.6, 58))
arrow((17.8, 36), (25.6, 22))
arrow((17.8, 13.5), (25.6, 13.5))
arrow((17.8, 16), (25.6, 44), connectionstyle="arc3,rad=-0.15")
# checks -> decision
arrow((66.8, 52), (73.6, 41), connectionstyle="arc3,rad=-0.1")
arrow((66.8, 19), (73.6, 32), connectionstyle="arc3,rad=0.1")
arrow((86.5, 18.4), (86.5, 26.4), ls=":")

ax.text(50, 71.3, "Two-check clickbait rubric (same rules for human labelers and models)", ha="center",
        fontsize=11, weight="bold", color=INK)
ax.text(46.5, 0.6, "Each feature is a yes/no question; yes = clickbait signal. Context features are not clickbait on "
        "their own.", ha="center", va="top", fontsize=7.8, color=MUTED, style="italic")
ax.text(70.6, 36.5, "any\nsignal", ha="center", va="center", fontsize=7.5, color=MUTED)

OUT.mkdir(parents=True, exist_ok=True)
for ext in ("pdf", "png"):
    fig.savefig(OUT / f"rubric.{ext}", bbox_inches="tight", dpi=200)
print("wrote", OUT / "rubric.pdf")
