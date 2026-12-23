"""Gulf GPS Jamming. Usage : python3 main.py {init|fetch|analyze|viz|clip|report}"""
import argparse
import json
import subprocess
import sys

import config as C


def init():
    print("Dossiers prêts :", ", ".join(str(p.relative_to(C.ROOT)) for p in (C.RAW, C.DB, C.OUT, C.VIZ)))


def fetch():
    """Reprend là où le téléchargement s'est arrêté ; environ 45 minutes la première fois (une requête à la fois)."""
    from data import gpsjam, market
    gpsjam.run()
    market.run()


def analyze():
    from analysis import index, run
    index.build()
    index.build(None, "index_60")
    run.run()
    report()


def report():
    R = json.loads((C.OUT / "results.json").read_text())
    k = R["k2"]["5"]
    e = R["events"]["ab5"]
    print(f"K1 mesure      : {R['k1']['share']:.0%} des {R['k1']['n']} incidents, base {R['k1']['base_rate']:.0%}, p = {R['k1']['p']:.3f}")
    print(f"K2 prévision   : gain QLIKE {k['gain']:+.2%}, Clark-West p = {k['cw_p']:.3f}, Holm {k['holm']:.3f}, n = {k['n']:.0f}")
    print(f"K3 hors crise  : gain {R['k3']['5']['gain']:+.2%}, p = {R['k3']['5']['cw_p']:.3f}")
    print(f"K4 spécificité : 95e centile des décalages {R['placebo']['q95']:+.2%} ; témoins " + ", ".join(f"{z} {v['5']['gain']:+.2%}" for z, v in R["zones"].items()))
    print(f"K5 événements  : {e['mean']:+.3f} log variance, IC [{e['ci'][0]:+.3f} ; {e['ci'][1]:+.3f}], n = {e['n']}")
    print("Critères :", R["score"])


def viz():
    from visualization.build import build
    build()


def clip():
    subprocess.run([sys.executable, str(C.VIZ / "render_clip.py")], check=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("cmd", choices=["init", "fetch", "analyze", "viz", "clip", "report"])
    globals()[a.parse_args().cmd]()
