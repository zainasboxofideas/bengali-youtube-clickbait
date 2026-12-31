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


def setup():
    from matplotlib import font_manager
    for f in (Path(__file__).parent / "fonts").glob("*.ttf"):   # Liberation Sans, SIL Open Font License
        font_manager.fontManager.addfont(str(f))
    mpl.rcParams.update({
        "font.family": "Liberation Sans", "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5,
        "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "xtick.color": TEXT2, "ytick.color": TEXT2,
        "text.color": TEXT, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "legend.frameon": False, "pdf.fonttype": 42, "lines.linewidth": 2, "lines.markersize": 5,
    })


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(FIG / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", FIG / f"{name}.pdf")
