"""Télécharge gpsjam jour par jour, garde les hexagones des zones et de la carte, écrit db/hex.parquet et db/world.parquet."""
import csv
import io
import time

import h3
import pandas as pd
import requests
from shapely.geometry import Point, Polygon

import config as C

DAYS = C.RAW / "gpsjam"


def zone_of(lat, lon, polys={k: Polygon([(b, a) for a, b in v]) for k, v in C.ZONES.items()}):
    return [k for k, p in polys.items() if p.covers(Point(lon, lat))]


class Keep:
    """Un hexagone est gardé s'il est dans une zone ou dans le cadre de la carte."""
    def __init__(self):
        self.m = {}

    def __call__(self, h):
        if h not in self.m:
            la, lo = h3.cell_to_latlng(h)
            s, w, n, e = C.MAPBOX
            self.m[h] = bool(zone_of(la, lo)) or (s <= la <= n and w <= lo <= e)
        return self.m[h]


def run():
    DAYS.mkdir(exist_ok=True)
    s = requests.Session()
    s.headers.update(C.UA)
    man = s.get(C.GPSJAM + "manifest.csv", timeout=60)
    man.raise_for_status()
    (C.RAW / "manifest.csv").write_text(man.text)
    keep, bad = Keep(), 0
    for r in csv.DictReader(io.StringIO(man.text)):
        d = r["date"]
        f = DAYS / f"{d}.parquet"
        if f.exists() or not C.START <= d <= C.END:
            continue
        time.sleep(C.PAUSE)
        try:
            q = s.get(f"{C.GPSJAM}{d}-h3_4.csv", timeout=90)
        except requests.RequestException as e:
            q = None
            print(d, "réseau", type(e).__name__, flush=True)
        if q is None or q.status_code != 200 or not q.text.startswith("hex,"):
            print(d, "refus" if q is None else q.status_code, flush=True)
            bad += 1
            if q is not None and q.status_code in (401, 403, 429):
                raise SystemExit("Le site refuse : arrêt.")
            if bad > 15:
                raise SystemExit("Trop d'échecs : arrêt.")
            time.sleep(20)
            continue
        x = pd.read_csv(io.StringIO(q.text)).rename(columns={"count_good_aircraft": "good", "count_bad_aircraft": "bad"})
        w = dict(date=d, w_good=int(x.good.sum()), w_bad=int(x.bad.sum()), w_hex=len(x))
        x = x[[keep(h) for h in x.hex]].copy()
        x["date"] = d
        x.attrs["world"] = w
        x.to_parquet(f)
    merge()


def merge():
    fs = sorted(DAYS.glob("*.parquet"))
    L = [pd.read_parquet(f) for f in fs]
    pd.DataFrame([x.attrs["world"] for x in L]).to_parquet(C.DB / "world.parquet")
    a = pd.concat(L, ignore_index=True)
    a["date"] = pd.to_datetime(a.date)
    a["hex"] = a.hex.astype("category")
    a[["good", "bad"]] = a[["good", "bad"]].astype("int32")
    a.to_parquet(C.DB / "hex.parquet")
    print("jours", len(fs), "lignes", len(a), "hexagones", a.hex.nunique())


if __name__ == "__main__":
    run()
