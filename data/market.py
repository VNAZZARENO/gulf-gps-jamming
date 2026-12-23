"""Prix yfinance, passages PortWatch, fond Natural Earth. Écrit dans db/."""
import json

import pandas as pd
import requests
import yfinance as yf

import config as C

TICKERS = ["BZ=F", "CL=F", "^OVX", "^VIX", "FRO", "DHT", "INSW", "TNK", "XLE", "KSA", "QAT", "UAE"]


def prices():
    d = yf.download(TICKERS, start="2020-06-01", end="2026-12-23", auto_adjust=False, progress=False, threads=False)
    d = d.stack(level=1, future_stack=True).rename_axis(["date", "ticker"]).reset_index()
    d.columns = [str(c).lower().replace(" ", "_") for c in d.columns]
    d = d.dropna(subset=["close"])
    d.to_parquet(C.DB / "prices.parquet")
    h = {}
    for t in ("BZ=F", "CL=F"):
        x = yf.download(t, period="730d", interval="1h", auto_adjust=False, progress=False)
        x.columns = [c[0].lower().replace(" ", "_") for c in x.columns]
        h[t] = x
    pd.concat(h, names=["ticker", "ts"]).reset_index().to_parquet(C.DB / "hourly.parquet")
    print(d.groupby("ticker").date.agg(["min", "max", "count"]))
    print({k: (v.index.min(), v.index.max(), len(v)) for k, v in h.items()})


def portwatch():
    rows, off = [], 0
    while True:
        r = requests.get(C.PORTWATCH, params=dict(where="portname='Strait of Hormuz'", outFields="*", orderByFields="date",
                                                  resultOffset=off, resultRecordCount=1000, f="json"), headers=C.UA, timeout=60)
        r.raise_for_status()
        f = r.json().get("features", [])
        rows += [x["attributes"] for x in f]
        if len(f) < 1000:
            break
        off += 1000
    d = pd.DataFrame(rows)
    d["date"] = pd.to_datetime(d["date"], unit="ms") if pd.api.types.is_numeric_dtype(d["date"]) else pd.to_datetime(d["date"])
    d.to_parquet(C.DB / "portwatch.parquet")
    print(d[["date", "n_total", "n_tanker"]].agg(["min", "max"]), len(d))


def coast():
    for n in ("ne_10m_land", "ne_10m_admin_0_boundary_lines_land"):
        r = requests.get(f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/{n}.geojson", headers=C.UA, timeout=120)
        r.raise_for_status()
        (C.RAW / f"{n}.geojson").write_text(json.dumps(r.json()))


def run():
    prices()
    portwatch()
    coast()


if __name__ == "__main__":
    run()
