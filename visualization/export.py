"""Prépare les données de la page : hexagones et leurs jours, côtes, séries, résultats."""
import base64
import gzip
import json

import h3
import numpy as np
import pandas as pd
from shapely.geometry import box, shape
from shapely.ops import unary_union

import config as C
from analysis import vol
from analysis.index import zones_table
from analysis.run import frame

# cadre de chaque carte : sud, ouest, nord, est
VIEWS = {"gulf": (22.2, 45.6, 31.4, 60.8), "hormuz": (23.9, 53.4, 28.2, 58.6), "redsea": (11.0, 30.0, 29.5, 46.0), "eastmed": (30.0, 26.5, 38.0, 38.5),
         "baltic": (52.6, 15.0, 61.4, 31.0), "blacksea": (40.0, 26.0, 48.0, 43.0), "texas": (27.0, -105.5, 35.0, -94.5)}
EMPTY, THIN = 255, 254
ASPECT = 1.5


def widen(v):
    """Étend le cadre pour que toutes les cartes aient le même rapport largeur sur hauteur."""
    s, w, n, e = v
    k = np.cos(np.radians((s + n) / 2))
    W, H = (e - w) * k, n - s
    if W < ASPECT * H:
        d = (ASPECT * H - W) / k / 2
        w, e = w - d, e + d
    else:
        d = (W / ASPECT - H) / 2
        s, n = s - d, n + d
    return tuple(round(float(x), 3) for x in (s, w, n, e))


VIEWS = {k: widen(v) for k, v in VIEWS.items()}


def code(share):
    """0 à 200 : part de position dégradée, échelle racine pour garder la précision en bas."""
    return np.round(200 * np.sqrt(np.clip(share, 0, 1))).astype(np.uint8)


def hexes():
    z = zones_table()
    s, w, n, e = VIEWS["gulf"]
    z["show"] = z[list(C.ZONES)].any(axis=1) | (z.lat.between(s - .3, n + .3) & z.lon.between(w - .3, e + .3))
    z = z[z.show]
    a = pd.read_parquet(C.DB / "hex.parquet")
    a["hex"] = a.hex.astype(str)
    a = a[a.hex.isin(z.index)]
    cnt = a.groupby("hex").size()
    z = z[z.index.isin(cnt.index[cnt >= 20])]                      # hexagones presque jamais survolés : hors carte
    a = a[a.hex.isin(z.index)]
    days = pd.date_range(C.START, C.END)
    col, row = pd.Series(range(len(z)), z.index), pd.Series(range(len(days)), days)
    M = np.full((len(days), len(z)), EMPTY, np.uint8)
    nn = (a.good + a.bad).to_numpy()
    sh = (a.bad - 1).clip(lower=0).to_numpy() / nn
    M[row[a.date].to_numpy(), col[a.hex].to_numpy()] = np.where(nn < C.MIN_AC, THIN, code(sh))
    poly = np.zeros((len(z), 6, 2))
    for i, h in enumerate(z.index):
        b = list(h3.cell_to_boundary(h))
        poly[i] = [b[k * len(b) // 6] for k in range(6)]
    P = np.round(poly * 100).astype("<i2")                         # centième de degré
    mask = np.zeros(len(z), np.uint8)
    for k, name in enumerate(C.ZONES):
        mask |= (z[name].to_numpy().astype(np.uint8) << k)
    return days, z, M, P, mask


def pack(b):
    return base64.b64encode(gzip.compress(bytes(b), 9)).decode()


def coast():
    g = [shape(f["geometry"]) for f in json.loads((C.RAW / "ne_10m_land.geojson").read_text())["features"]]
    b = [shape(f["geometry"]) for f in json.loads((C.RAW / "ne_10m_admin_0_boundary_lines_land.geojson").read_text())["features"] if f["geometry"]]
    out = {}
    for k, (s, w, n, e) in VIEWS.items():
        bx = box(w - 1, s - 1, e + 1, n + 1)
        tol = (n - s) / 1400
        land = unary_union([q.intersection(bx) for q in g if q.intersects(bx)]).simplify(tol)
        rings = [r for q in getattr(land, "geoms", [land]) for r in [q.exterior, *q.interiors] if len(r.coords) > 3]
        lines = []
        for q in b:
            if q.intersects(bx):
                i = q.intersection(bx).simplify(tol)
                lines += [m for m in getattr(i, "geoms", [i]) if m.geom_type == "LineString"]
        enc = lambda L: [[round(v, 3) for p in r.coords for v in p[:2]] for r in L]
        out[k] = dict(view=[s, w, n, e], land=enc(rings), border=enc(lines))
    return out


def num(x, k=4):
    return [None if not np.isfinite(v) else round(float(v), k) for v in x]


def series(days):
    ix = pd.read_parquet(C.DB / "index.parquet")
    J = ix.pivot(index="date", columns="zone", values="J").reindex(days)
    raw = ix.pivot(index="date", columns="zone", values="J_raw").reindex(days)
    d = frame()
    ann = np.sqrt(d.v.rolling(5, min_periods=4).mean() * 252)
    ovx = vol.last("^OVX")
    pw = pd.read_parquet(C.DB / "portwatch.parquet").set_index("date").n_total.sort_index()
    tl = pd.read_csv(C.ROOT / "data" / "timeline.csv")
    return dict(J={z: num(J[z]) for z in C.ZONES}, raw={z: num(raw[z].where(J[z].isna())) for z in ("gulf", "hormuz")}, events=tl[["date", "label"]].values.tolist(), sess=[str(t.date()) for t in d.index[d.index >= C.START]],
                vol=num(ann[ann.index >= C.START]), ovx=num(ovx.reindex(d.index)[d.index >= C.START] / 100), brent=num(d.close[d.index >= C.START], 2),
                transit=num(pw.reindex(days), 0))
