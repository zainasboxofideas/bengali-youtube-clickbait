"""Shared figure style for the paper (dataviz reference palette, validated light mode; see README)."""
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]          # project root
RES = ROOT / "bench/results"
FIG = ROOT / "paper/figures"
FIG.mkdir(parents=True, exist_ok=True)

TEXT, TEXT2, GRID = "#191919", "#666666", "#e3e3e3"
# categorical slots in fixed order (validated: scripts/validate_palette.js, light mode, adjacent pairs)
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
MARKERS = ["o", "s", "^", "D", "v", "P"]          # secondary encoding: identity never by colour alone
NOT_CB, CB = "#257de0", "#f47230"

MODELS = ["typesafe/jev-1.16", "google/gemini-decision-2", "openai/gpt-6-luna-decisions",
          "microsoft/microsoft-decision-1.1", "liquid/d1.3", "perplexity/pplx-decider-v1.2"]
NAMES = {"typesafe/jev-1.16": "Jev 1.16", "google/gemini-decision-2": "Gemini Decision 2",
         "openai/gpt-6-luna-decisions": "GPT-6 Luna Decisions", "microsoft/microsoft-decision-1.1": "Microsoft Decision 1.1",
         "liquid/d1.3": "Liquid d1.3", "perplexity/pplx-decider-v1.2": "Perplexity decider 1.2"}
FEATS = ["thumbnail_content_absent", "thumbnail_promise_unmet", "thumbnail_image_fake", "thumbnail_text_misleading",
         "title_false_claim", "title_withheld_payoff", "title_overhyped", "title_bait_and_switch",
         "sensational_style", "satire_or_comedy"]


BAR, BAR_EDGE = "#a9c6de", "#5f8db3"     # muted steel blue, thin darker outline (seaborn-like)
INK = "#333333"


def setup():
    """Plain seaborn-whitegrid look: DejaVu Sans, small type, dotted grid, left/bottom axes only."""
    mpl.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
        "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5,
        "axes.edgecolor": INK, "axes.linewidth": 0.7, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK, "ytick.color": INK, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "axes.grid": True, "grid.color": "#c8c8c8", "grid.linestyle": ":", "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "legend.frameon": False, "pdf.fonttype": 42, "lines.linewidth": 1.2, "lines.markersize": 4,
    })


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(FIG / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", FIG / f"{name}.pdf")
