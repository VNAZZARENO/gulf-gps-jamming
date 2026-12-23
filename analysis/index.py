"""Indice quotidien de brouillage par zone, avec le ciel vide traité comme une donnée manquante."""
import numpy as np
import pandas as pd

import config as C
from data.gpsjam import zone_of


def zones_table():
    """Une ligne par hexagone : latitude, longitude et appartenance aux zones."""
    import h3
    f = C.DB / "hexzones.parquet"
    hx = pd.read_parquet(C.DB / "hex.parquet", columns=["hex"]).hex.astype(str).unique()
    if f.exists():
        t = pd.read_parquet(f)
        if len(t) == len(hx) and t.index.isin(hx).all():
            return t
    R = []
    for h in hx:
        la, lo = h3.cell_to_latlng(h)
        z = zone_of(la, lo)
        R.append(dict(hex=h, lat=la, lon=lo, **{k: k in z for k in C.ZONES}))
    t = pd.DataFrame(R).set_index("hex")
    t.to_parquet(f)
    return t


def zone_daily(n, b, med_win=C.MED_WIN, min_ac=C.MIN_AC, min_cover=C.MIN_COVER, min_traffic=C.MIN_TRAFFIC, long_win=C.LONG_WIN):
    """n, b : jours x hexagones (avions, avions dégradés ; NaN si le jour entier manque, 0 si personne n'a survolé).
    Trafic habituel = la plus haute des médianes passées à 60 et à 365 jours : après un mois de ciel vide, la médiane courte seule
    prendrait le ciel vide pour la norme. Rend J (part dégradée), J à poids fixes, couverture, trafic relatif et validité."""
    j = (b - 1).clip(lower=0)
    N = n.sum(axis=1, min_count=1)
    def usual(x):
        m = x.rolling(med_win, min_periods=20).median().shift(1)
        return m if not long_win else np.maximum(m, x.rolling(long_win, min_periods=20).median().shift(1))
    ref = usual(n)
    seen = n >= min_ac
    cover = (ref * seen).sum(axis=1) / ref.sum(axis=1).where(lambda x: x > 0)
    traffic = N / usual(N)
    share = (j / n).where(seen)
    w = ref.where(seen)
    fixed = (share * w).sum(axis=1) / w.sum(axis=1).where(lambda x: x > 0)
    J = j.sum(axis=1, min_count=1) / N.where(N > 0)
    ok = (cover >= min_cover) & (traffic >= min_traffic) & J.notna()
    return pd.DataFrame(dict(aircraft=N, hexes=(n > 0).sum(axis=1), J_raw=J, J_fixed=fixed, cover=cover, traffic=traffic, ok=ok))


def shock(logJ, win=C.MED_WIN, smooth=C.SMOOTH):
    """Moyenne sur `smooth` jours moins médiane des `win` jours précédents."""
    return logJ.rolling(smooth, min_periods=1).mean() - logJ.shift(1).rolling(win, min_periods=20).median()


def bad_days():
    """Jours suspects dont le trafic mondial chute de plus de 40 % contre la médiane des 28 jours précédents."""
    w = pd.read_parquet(C.DB / "world.parquet")
    w.index = pd.to_datetime(w.date)
    tot = (w.w_good + w.w_bad).asfreq("D")
    rel = tot / tot.rolling(28, min_periods=7).median().shift(1)
    m = pd.read_csv(C.RAW / "manifest.csv", parse_dates=["date"]).set_index("date")
    sus = m.index[m.suspect.astype(str).str.lower() == "true"]
    return rel, sus, [d for d in sus if not (rel.get(d, np.nan) >= 0.6)]


def build(long_win=C.LONG_WIN, name="index"):
    z = zones_table()
    a = pd.read_parquet(C.DB / "hex.parquet")
    a["hex"] = a.hex.astype(str)
    a["n"] = a.good + a.bad
    days = pd.date_range(a.date.min(), a.date.max())
    present = pd.Index(a.date.unique())
    rel, sus, drop = bad_days()
    out = []
    for k in C.ZONES:
        q = a[a.hex.isin(z.index[z[k]])]
        n = q.pivot(index="date", columns="hex", values="n").reindex(days).astype(float)
        b = q.pivot(index="date", columns="hex", values="bad").reindex(days).astype(float)
        gone = ~days.isin(present) | days.isin(drop)
        n, b = n.fillna(0), b.fillna(0)
        n[gone] = np.nan
        b[gone] = np.nan
        d = zone_daily(n, b, long_win=long_win)
        for suf, col in (("", "J_raw"), ("_fixed", "J_fixed")):
            L = np.log(d[col].where(d.ok) + C.EPS)
            d["level" + suf] = L.rolling(C.SMOOTH, min_periods=1).mean()
            d["shock" + suf] = shock(L).where(L.rolling(C.SMOOTH, min_periods=1).count() > 0)
        d["J"] = d.J_raw.where(d.ok)
        d["logJ"] = np.log(d.J + C.EPS)
        d["thin"] = np.log(d.traffic.clip(lower=0.01)).where(d.traffic.notna())
        d["zone"] = k
        out.append(d.rename_axis("date").reset_index())
    o = pd.concat(out, ignore_index=True)
    o.to_parquet(C.DB / f"{name}.parquet")
    return o


if __name__ == "__main__":
    o = build()
    rel, sus, drop = bad_days()
    print("suspects", [(str(d.date()), round(float(rel.get(d, np.nan)), 2)) for d in sus])
    print("retirés", [str(d.date()) for d in drop])
    o["y"] = o.date.dt.year
    print(o.groupby(["zone", "y"]).agg(J=("J", "mean"), ac=("aircraft", "median"), hexes=("hexes", "median"), ok=("ok", "mean"), cover=("cover", "median")).round(3).to_string())
