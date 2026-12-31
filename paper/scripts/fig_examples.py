"""Figure 1: three dataset videos, typeset as a LaTeX table (figures/examples_table.tex).

Only the thumbnails, the three rubric bar charts and the legend swatches are images; every word and number is
LaTeX. Non-sensitive examples chosen by hand (cricket, football, travel). English titles and content lines are
translations of the Bengali title and of the labelers' summary (native-speaker check pending). The Bengali titles
are set by XeTeX in Noto Sans Bengali (scripts/fonts, SIL Open Font License).
    ../.venv/bin/python paper/scripts/fig_examples.py
"""
import re

import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd
from PIL import Image

from style import FEATS, FIG, GROUPS, QUESTION, RES, ROOT, feature_style, setup

setup()
# tick labels in Latin Modern Sans, the font LaTeX uses for the table text (scripts/fonts, GUST Font License)
font_manager.fontManager.addfont(str(ROOT / "paper/scripts/fonts/lmsans10-regular.otf"))
plt.rcParams.update({"font.family": "Latin Modern Sans", "font.size": 8,
                     "hatch.linewidth": 0.5})
EX = [
    ("qWjno7YLXF0",
     "Watch: Australia stopped the first T20 match out of this fear of India | Ind vs Aus 1st T20 2025 Highlights",
     "India vs Australia, first T20: India were 97 for 1 when rain stopped play and the match was called off. "
     "Thumbnail text: \u201cThe suspended match restarts at this new time under the rain rule.\u201d"),
    ("DGF-NDR9pZM",
     "Did Inter Milan hand Real Madrid the night at the Bernab\u00e9u themselves?",
     "Analysis of Real Madrid 2\u20131 Inter: both Madrid goals followed Inter errors, and the video goes through "
     "each one. Thumbnail text: \u201cAt the Bernab\u00e9u, more mistakes than goals!\u201d"),
    ("HUQHAFIgvAA",
     "The only resort on a lonely hill in Bandarban | Ekhaitong Valley | Beware! Not for everyone",
     "A trek to a remote hilltop resort with no electricity or road; the route, costs, food and view are shown. "
     "Thumbnail text: \u201cIn Bangladesh: one hill, one resort!\u201d"),
]
# Bengali titles as published, with the channel / creator name and an emoji removed (channels are not named)
BN = {"qWjno7YLXF0": "দেখুনঃ ভারতের এই ভয়ে অস্ট্রেলিয়া প্রথম T20 ম্যাচটি থামিয়ে দিল Ind vs Aus 1st T20 2025 Highlights",
      "DGF-NDR9pZM": "ইন্টার মিলান নিজ হাতে বার্নাব্যুর রাতটা রিয়াল মাদ্রিদকে উপহার দিয়েছে?",
      "HUQHAFIgvAA": "বান্দারবানে নির্জন পাহাড়ে একটাই রিসোর্ট | Ekhaitong Valley | সাবধান ! সবার জন্য না"}

L = pd.read_csv(ROOT / "data/labeled/labeled_3x_2026-12-30.csv").set_index("video_id")
P = pd.read_csv(RES / "decisions_predictions.csv")
P = P[P.model == "google/gemini-decision-2"]


def tex(s):
    """Escape plain text for LaTeX and use LaTeX quotes and dashes."""
    s = s.replace("\\", r"\textbackslash{}").replace("&", r"\&").replace("%", r"\%").replace("#", r"\#")
    s = s.replace("|", r"\textbar{}").replace("\u201c", "``").replace("\u201d", "''").replace("\u2013", "--")
    return s


def bengali(s):
    """Wrap each run of Bengali script in {\\bn ...}; Latin words stay in the paper's font."""
    return re.sub(r"[\u0980-\u09ff][\u0980-\u09ff\s!?]*[\u0980-\u09ff!?]|[\u0980-\u09ff]",
                  lambda m: r"{\bn " + m.group(0) + "}", tex(s))


def bars(p, k):
    fig, b = plt.subplots(figsize=(2.05, 0.95))
    xs, x = [], 0.0
    for _, fs in GROUPS:
        for _ in fs:
            xs.append(x); x += 1
        x += 0.6
    for xi, f in zip(xs, FEATS):
        face, edge, hatch = feature_style(f)
        b.bar(xi, p[f"feature:{f}"], width=0.86, color=face, edgecolor=edge, hatch=hatch, linewidth=0.6, zorder=3)
    b.set_xlim(-0.7, xs[-1] + 0.7); b.set_ylim(0, 1); b.set_xticks([])
    b.set_yticks([0, 0.5, 1], ["0", "0.5", "1"], fontsize=7)
    b.grid(axis="y", color="#d0d0d0", linestyle=":", linewidth=0.6, zorder=0); b.grid(axis="x", visible=False)
    for sp in ("top", "right"):
        b.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        b.spines[sp].set_linewidth(0.6)
    b.tick_params(axis="y", length=2, width=0.6, pad=1.5)
    fig.savefig(FIG / f"examples_bars_{k}.pdf", bbox_inches="tight", pad_inches=0.01)
    plt.close(fig)


def swatch(f):
    face, edge, hatch = feature_style(f)
    fig = plt.figure(figsize=(0.16, 0.12)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    ax.add_patch(plt.Rectangle((0.03, 0.03), 0.94, 0.94, facecolor=face, edgecolor=edge, hatch=hatch, lw=0.6))
    fig.savefig(FIG / f"examples_key_{f}.pdf"); plt.close(fig)


rows = {k: [] for k in ("thumb", "label", "bn", "en", "video", "direct", "bars", "rubric")}
for k, (vid, title, content) in enumerate(EX, 1):
    p = P[P.video_id == vid].set_index("method").p_clickbait
    votes = int(L.loc[vid, ["label_1", "label_2", "label_3"]].astype(int).sum())
    Image.open(ROOT / f"data/thumbnails/{vid}.jpg").convert("RGB").resize((640, 360), Image.LANCZOS) \
        .save(FIG / f"examples_thumb_{k}.jpg", quality=90)
    bars(p, k)
    rows["thumb"].append(rf"\raisebox{{\dimexpr-\height+1.6ex\relax}}{{\includegraphics[width=\linewidth]{{figures/examples_thumb_{k}.jpg}}}}")
    rows["label"].append(("Clickbait" if votes >= 2 else "Not clickbait") + f" ({votes} of 3 labelers)")
    rows["bn"].append(bengali(BN[vid]))
    rows["en"].append(tex(title))
    rows["video"].append(tex(content))
    rows["direct"].append(f"{p['direct']:.2f}")
    rows["bars"].append(rf"\raisebox{{\dimexpr-\height+1.6ex\relax}}{{\includegraphics[width=\linewidth]{{figures/examples_bars_{k}.pdf}}}}")
    rows["rubric"].append(f"{p['rubric_lr']:.2f}")
for f in FEATS:
    swatch(f)

HEAD = {"thumb": "Thumbnail", "label": "Human labels", "bn": "Title (Bengali)", "en": "Title (English)",
        "video": "What the video shows", "direct": r"$P(\text{clickbait})$, asked directly",
        "bars": r"$\mathbf{x}$: $P(\text{yes})$ for each of the ten rubric questions",
        "rubric": r"$P(\text{clickbait}\mid\mathbf{x})$ \newline $=\sigma(w_0+\mathbf{w}^{\top}\mathbf{x})$"}
out = [r"% generated by scripts/fig_examples.py; do not edit",
       r"\font\bn=""[scripts/fonts/NotoSansBengali-Regular.ttf]/OT:script=beng;language=BEN"" at 8.4pt",
       r"\footnotesize\sffamily\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.15}",
       r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.145\textwidth}"
       r"*{3}{>{\raggedright\arraybackslash}p{0.266\textwidth}}@{}}", r"\toprule"]
LEG = r"\scriptsize\hyphenpenalty=10000\hangindent=1.15em\hangafter=1 "


def legend_rows():
    """Legend for the bar charts: one column per check, one sentence per rubric question."""
    rs = [" & " + " & ".join(rf"\scriptsize\textbf{{{g}}}" for g, _ in GROUPS) + r"\\[0pt]"]
    for i in range(4):
        cells = [LEG + rf"\makebox[1.15em][l]{{\includegraphics[height=1.6ex]{{figures/examples_key_{fs[i]}.pdf}}}}"
                 + tex(QUESTION[fs[i]]) if i < len(fs) else "" for _, fs in GROUPS]
        rs.append(" & " + " & ".join(cells) + r"\\[0pt]")
    return rs


SEP = {"thumb": r"\\\noalign{\vskip 6pt}", "video": r"\\[4pt]", "bars": r"\\\noalign{\vskip 2pt}"}
for key in rows:
    head = HEAD[key] if key in ("direct", "bars", "rubric") else r"\textit{" + HEAD[key] + "}"
    out.append(head + " & " + " & ".join(rows[key]) + SEP.get(key, r"\\[1.5pt]"))
    if key in ("video", "direct"):
        out.append(r"\midrule")
    if key == "bars":
        out += legend_rows() + [r"\midrule"]
out.append(r"\bottomrule\end{tabular}")
(FIG / "examples_table.tex").write_text("\n".join(out) + "\n")
print("wrote", FIG / "examples_table.tex")
