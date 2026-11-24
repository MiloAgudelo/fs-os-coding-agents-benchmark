"""Consolida resultados-*.json en una tabla (CSV y Markdown) y genera las figuras del artículo.

Uso: python analizar.py   (lee los JSON de esta carpeta, escribe en ./figuras y ./resumen.*)
"""

import json
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).parent
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)

NOMBRES = {
    "linux-ext4-nativo": "Linux · ext4 (nativo)",
    "linux-ext4-loop": "Linux · ext4 (loop)",
    "linux-xfs-loop": "Linux · XFS (loop)",
    "linux-btrfs-loop": "Linux · Btrfs (loop)",
    "win2025-C-ntfs-defender": "WS2025 · NTFS + Defender",
    "win2025-C-ntfs-exclusion-defender": "WS2025 · NTFS con exclusión",
    "win2025-D-devdrive-refs": "WS2025 · Dev Drive (ReFS)",
    "local-win11-C-ntfs": "Win11 portátil · NTFS (C:)",
    "local-win11-D-refs": "Win11 portátil · ReFS (D:)",
    "local-win11-E-ntfs": "Win11 portátil · NTFS (E:)",
}
ORDEN = list(NOMBRES)
METRICAS = {
    "git_clone": "git clone",
    "pnpm_install_frio": "pnpm install (frío)",
    "pnpm_install_tibio": "pnpm install (tibio)",
    "borrar_node_modules": "borrar node_modules",
    "git_worktree_add_x5": "5 × git worktree add",
    "git_status": "git status",
    "rg_buscar": "rg -uu (con node_modules)",
    "rg_buscar_respetando_gitignore": "rg (respeta .gitignore)",
    "micro_crear_10k": "crear 10 000 archivos",
    "micro_stat_10k": "recorrer y stat 10 000",
    "micro_borrar_10k": "borrar 10 000 archivos",
}

datos = {}
for f in AQUI.glob("resultados-*.json"):
    d = json.loads(f.read_text(encoding="utf-8"))
    datos[d["meta"]["etiqueta"]] = d
conf = [c for c in ORDEN if c in datos]


def stats(c, m):
    v = [r[m] for r in datos[c]["rondas"]]
    return statistics.median(v), min(v), max(v)


# Tabla resumen
filas = ["| Configuración | SO | FS | " + " | ".join(METRICAS.values()) + " |",
         "|---|---|---|" + "---|" * len(METRICAS)]
csv = ["configuracion,so,fs," + ",".join(METRICAS)]
for c in conf:
    meta = datos[c]["meta"]
    meds = [stats(c, m)[0] for m in METRICAS]
    filas.append(f"| {NOMBRES[c]} | {meta['so'][:28]} | {meta['fs']} | " + " | ".join(f"{x:.2f}" for x in meds) + " |")
    csv.append(f"{c},{meta['so']},{meta['fs']}," + ",".join(f"{x:.4f}" for x in meds))
(AQUI / "resumen.md").write_text("\n".join(filas) + "\n", encoding="utf-8")
(AQUI / "resumen.csv").write_text("\n".join(csv) + "\n", encoding="utf-8")

# Metadatos de entorno
env = ["| Configuración | CPU lógicas | Git | Node | pnpm | ripgrep | Archivos en node_modules |", "|---|---|---|---|---|---|---|"]
for c in conf:
    m = datos[c]["meta"]
    env.append(f"| {NOMBRES[c]} | {m['cpus']} | {m['git'].replace('git version ', '')} | {m['node']} | {m['pnpm']} | "
               f"{m['rg'].split()[1]} | {datos[c]['rondas'][0].get('contar_archivos_node_modules', '?')} |")
(AQUI / "entornos.md").write_text("\n".join(env) + "\n", encoding="utf-8")

COLOR = {"Linux": "#2a7f62", "WS2025": "#3b6ea8", "Win11": "#c0662b"}


def color(c):
    return next(v for k, v in COLOR.items() if NOMBRES[c].startswith(k))


def barras(metricas, archivo, titulo, log=False):
    n = len(metricas)
    fig, axes = plt.subplots(1, n, figsize=(4.2 * n, 0.42 * len(conf) + 1.6), sharey=True)
    if n == 1:
        axes = [axes]
    for ax, m in zip(axes, metricas):
        y = range(len(conf))
        meds = [stats(c, m) for c in conf]
        ax.barh(list(y), [s[0] for s in meds], color=[color(c) for c in conf],
                xerr=[[s[0] - s[1] for s in meds], [s[2] - s[0] for s in meds]], capsize=2, ecolor="#555")
        for i, s in enumerate(meds):
            ax.text(s[0], i, f" {s[0]:.2f}", va="center", fontsize=7.5)
        ax.set_title(METRICAS[m], fontsize=10)
        ax.set_xlabel("segundos (mediana; barras: mín–máx)", fontsize=8)
        if log:
            ax.set_xscale("log")
        ax.grid(axis="x", alpha=0.3)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(range(len(conf)), [NOMBRES[c] for c in conf], fontsize=8.5)
    axes[0].invert_yaxis()
    fig.suptitle(titulo, fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / archivo, dpi=200)
    plt.close(fig)


barras(["pnpm_install_frio", "pnpm_install_tibio", "borrar_node_modules"], "fig2-dependencias.png",
       "Ciclo de dependencias de un monorepo real (create-t3-app)")
barras(["git_clone", "git_worktree_add_x5", "rg_buscar"], "fig3-git-busqueda.png",
       "Operaciones de Git y búsqueda que repite un agente")
barras(["micro_crear_10k", "micro_stat_10k", "micro_borrar_10k"], "fig4-micro.png",
       "Micro-benchmark de 10 000 archivos de 1 KB")

# Figura 5: factor de lentitud respecto a Linux ext4 nativo
if "linux-ext4-nativo" in datos:
    base = "linux-ext4-nativo"
    ms = ["pnpm_install_frio", "pnpm_install_tibio", "borrar_node_modules", "git_worktree_add_x5", "micro_crear_10k",
          "micro_borrar_10k"]
    otros = [c for c in conf if c != base]
    fig, ax = plt.subplots(figsize=(9, 0.45 * len(otros) + 1.8))
    w = 0.8 / len(ms)
    for j, m in enumerate(ms):
        b = stats(base, m)[0]
        ax.barh([i + j * w for i in range(len(otros))], [stats(c, m)[0] / b for c in otros], height=w, label=METRICAS[m])
    ax.axvline(1, color="k", lw=0.8)
    ax.set_xscale("log")
    ax.set_yticks([i + 0.4 - w / 2 for i in range(len(otros))], [NOMBRES[c] for c in otros], fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("veces más lento que Linux ext4 nativo (escala log; 1 = igual)")
    ax.legend(fontsize=7.5, loc="lower right")
    ax.grid(axis="x", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "fig5-factor.png", dpi=200)
    plt.close(fig)

print((AQUI / "resumen.md").read_text(encoding="utf-8"))
print((AQUI / "entornos.md").read_text(encoding="utf-8"))
