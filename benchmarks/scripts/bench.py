"""Benchmark de sistema de archivos para flujos de desarrollo con agentes de IA.

Mide, en la carpeta que se le pase, las operaciones que un agente repite todo el tiempo:
clonar, crear worktrees, instalar dependencias, borrar node_modules, buscar con ripgrep,
`git status`, y un micro-benchmark de muchos archivos pequeños.

Uso:  python bench.py CARPETA_DE_TRABAJO ETIQUETA [--reps N]
Salida: resultados-<ETIQUETA>.json y .csv junto a este script.
Requiere en el PATH: git, node, pnpm (o corepack), rg.
"""

import argparse
import csv
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

REPO = "https://github.com/t3-oss/create-t3-app.git"
COMMIT = "main"  # se registra el SHA real en los resultados
WIN = os.name == "nt"


def sh(cmd, cwd=None, check=True):
    r = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"{cmd}: {r.stderr[-800:]}")
    return r.stdout.strip()


def rmtree(p: Path):
    if not p.exists():
        return
    if WIN:  # rmdir de cmd es mucho más rápido y tolera rutas largas
        subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(p)], capture_output=True)
    else:
        subprocess.run(["rm", "-rf", str(p)])


def timed(fn):
    t = time.perf_counter()
    fn()
    return time.perf_counter() - t


def fs_info(path: Path) -> str:
    try:
        if WIN:
            drive = str(path.resolve())[:2]
            return sh(["powershell", "-NoProfile", "-Command",
                       f"(Get-Volume -DriveLetter {drive[0]}).FileSystemType"])
        return sh(["findmnt", "-n", "-o", "FSTYPE", "-T", str(path)])
    except Exception as e:  # noqa: BLE001
        return f"? ({e})"


def micro_files(base: Path, n=10000):
    """Crear, leer (stat) y borrar n archivos de 1 KB en 100 carpetas."""
    d = base / "micro"
    rmtree(d)
    data = b"x" * 1024

    def crear():
        for i in range(100):
            sub = d / f"d{i:03d}"
            sub.mkdir(parents=True)
            for j in range(n // 100):
                (sub / f"f{j:04d}.txt").write_bytes(data)

    def recorrer():
        total = 0
        for root, _dirs, files in os.walk(d):
            for f in files:
                total += os.stat(os.path.join(root, f)).st_size
        assert total == n * 1024

    out = {"micro_crear_10k": timed(crear), "micro_stat_10k": timed(recorrer)}
    out["micro_borrar_10k"] = timed(lambda: rmtree(d))
    return out


def una_ronda(base: Path, pnpm: list[str]):
    r = {}
    repo = base / "repo"
    rmtree(repo)
    r["git_clone"] = timed(lambda: sh(["git", "clone", "-q", REPO, str(repo)]))
    r["sha"] = sh(["git", "rev-parse", "HEAD"], cwd=repo)
    store = base / "pnpm-store"
    rmtree(store)
    sh(pnpm + ["config", "set", "store-dir", str(store), "--location", "project"], cwd=repo, check=False)
    r["pnpm_install_frio"] = timed(lambda: sh(pnpm + ["install", "--frozen-lockfile", "--ignore-scripts",
                                                      "--store-dir", str(store)], cwd=repo))
    r["contar_archivos_node_modules"] = sum(len(f) for _r, _d, f in os.walk(repo / "node_modules"))
    r["git_status"] = timed(lambda: sh(["git", "status", "--porcelain"], cwd=repo))
    r["rg_buscar"] = timed(lambda: sh(["rg", "-c", "-uu", "useState", "."], cwd=repo, check=False))
    r["rg_buscar_respetando_gitignore"] = timed(lambda: sh(["rg", "-c", "useState", "."], cwd=repo, check=False))
    r["borrar_node_modules"] = timed(lambda: rmtree(repo / "node_modules"))
    r["pnpm_install_tibio"] = timed(lambda: sh(pnpm + ["install", "--frozen-lockfile", "--ignore-scripts",
                                                       "--store-dir", str(store)], cwd=repo))

    def worktrees():
        for i in range(5):
            sh(["git", "worktree", "add", "-q", "-b", f"agente-{i}", str(base / f"wt{i}")], cwd=repo)
    r["git_worktree_add_x5"] = timed(worktrees)
    for i in range(5):
        sh(["git", "worktree", "remove", "--force", str(base / f"wt{i}")], cwd=repo, check=False)
    r.update(micro_files(base))
    rmtree(repo)
    rmtree(store)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("etiqueta")
    ap.add_argument("--reps", type=int, default=3)
    a = ap.parse_args()
    base = Path(a.carpeta) / "bench-fs"
    base.mkdir(parents=True, exist_ok=True)
    pnpm = ["pnpm.cmd" if WIN else "pnpm"] if shutil.which("pnpm") else (["corepack.cmd" if WIN else "corepack", "pnpm"])
    meta = {
        "etiqueta": a.etiqueta, "carpeta": str(base), "fs": fs_info(base),
        "so": platform.platform(), "cpu": platform.processor() or platform.machine(),
        "cpus": os.cpu_count(), "python": sys.version.split()[0],
        "git": sh(["git", "--version"]), "node": sh(["node", "--version"]),
        "pnpm": sh(pnpm + ["--version"]), "rg": sh(["rg", "--version"]).splitlines()[0],
        "fecha": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    print(json.dumps(meta, ensure_ascii=False), flush=True)
    rondas = []
    for i in range(a.reps):
        r = una_ronda(base, pnpm)
        rondas.append(r)
        print(f"ronda {i + 1}: " + ", ".join(f"{k}={v:.2f}" for k, v in r.items() if isinstance(v, float)), flush=True)
    claves = [k for k, v in rondas[0].items() if isinstance(v, float)]
    mediana = {k: statistics.median(r[k] for r in rondas) for k in claves}
    out = Path(__file__).with_name(f"resultados-{a.etiqueta}.json")
    out.write_text(json.dumps({"meta": meta, "mediana": mediana, "rondas": rondas}, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    with open(out.with_suffix(".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["etiqueta", "fs", "metrica", "ronda", "segundos"])
        for i, r in enumerate(rondas, 1):
            for k in claves:
                w.writerow([a.etiqueta, meta["fs"], k, i, f"{r[k]:.4f}"])
    print("MEDIANAS", json.dumps(mediana, indent=1))
    rmtree(base)


if __name__ == "__main__":
    main()
