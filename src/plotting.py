"""Shared matplotlib style so every report figure looks consistent."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src import config as C

PRIMARY = "#4F46E5"   # indigo
ACCENT = "#0EA5E9"    # sky
MUTED = "#94A3B8"
TEXT = "#1E293B"

plt.rcParams.update({
    "figure.dpi": 120,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "semibold",
    "axes.labelcolor": TEXT,
    "axes.edgecolor": "#CBD5E1",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.7,
    "axes.axisbelow": True,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "legend.frameon": False,
})


def save(name: str):
    plt.tight_layout()
    plt.savefig(C.FIG_DIR / name)
    plt.close("all")


def category_colors(order=None):
    order = order or C.CATEGORY_ORDER
    return [C.CATEGORY_COLORS[c] for c in order]
