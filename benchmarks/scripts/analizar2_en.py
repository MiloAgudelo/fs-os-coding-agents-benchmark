"""Analysis of resultados2-*.json (real projects). Generates English figures 2–4 at 300 dpi.

Adapted from experimentos/analizar2.py without modifying original scripts or data.
Usage: python analizar2_en.py
"""

import json
import math
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parent / "data" / "phase2"
FIG = HERE.parent.parent / "figures"
FIG.mkdir(parents=True, exist_ok=True)

CONF = {
    "linux-ext4": "Linux · ext4",
    "linux-xfs": "Linux · XFS",
    "linux-btrfs": "Linux · Btrfs",
    "win2025-ntfs-defender": "Windows Server · NTFS + Defender",
    "win2025-ntfs-exclusion": "Windows Server · NTFS (excluded)",
    "win2025-devdrive": "Windows Server · Dev Drive (ReFS)",
    "win11-portatil-C-ntfs": "Windows 11 laptop · NTFS",
    "win11-portatil-D-refs": "Windows 11 laptop · ReFS (D:)",
}
PROY = {
    "create-t3-app": "create-t3-app (OSS)",
    "t3code": "T3 Code (OSS)",
    "project-a": "Private Project A (content app)",
    "project-b": "Private Project B (inventory)",
    "project-c": "Private Project C (npm monorepo)",
    "project-d": "Private Project D (Astro site)",
}
OPS = {
    "git_clone": "git clone",
    "install_frio": "cold install",
    "install_tibio": "warm install",
    "borrar_deps": "delete deps",
    "worktree_x5": "5 × worktree",
    "git_status": "git status",
    "rg_todo": "rg -uu",
    "rg_gitignore": "rg",
    "borrar_todo": "delete all",
}

datos = {}
for f in DATA_DIR.glob("resultados2-*.json"):
    d = json.loads(f.read_text(encoding="utf-8"))
    datos[d["meta"]["etiqueta"]] = d
confs = [c for c in CONF if c in datos]
BASE = "linux-ext4"


def estado(c, p):
    pr = datos[c]["proyectos"].get(p)
    if pr is None:
        return "not measured"
    if "error" in pr or not pr.get("rondas"):
        return "failed"
    return "ok"


def med(c, p, op):
    if estado(c, p) != "ok":
        return None
    return datos[c]["proyectos"][p].get("mediana", {}).get(op)


# Slowdown factor relative to Linux ext4: VPS configurations only (identical hardware)
# and only projects measured across ALL compared configurations.
confs_vps = [c for c in confs if not c.startswith("win11-")]
proys_comunes = [p for p in PROY if all(estado(c, p) == "ok" for c in confs_vps)]
factor = {}
for c in confs_vps:
    for o in OPS:
        r = []
        for p in proys_comunes:
            a, b = med(c, p, o), med(BASE, p, o)
            if a and b and b > 0.005:
                r.append(a / b)
        factor[(c, o)] = math.exp(statistics.mean(math.log(x) for x in r)) if r else float("nan")

# Figure 2: slowdown factor heatmap (VPS, common projects)
ops_fig = [o for o in OPS if o != "rg_gitignore"]
M = np.array([[factor[(c, o)] for o in ops_fig] for c in confs_vps])
fig, ax = plt.subplots(figsize=(10, 0.62 * len(confs_vps) + 1.8))
im = ax.imshow(np.log10(M), cmap="RdYlGn_r", vmin=-0.3, vmax=2.2, aspect="auto")
ax.set_xticks(range(len(ops_fig)), [OPS[o] for o in ops_fig], rotation=30, ha="right", fontsize=9)
ax.set_yticks(range(len(confs_vps)), [CONF[c] for c in confs_vps], fontsize=9)
for i in range(len(confs_vps)):
    for j in range(len(ops_fig)):
        v = M[i, j]
        txt = "–" if math.isnan(v) else (f"{v:.1f}×" if v < 10 else f"{v:.0f}×")
        ax.text(
            j,
            i,
            txt,
            ha="center",
            va="center",
            fontsize=8.5,
            color="white" if (not math.isnan(v) and math.log10(v) > 1.75) else "black",
        )
ax.set_title(
    f"Slowdown factor relative to Linux ext4 (geometric mean across {len(proys_comunes)} common VPS projects)",
    fontsize=10.5,
)
fig.colorbar(im, ax=ax, label="log10(factor)", shrink=0.82)
fig.tight_layout()
fig.savefig(FIG / "fig2-slowdown-factor.png", dpi=300)
plt.close(fig)

# Figure 3: full agent task cycle (clone + cold install + 5 worktrees + rg -uu + delete all)
CICLO = ["git_clone", "install_frio", "worktree_x5", "rg_todo", "borrar_todo"]
proys = [p for p in PROY if any(estado(c, p) == "ok" for c in confs)]
fig, ax = plt.subplots(figsize=(11, 5.4))
w = 0.82 / len(confs)
y_min = 5.0
for k, c in enumerate(confs):
    ys = []
    ests = []
    for p in proys:
        est = estado(c, p)
        ests.append(est)
        if est == "ok":
            vals = [med(c, p, o) for o in CICLO]
            ys.append(sum(vals) if all(v is not None for v in vals) else 0)
        else:
            ys.append(0)
    xs = [i + k * w for i in range(len(proys))]
    ax.bar(xs, ys, width=w, label=CONF[c])
    for x, y, est in zip(xs, ys, ests):
        if est == "failed":
            ax.text(x, y_min * 1.08, "✗", ha="center", va="bottom", fontsize=8.5, color="#b00", fontweight="bold")
ax.set_xticks(
    [i + 0.41 - w / 2 for i in range(len(proys))],
    [PROY[p] for p in proys],
    rotation=15,
    ha="right",
    fontsize=8.5,
)
ax.set_ylabel("Seconds (median; log scale)")
ax.set_yscale("log")
ax.set_ylim(bottom=y_min, top=3200)
ax.set_title("Full AI-agent task cycle: clone + cold install + 5 worktrees + search + delete", fontsize=10.5)
ax.legend(fontsize=7.5, ncol=2, loc="upper right")
ax.text(
    0.01,
    0.96,
    "✗ = failure recorded in JSON; blank gap = not measured or no error record",
    transform=ax.transAxes,
    fontsize=7.5,
    color="#444",
    va="top",
)
ax.grid(axis="y", alpha=0.3)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / "fig3-agent-cycle.png", dpi=300)
plt.close(fig)

# Figure 4: per-operation breakdown for T3 Code (VPS only) and create-t3-app (all configs)
for p, nombre, lista_confs in (
    ("t3code", "fig4-t3code.png", confs_vps),
    ("create-t3-app", "fig4b-create-t3-app.png", confs),
):
    if not any(estado(c, p) == "ok" for c in lista_confs):
        continue
    ops = ["git_clone", "install_frio", "install_tibio", "borrar_deps", "worktree_x5", "rg_todo"]
    fig, axes = plt.subplots(1, len(ops), figsize=(15, 0.48 * len(lista_confs) + 1.9), sharey=True)
    etiquetas_y = []
    for c in lista_confs:
        pr = datos[c]["proyectos"].get(p)
        n_r = len(pr.get("rondas", [])) if pr else 0
        etiquetas_y.append(f"{CONF[c]} (n={n_r})" if n_r == 1 else CONF[c])
    for ax, o in zip(axes, ops):
        vals = []
        for c in lista_confs:
            if estado(c, p) == "ok":
                pr = datos[c]["proyectos"][p]
                v = [r[o] for r in pr["rondas"] if o in r]
                vals.append((statistics.median(v), min(v), max(v)))
            else:
                vals.append((0, 0, 0))
        vmax = max(v[2] for v in vals) or 1.0
        ax.barh(
            range(len(lista_confs)),
            [v[0] for v in vals],
            xerr=[[v[0] - v[1] for v in vals], [v[2] - v[0] for v in vals]],
            capsize=2,
            ecolor="#555",
            color=[
                "#2a7f62" if c.startswith("linux") else "#3b6ea8" if c.startswith("win2025") else "#c0662b"
                for c in lista_confs
            ],
        )
        ax.set_xlim(0, vmax * 1.24)
        for i, v in enumerate(vals):
            ax.text(v[2] + vmax * 0.02, i, f"{v[0]:.1f}", va="center", fontsize=7.5)
        ax.set_title(OPS[o], fontsize=9.5)
        ax.grid(axis="x", alpha=0.3)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(range(len(lista_confs)), etiquetas_y, fontsize=8.5)
    axes[0].invert_yaxis()
    fig.supxlabel("Seconds (median; error bars: min–max; n=1 indicates a single run due to time constraints)", fontsize=8.5)
    fig.suptitle(PROY[p], fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / nombre, dpi=300)
    plt.close(fig)

print("Generated English figures in:", FIG)
for img in sorted(FIG.glob("*.png")):
    print(" ", img.name, img.stat().st_size, "bytes")
