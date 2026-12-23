"""Volatilité quotidienne tirée des prix, et validation contre la variance réalisée horaire."""
import numpy as np
import pandas as pd

import config as C


def gk(o, h, l, c):
    """Variance de Garman-Klass, dans la séance."""
    return 0.5 * np.log(h / l) ** 2 - (2 * np.log(2) - 1) * np.log(c / o) ** 2


def daily(t="BZ=F"):
    p = pd.read_parquet(C.DB / "prices.parquet").query("ticker == @t").set_index("date").sort_index()
    v = gk(p.open, p.high, p.low, p.close).where(p.high > p.low)      # un volume nul signale un champ absent, l'amplitude est bonne
    return pd.DataFrame(dict(v=v.where(v > 1e-7), close=p.close, ret=np.log(p.close).diff()))


def hourly_rv(t="BZ=F"):
    h = pd.read_parquet(C.DB / "hourly.parquet").query("ticker == @t").copy()
    ts = pd.to_datetime(h.ts, utc=True).dt.tz_convert("America/New_York")
    h["day"] = (ts + pd.Timedelta(hours=6)).dt.normalize().dt.tz_localize(None)     # la séance ouvre à 18 h la veille
    h["r"] = np.log(h.close / h.open)
    g = h.groupby("day").r.agg([lambda x: (x ** 2).sum(), "count"])
    g.columns = ["rv", "n"]
    return g.rv[g.n >= 15]


def last(t):
    return pd.read_parquet(C.DB / "prices.parquet").query("ticker == @t").set_index("date").close.sort_index()
