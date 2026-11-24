"""Draws the PRISMA 2020 flow diagram (Figure 1, English) at 300 dpi using counts from prisma.md.

Adapted from articulo/fig1_prisma.py without modifying the original script or figure.
Usage: python fig1_prisma_en.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
FIG = HERE / "figuras"
FIG.mkdir(parents=True, exist_ok=True)

fig, ax = plt.subplots(figsize=(9, 10))
ax.set_xlim(0, 100)
ax.set_ylim(0, 110)
ax.axis("off")


def box(x, y, w, h, text, color="#eef3f8"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", fc=color, ec="#33475b", lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.6, wrap=True)


def arrow(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", color="#33475b", lw=1.1))


for y, label in ((92, "Identification"), (55, "Screening"), (12, "Included")):
    ax.text(1, y, label, rotation=90, fontsize=10, fontweight="bold", va="center", color="#33475b")

box(
    6,
    92,
    44,
    14,
    "Records identified from databases\n(n = 767)\nOpenAlex (n = 424) · arXiv (n = 283)\nSemantic Scholar (n = 60)",
)
box(56, 94, 40, 10, "Removed before screening:\nduplicates (n = 124)", "#f7f0e6")
arrow(50, 99, 56, 99)

box(6, 70, 44, 10, "Records screened by title and abstract\n(n = 643)")
box(
    56,
    64,
    40,
    22,
    "Records excluded (n = 581)\nE1 out of scope (n = 514)\nE2 no DOI/arXiv ID (n = 33)\nE3 prior to 2015 (n = 13)\nE4 other language (n = 7)\nE5 non-academic (n = 14)",
    "#f7f0e6",
)
arrow(28, 92, 28, 80.8)
arrow(50, 75, 56, 75)

box(6, 44, 44, 10, "Records assessed for eligibility\n(n = 62)")
box(
    56,
    36,
    40,
    24,
    "Records excluded (n = 21)\nOutside FS/OS or environment focus (n = 10)\nOverlap with included study (n = 7)\nForensic, no performance data (n = 2)\nNo quantitative results (n = 1)\nLanguage (n = 1)",
    "#f7f0e6",
)
arrow(28, 70, 28, 54.8)
arrow(50, 49, 56, 49)

box(
    6,
    2,
    44,
    20,
    "Studies included in review (n = 41)\nA. File systems (n = 11)\nB. OS & developer environment (n = 6)\nC. Software dev workloads (n = 8)\nD. AI coding agents (n = 16)",
    "#e6f2ea",
)
arrow(28, 44, 28, 22.8)

fig.tight_layout()
out = FIG / "fig1-prisma-en.png"
fig.savefig(out, dpi=300)
plt.close(fig)
print("Generated:", out, out.stat().st_size, "bytes")
