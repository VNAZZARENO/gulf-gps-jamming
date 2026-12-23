"""Assemble visualization/index.html : données, polices et code en ligne. Tous les chiffres du texte viennent de output/results.json."""
import base64
import json
import re

import config as C
from visualization import export
from visualization.words import words

SRC = C.VIZ / "src"
NAMES = dict(gulf="Gulf", hormuz="Strait of Hormuz", redsea="Red Sea", eastmed="eastern Mediterranean", baltic="Baltic", blacksea="Black Sea", texas="Texas")
PLACES = dict(
    gulf=[["Kuwait", 29.55, 47.3, "right"], ["Doha", 25.0, 51.35, "right"], ["Dubai", 24.85, 55.35, "left"], ["Bandar Abbas", 27.55, 56.3, "center"], ["Strait of Hormuz", 26.35, 57.0, "left"], ["Riyadh", 24.75, 46.75, "left"]],
    hormuz=[["Dubai", 25.1, 55.2, "right"], ["Bandar Abbas", 27.35, 56.3, "center"], ["Fujairah", 25.13, 56.5, "left"]],
    redsea=[["Suez", 30.0, 32.6, "left"], ["Jeddah", 21.5, 39.4, "left"], ["Port Sudan", 19.6, 37.0, "right"], ["Bab el-Mandeb", 12.6, 43.5, "left"]],
    eastmed=[["Cyprus", 35.0, 33.2, "center"], ["Beirut", 33.9, 35.7, "left"], ["Tel Aviv", 32.1, 34.95, "left"], ["Cairo", 30.05, 31.2, "center"]],
    baltic=[["Stockholm", 59.3, 17.8, "right"], ["Kaliningrad", 54.6, 20.5, "center"], ["Tallinn", 59.3, 24.8, "center"], ["Gdansk", 54.2, 18.6, "center"]],
    blacksea=[["Crimea", 45.3, 34.2, "center"], ["Istanbul", 41.0, 28.6, "center"], ["Novorossiysk", 44.7, 38.0, "left"]],
    texas=[["Dallas", 32.8, -96.7, "center"], ["Houston", 29.7, -95.4, "center"], ["El Paso", 31.8, -106.2, "left"]])


def fonts():
    b = lambda n: base64.b64encode((SRC / "fonts" / f"inter-{n}.woff2").read_bytes()).decode()
    return "".join(f"@font-face{{font-family:Inter;font-weight:{w};font-display:block;src:url(data:font/woff2;base64,{b(n)}) format('woff2')}}"
                   for n, w in (("Regular", 400), ("Medium", 500), ("SemiBold", 600)))


def clean(x):
    """JSON strict : les valeurs non finies deviennent null."""
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    return None if isinstance(x, float) and x != x else x


def build(R=None, out=None):
    R = R or json.loads((C.OUT / "results.json").read_text())
    days, z, M, P, _ = export.hexes()
    t, opts = words(R)
    data = dict(start=C.START, ndays=len(days), M=export.pack(M.tobytes()), P=export.pack(P.tobytes()), geo=export.coast(), names=NAMES, places=PLACES,
                R=dict(leadlag=R["leadlag"], onsets=R["onsets"]), **opts, **export.series(days))
    body = (SRC / "body.html").read_text()
    for k, v in t.items():
        body = body.replace("{{" + k + "}}", str(v))
    assert "{{" not in body, re.findall(r"{{.*?}}", body)
    page = (SRC / "template.html").read_text().replace("<!--BODY-->", body).replace("/*FONTS*/", fonts())
    page = page.replace("/*DATA*/null", json.dumps(clean(data), separators=(",", ":"), allow_nan=False).replace("</", "<\\/")).replace("/*APP*/", (SRC / "app.js").read_text())
    out = out or C.VIZ / "index.html"
    out.write_text(page)
    print(out, round(out.stat().st_size / 1e6, 2), "Mo ;", len(z), "hexagones")


if __name__ == "__main__":
    build()
