"""Benchmark de FS con proyectos reales (versión 2: varios proyectos, clon desde espejo local).

Uso:
  python bench2.py ESPEJOS CARPETA_DE_TRABAJO ETIQUETA [--reps N] [--solo p1,p2]

ESPEJOS es una carpeta con clones `--mirror` de cada repositorio (<nombre>.git), preparada antes
y fuera del tiempo medido. Así `git clone` mide el sistema de archivos y no la red.
El gestor de paquetes y su versión salen del campo `packageManager` de cada proyecto (corepack);
sin ese campo se usa npm.
Salida: resultados2-<ETIQUETA>.json junto a este script (se escribe tras cada proyecto).
"""

import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

PROYECTOS = ["create-t3-app", "t3code", "project-a", "project-b", "project-c", "project-d"]
WIN = os.name == "nt"


def sh(cmd, cwd=None, check=True, env=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=env, shell=False)
    if check and r.returncode != 0:
        raise RuntimeError(f"{cmd}: {(r.stderr or r.stdout)[-1200:]}")
    return r.stdout.strip()


def exe(n):
    if WIN:
        for ext in (".cmd", ".exe"):
            p = shutil.which(n + ext)
            if p:
                return p
    return shutil.which(n) or n


def rmtree(p: Path):
    if not p.exists():
        return
    if WIN:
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
            return sh(["powershell", "-NoProfile", "-Command",
                       f"(Get-Volume -DriveLetter {str(path.resolve())[0]}).FileSystemType"])
        return sh(["findmnt", "-n", "-o", "FSTYPE", "-T", str(path)])
    except Exception as e:  # noqa: BLE001
        return f"? ({e})"


def contar(p: Path) -> int:
    """Archivos reales: no entra en symlinks ni en junctions de Windows (pnpm los usa)."""
    total = 0
    for root, dirs, files in os.walk(p):
        dirs[:] = [d for d in dirs if not os.path.isjunction(os.path.join(root, d))]
        total += len(files)
    return total


def contar_rg(repo: Path) -> int:
    """Archivos que recorre `rg -uu` (en Windows sigue junctions, en Linux no sigue symlinks)."""
    out = subprocess.run(["rg", "--files", "-uu", "."], cwd=repo, capture_output=True)
    return out.stdout.count(b"\n")


def gestor(repo: Path):
    pkg = json.loads((repo / "package.json").read_text(encoding="utf-8"))
    pm = (pkg.get("packageManager") or "npm").split("+")[0]
    nombre = pm.split("@")[0]
    if (repo / "pnpm-lock.yaml").exists():
        nombre = "pnpm"
    corepack = exe("corepack")
    if nombre == "pnpm":
        base = [corepack, "pnpm"] if "@" in pm else [corepack, "pnpm@10"]
        return pm, base, lambda store: ["install", "--frozen-lockfile", "--ignore-scripts", "--store-dir", str(store)]
    base = [exe("npm")]
    return pm, base, lambda store: ["ci", "--ignore-scripts", "--no-audit", "--no-fund", "--cache", str(store)]


def ronda(espejo: Path, base: Path, env):
    r = {}
    repo = base / "repo"
    store = base / "store"
    rmtree(repo)
    rmtree(store)
    r["git_clone"] = timed(lambda: sh(["git", "clone", "-q", "--no-local", str(espejo), str(repo)]))
    pm, cmd, args = gestor(repo)
    r["gestor"] = pm
    sh(cmd + ["--version"], cwd=repo, env=env)  # descarga el gestor fuera del tiempo medido
    r["install_frio"] = timed(lambda: sh(cmd + args(store), cwd=repo, env=env))
    r["archivos_repo_mas_deps"] = contar(repo)
    r["archivos_vistos_por_rg"] = contar_rg(repo)
    r["git_status"] = timed(lambda: sh(["git", "status", "--porcelain"], cwd=repo))
    r["rg_todo"] = timed(lambda: sh(["rg", "-c", "-uu", "function", "."], cwd=repo, check=False))
    r["rg_gitignore"] = timed(lambda: sh(["rg", "-c", "function", "."], cwd=repo, check=False))
    r["borrar_deps"] = timed(lambda: rmtree_nm(repo))
    r["install_tibio"] = timed(lambda: sh(cmd + args(store), cwd=repo, env=env))

    def worktrees():
        for i in range(5):
            sh(["git", "worktree", "add", "-q", "-b", f"agente-{i}", str(base / f"wt{i}")], cwd=repo)
    r["worktree_x5"] = timed(worktrees)
    r["borrar_todo"] = timed(lambda: (rmtree(repo), [rmtree(base / f"wt{i}") for i in range(5)]))
    rmtree(store)
    return r


def rmtree_nm(repo: Path):
    """Borra todos los node_modules (raíz y paquetes del monorepo)."""
    objetivos = []
    for root, dirs, _f in os.walk(repo):
        if "node_modules" in dirs:
            objetivos.append(Path(root) / "node_modules")
            dirs.remove("node_modules")
        if ".git" in dirs:
            dirs.remove(".git")
    for p in objetivos:
        rmtree(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("espejos")
    ap.add_argument("carpeta")
    ap.add_argument("etiqueta")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--solo", default="")
    ap.add_argument("--sufijo", default="", help="sufijo del archivo de salida (para dividir una configuración en partes)")
    ap.add_argument("--reps-t3code", type=int, default=None, help="rondas para t3code (por tiempo)")
    a = ap.parse_args()
    espejos = Path(a.espejos)
    base = Path(a.carpeta) / "bench2-fs"
    rmtree(base)
    base.mkdir(parents=True)
    env = dict(os.environ, COREPACK_ENABLE_DOWNLOAD_PROMPT="0", COREPACK_ENABLE_STRICT="0", CI="1",
               npm_config_engine_strict="false", NODE_OPTIONS="")
    meta = {"etiqueta": a.etiqueta, "carpeta": str(base), "fs": fs_info(base), "so": platform.platform(),
            "cpus": os.cpu_count(), "git": sh(["git", "--version"]), "node": sh(["node", "--version"]),
            "rg": sh(["rg", "--version"]).splitlines()[0], "fecha": time.strftime("%Y-%m-%d %H:%M:%S")}
    print(json.dumps(meta, ensure_ascii=False), flush=True)
    salida = Path(__file__).with_name(f"resultados2-{a.etiqueta}{a.sufijo}.json")
    res = {"meta": meta, "proyectos": {}}
    for p in [x for x in PROYECTOS if not a.solo or x in a.solo.split(",")]:
        espejo = espejos / f"{p}.git"
        rondas = []
        reps = a.reps_t3code if (p == "t3code" and a.reps_t3code) else a.reps
        for i in range(reps):
            try:
                r = ronda(espejo, base, env)
            except Exception as e:  # noqa: BLE001
                print(f"{p} ronda {i + 1}: ERROR {str(e)[-600:]}", flush=True)
                rmtree(base / "repo")
                for k in range(5):
                    rmtree(base / f"wt{k}")
                break
            rondas.append(r)
            print(f"{p} ronda {i + 1}: " + ", ".join(f"{k}={v:.2f}" for k, v in r.items() if isinstance(v, float))
                  + f", archivos={r['archivos_repo_mas_deps']}", flush=True)
        if rondas:
            claves = [k for k, v in rondas[0].items() if isinstance(v, float)]
            res["proyectos"][p] = {"gestor": rondas[0]["gestor"], "rondas": rondas,
                                   "mediana": {k: statistics.median(r[k] for r in rondas) for k in claves}}
        salida.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    rmtree(base)
    print("FIN", a.etiqueta, flush=True)


if __name__ == "__main__":
    main()
