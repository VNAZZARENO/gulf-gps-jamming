"""Tests du plan : mesure (K1), prévision (K2), hors crise (K3), spécificité (K4), événements (K5), sens inverse, puissance."""
import json

import numpy as np
import pandas as pd

import config as C
from analysis import forecast as F
from analysis import vol

RNG = np.random.default_rng(C.SEED)
VARS = ("shock", "level", "thin", "shock_fixed")


def index_wide(col, name="index"):
    return pd.read_parquet(C.DB / f"{name}.parquet").pivot(index="date", columns="zone", values=col)


def align(s, sessions, lag=1):
    """Fichier du jour T - lag, reporté CARRY jours au plus. lag = 1 : dernier fichier public à la clôture.
    lag = "open" : dernier fichier public à l'ouverture de la séance suivante (deux jours civils avant sa date)."""
    if lag == "open":
        nxt = sessions[1:].append(pd.DatetimeIndex([sessions[-1] + pd.offsets.BDay(1)]))
        when = nxt - pd.Timedelta(days=2)
    else:
        when = sessions - pd.Timedelta(days=lag)
    x = s.ffill(limit=C.CARRY).reindex(when)
    x.index = sessions
    return x


def frame(ticker="BZ=F", lag=1, name="index"):
    d = vol.daily(ticker)
    d = d[d.index <= C.END].copy()
    d["lv"] = np.log(d.v.rolling(1).mean())
    H = np.log(F.har(d.v))
    d[["h1", "h5", "h22"]] = H
    ovx = np.log(vol.last("^OVX")).reindex(d.index).ffill(limit=3)
    d["ovx"] = ovx
    for h in C.HORIZONS:
        d[f"rv{h}"] = F.ahead(d.v, h)
    for c in VARS:
        w = index_wide(c, name)
        for z in w:
            d[f"{c}:{z}"] = align(w[z], d.index, lag)
    return d


def episode():
    """Épisode dominant de 2026 selon la règle du plan."""
    p = pd.read_parquet(C.DB / "portwatch.parquet").set_index("date").n_total.sort_index()
    med = p["2025"].median()
    m = p.rolling(7).mean()
    low = m < 0.5 * med
    start = low["2026":].idxmax()
    up = (~low)[start:]
    ten = up.astype(int)[::-1].rolling(10).sum()[::-1]                # jours consécutifs au-dessus, du jour courant à J+9
    end = ten.index[ten == 10][0] if (ten == 10).any() else None
    return dict(median2025=float(med), start=start, end=end, last=p.index[-1], min=int(p[start:].min()))


def test(d, h, extra, base=("h1", "h5", "h22", "ovx"), use=None):
    """Référence et modèle augmenté sur les mêmes lignes."""
    B = np.column_stack([np.ones(len(d))] + [d[c] for c in base])
    E = np.column_stack([B] + [np.asarray(e, float) for e in extra])
    ok = np.isfinite(E).all(1)
    if use is not None:
        ok &= use
    v = d[f"rv{h}"].to_numpy()
    y = np.log(v)
    f0, s0 = F.expanding_ols(np.where(ok[:, None], B, np.nan), y, h, C.MIN_TRAIN, ok)
    f1, s1 = F.expanding_ols(np.where(ok[:, None], E, np.nan), y, h, C.MIN_TRAIN, ok)
    return F.compare(v, y, f0, s0, f1, s1, h)


def slim(r):
    return {k: float(v) for k, v in r.items() if np.isscalar(v)}


def full_sample(d, h, col, base=("h1", "h5", "h22", "ovx")):
    """Coefficient en échantillon, erreur type Newey-West."""
    import statsmodels.api as sm
    X = d[list(base) + [col]]
    y = np.log(d[f"rv{h}"])
    ok = X.notna().all(axis=1) & y.notna()
    m = sm.OLS(y[ok], sm.add_constant(X[ok])).fit(cov_type="HAC", cov_kwds=dict(maxlags=max(2 * h, 8)))
    return dict(beta=float(m.params[col]), se=float(m.bse[col]), t=float(m.tvalues[col]), n=int(ok.sum()))


# ---------------------------------------------------------------- K1
def k1():
    ix = pd.read_parquet(C.DB / "index.parquet").query("zone == 'gulf'").set_index("date").sort_index()
    J = ix.J
    q90 = J.shift(1).rolling(60, min_periods=20).quantile(0.9)
    hit = (J > q90).astype(float).where(J.notna() & q90.notna())
    win = pd.concat([hit.shift(-k) for k in range(4)], axis=1).max(axis=1)      # au moins un dépassement de J à J+3
    inc = pd.read_csv(C.ROOT / "data" / "incidents.csv", parse_dates=["start"])
    rows = []
    for _, r in inc.iterrows():
        s = J[r.start:r.start + pd.Timedelta(days=3)]
        rows.append(dict(start=str(r.start.date()), label=r.label, hit=float(win.get(r.start, np.nan)), J_max=float(s.max()),
                         q90=float(q90.get(r.start, np.nan)), cover_min=float(ix.cover[r.start:r.start + pd.Timedelta(days=3)].min())))
    t = pd.DataFrame(rows)
    share = t.hit.mean()
    lo, hi = pd.Timestamp("2025-01-01"), pd.Timestamp("2026-12-19")            # même période que les incidents
    pool = win[lo:hi].dropna()
    sims = np.array([RNG.choice(pool.to_numpy(), t.hit.notna().sum(), replace=False).mean() for _ in range(20000)])
    sens = {}                                                                   # le plan ne fixe pas le nombre minimal de jours lisibles
    for m in (10, 15, 20, 30, 40):
        q = J.shift(1).rolling(60, min_periods=m).quantile(0.9)
        w = pd.concat([(J > q).astype(float).where(J.notna() & q.notna()).shift(-k) for k in range(4)], axis=1).max(axis=1)
        v, po, g = w.reindex(inc.start), w[lo:hi].dropna().to_numpy(), np.random.default_rng(1)
        k = int(v.notna().sum())
        sens[str(m)] = dict(hits=int(v.sum()), n=k, p=float(np.mean([g.choice(po, k, replace=False).mean() >= v.mean() - 1e-12 for _ in range(20000)])))
    return dict(sens=sens, share=float(share), n=int(t.hit.notna().sum()), base_rate=float(pool.mean()), base_rate_all=float(win.dropna().mean()),
                p=float((sims >= share).mean()), rows=rows,
                low_week=float(J["2025-12-04":"2025-12-11"].mean()), subst_week=float(J["2025-12-31":"2026-01-07"].mean()))


# ---------------------------------------------------------------- événements
def events(ix, sessions, zone="gulf", jmin=0.02, q=0.95):
    s = ix.query("zone == @zone").set_index("date").sort_index()
    thr = s.shock.shift(1).rolling(250, min_periods=120).quantile(q)
    c = s.index[(s.shock > thr) & (s.J.rolling(3, min_periods=1).mean() > jmin)]
    pos = lambda t: sessions.searchsorted(t + pd.Timedelta(days=1))              # première séance où le fichier est public
    out, last = [], -10 ** 6
    for t in c:
        i = pos(t)
        if i >= len(sessions):
            break
        if i - last > 20:
            out.append(dict(date=t, i=i, shock=float(s.shock[t]), J=float(s.J.rolling(3, min_periods=1).mean()[t])))
        last = i                                                                  # un franchissement prolonge l'épisode
    return out


def abnormal(d, h=5):
    """log variance réalisée sur h séances moins prévision HAR + OVX réelle, apprise depuis 2020."""
    B = np.column_stack([np.ones(len(d))] + [d[c] for c in ("h1", "h5", "h22", "ovx")])
    y = np.log(d[f"rv{h}"].to_numpy())
    f, s = F.expanding_ols(B, y, h, C.MIN_TRAIN)
    return pd.Series(y - f, d.index)


def event_study(d, ix, zone="gulf"):
    ev = events(ix, d.index, zone)
    ab = {h: abnormal(d, h) for h in C.HORIZONS}
    ovx, eq = d.ovx, {}
    for name, L in (("tankers", ["FRO", "DHT", "INSW", "TNK"]), ("gulf_etf", ["KSA", "QAT", "UAE"])):
        eq[name] = pd.concat([np.log(vol.last(t)).reindex(d.index).ffill(limit=3) for t in L], axis=1).mean(axis=1)
    lv, P = d.lv.to_numpy(), []
    px = np.log(d.close).to_numpy()
    prem = np.log(d.rv22 * 252) - 2 * np.log(vol.last("^OVX").reindex(d.index).ffill(limit=3) / 100)
    for e in ev:
        i = e["i"]
        k = np.arange(i - 10, i + 21)
        g = lambda a: [float(a[j]) if 0 <= j < len(a) else np.nan for j in k]
        base = np.nanmean(lv[max(0, i - 30):i - 10])
        P.append(dict(vol=np.array(g(lv)) - base, ovx=np.array(g(ovx.to_numpy())) - np.nanmean(ovx.to_numpy()[max(0, i - 30):i - 10]),
                      brent=np.array(g(px)) - px[i - 11]))
        e.update(session=str(d.index[i].date()), **{f"ab{h}": float(ab[h].iloc[i]) for h in ab}, prem=float(prem.iloc[i]), abopen=float(ab[5].iloc[i - 1]),
                 pre5=float(np.nanmean(lv[i - 4:i + 1]) - base), date=str(e["date"].date()),
                 brent5=float(px[min(i + 5, len(px) - 1)] - px[i]), **{k2: float(s2.iloc[min(i + 5, len(s2) - 1)] - s2.iloc[i]) for k2, s2 in eq.items()})
    R = dict(n=len(ev), events=ev)
    for h in (*C.HORIZONS, "open"):
        a = np.array([e[f"ab{h}"] for e in ev])
        a = a[np.isfinite(a)]
        bs = np.array([RNG.choice(a, len(a)).mean() for _ in range(20000)]) if len(a) else np.array([np.nan])
        loo = [np.delete(a, i).mean() for i in range(len(a))] if len(a) > 1 else [np.nan]
        R[f"ab{h}"] = dict(n=len(a), mean=float(a.mean()) if len(a) else np.nan, ci=[float(q) for q in np.nanpercentile(bs, [2.5, 97.5])],
                           loo=[float(min(loo)), float(max(loo))], share_pos=float((a > 0).mean()) if len(a) else np.nan,
                           mde=float(2.49 * a.std(ddof=1) / np.sqrt(len(a))) if len(a) > 1 else np.nan)
    pr = prem.copy()
    mask = np.ones(len(pr), bool)
    for e in ev:
        mask[max(0, e["i"] - 22):e["i"] + 23] = False
    oth = pr[mask & (pr.index >= pd.Timestamp("2022-06-01"))].dropna()
    x = np.array([e["prem"] for e in ev])
    x = x[np.isfinite(x)]
    bs = [RNG.choice(x, len(x)).mean() for _ in range(20000)] if len(x) else [np.nan]
    R["premium"] = dict(after=float(x.mean()) if len(x) else np.nan, other=float(oth.mean()), diff=float(x.mean() - oth.mean()) if len(x) else np.nan,
                        ci=[float(q - oth.mean()) for q in np.nanpercentile(bs, [2.5, 97.5])], n=len(x))
    for k2 in ("brent5", "tankers", "gulf_etf"):
        a = np.array([e[k2] for e in ev])
        bs = [RNG.choice(a, len(a)).mean() for _ in range(20000)] if len(a) else [np.nan]
        R[k2] = dict(mean=float(a.mean()) if len(a) else np.nan, ci=[float(q) for q in np.percentile(bs, [2.5, 97.5])])
    if P:
        R["profile"] = {k2: [None if not np.isfinite(q) else float(q) for q in np.nanmean([p[k2] for p in P], 0)] for k2 in P[0]}
        R["paths"] = {k2: [[None if not np.isfinite(q) else round(float(q), 4) for q in p[k2]] for p in P] for k2 in P[0]}
    return R


def event_count(ix, sessions, j, q):
    e = events(ix, sessions, "gulf", j, q)
    return dict(n=len(e), dates=[str(x["date"].date()) for x in e])


def shocks(d, ix, top=20, gap=5, nb=20000):
    """Exploratoire. Les plus gros chocs de volatilité du Brent : le brouillage du Golfe était-il anormal dans les trois jours d'avant, ou d'après ?
    Un choc = plus grand écart de log variance à la prévision HAR + OVX à une séance, chocs séparés de `gap` séances."""
    B = np.column_stack([np.ones(len(d))] + [d[c] for c in ("h1", "h5", "h22", "ovx")])
    f, _ = F.expanding_ols(B, np.log(d.rv1.to_numpy()), 1, C.MIN_TRAIN)
    e = pd.Series(d.lv.to_numpy() - np.r_[np.nan, f[:-1]], d.index)["2022-06-01":]
    s = ix.query("zone == 'gulf'").set_index("date").sort_index()
    hot = (s.J > s.J.shift(1).rolling(60, min_periods=20).quantile(.9)).astype(float).where(s.J.notna())
    hot2 = (s.J > .01).astype(float).where(s.J.notna())
    def around(h):
        return pd.concat([h.shift(k) for k in (1, 2, 3)], axis=1).max(axis=1), pd.concat([h.shift(-k) for k in (0, 1, 2)], axis=1).max(axis=1)
    pick = []
    for t in e.sort_values(ascending=False).index:
        if all(abs(e.index.get_loc(t) - e.index.get_loc(u)) > gap for u in pick):
            pick.append(t)
        if len(pick) == top:
            break
    out = dict(n=len(pick), dates=[dict(date=str(t.date()), surprise=float(e[t]), J_before=[None if not np.isfinite(v) else float(v) for v in s.J.reindex([t - pd.Timedelta(days=k) for k in (3, 2, 1)])],
                                        J_day=float(s.J.get(t, np.nan))) for t in sorted(pick)])
    for name, h in (("q90", hot), ("one_pct", hot2)):
        for side, w in zip(("before", "after"), around(h)):
            x, pool = w.reindex(pick).dropna(), w.reindex(e.index).dropna()
            sims = np.array([RNG.choice(pool.to_numpy(), len(x), replace=False).mean() for _ in range(nb)])
            out[f"{name}_{side}"] = dict(k=int(x.sum()), n=len(x), base=float(pool.mean()), p=float((sims >= x.mean()).mean()))
    return out


def onsets(d, ix, days=14):
    """Exploratoire. Les deux débuts de guerre et la rupture de la trêve, jour par jour. raw : part dégradée même quand trop peu d'avions restent."""
    s = ix.query("zone == 'gulf'").set_index("date").sort_index()
    out = []
    for t0, lab in (("2025-06-13", "Israel strikes Iran"), ("2026-02-28", "US and Israel strike Iran"), ("2026-07-08", "The truce collapses")):
        r = pd.date_range(pd.Timestamp(t0) - pd.Timedelta(days=days), pd.Timestamp(t0) + pd.Timedelta(days=days))
        num = lambda x: [None if not np.isfinite(v) else round(float(v), 5) for v in x]
        out.append(dict(t0=t0, label=lab, day=list(range(-days, days + 1)), J=num(s.J.reindex(r)), raw=num(s.J_raw.reindex(r)), traffic=num(s.traffic.reindex(r)),
                        vol=num(np.sqrt(d.v * 252).reindex(r)), close=num(d.close.reindex(r)), before=float(s.J[:t0].iloc[-8:-1].mean()), before_max=float(s.J[:t0].iloc[-8:-1].max())))
    return out


def switch_on(d, ix, hi=.05, lo=.025):
    """Exploratoire. Allumages : J au-dessus de `hi` alors que les trois jours d'avant (deux valides au moins) restaient sous `lo`. Et ensuite ?"""
    J = ix.query("zone == 'gulf'").set_index("date").sort_index().J
    prev, ok = J.shift(1).rolling(3, min_periods=2).max(), J > hi
    ab, out = abnormal(d, 5), []
    for t in J.index[ok & (prev < lo)]:
        i = d.index.searchsorted(t + pd.Timedelta(days=1))
        if i < len(d):
            out.append(dict(date=str(t.date()), J=float(J[t]), before=float(prev[t]), ab5=float(ab.iloc[i]), abopen=float(ab.iloc[i - 1])))
    return out


def reaction(d):
    """Ce que le Brent avait déjà fait avant que le fichier du premier jour de guerre ne soit public."""
    p = pd.read_parquet(C.DB / "prices.parquet").query("ticker == 'BZ=F'").set_index("date")
    a, b = p.loc["2025-06-12"], p.loc["2025-06-13"]
    c, e = p.loc["2026-02-27"], p.loc["2026-03-02"]
    return dict(june_close=float(a.close), june_high=float(b.high), june_high_pct=float(b.high / a.close - 1), june_close_pct=float(b.close / a.close - 1),
                feb_close=float(c.close), mar_open=float(e.open), mar_open_pct=float(e.open / c.close - 1))


def blind(ix):
    """Jours où le ciel du Golfe est trop vide pour lire l'indice."""
    s = ix.query("zone == 'gulf'").set_index("date").sort_index()["2022-03-07":]
    m = s.J.isna()
    g = (m != m.shift()).cumsum()
    runs = [(len(x), str(x.index[0].date()), str(x.index[-1].date())) for _, x in m[m].groupby(g[m])]
    k = max(runs)
    return dict(days=int(m.sum()), total=len(s), longest=k[0], start=k[1], end=k[2], traffic_min=float(s.traffic["2026-03"].min()), traffic_mean=float(s.traffic[k[1]:k[2]].mean()))


# ---------------------------------------------------------------- sens inverse et avance-retard
def reverse(d, use=None):
    """La volatilité et l'OVX prévoient-ils le brouillage ? Même HAR, cible = log J moyen des 5 jours de séance suivants."""
    lj = index_wide("logJ")["gulf"].ffill(limit=C.CARRY).reindex(d.index)         # même jour, à titre rétrospectif
    X = pd.DataFrame(F.har(lj), d.index, ["h1", "h5", "h22"])
    out = {}
    for h in C.HORIZONS:
        y = F.ahead(lj, h)
        E = X.assign(v5=d.h5, ovx=d.ovx)
        ok = (E.notna().all(axis=1)).to_numpy() & (np.ones(len(d), bool) if use is None else use)
        B0 = np.where(ok[:, None], np.column_stack([np.ones(len(d)), X]), np.nan)
        B1 = np.where(ok[:, None], np.column_stack([np.ones(len(d)), E]), np.nan)
        f0, s0 = F.expanding_ols(B0, y.to_numpy(), h, C.MIN_TRAIN, ok)
        f1, s1 = F.expanding_ols(B1, y.to_numpy(), h, C.MIN_TRAIN, ok)
        out[h] = slim(F.compare(np.exp(y.to_numpy()), y.to_numpy(), f0, s0, f1, s1, h))
    return out


def leadlag(d, sub=None, K=15, nb=2000):
    """Corrélation entre innovations : log J et log variance, chacune nettoyée de son propre HAR. k > 0 : le brouillage précède."""
    lj = index_wide("logJ")["gulf"].ffill(limit=C.CARRY).reindex(d.index)
    def innov(x, H):
        ok = np.isfinite(H).all(1) & np.isfinite(x)
        A = np.column_stack([np.ones(len(x)), H])
        c = np.linalg.lstsq(A[ok], x[ok], rcond=None)[0]
        return np.where(ok, x - np.where(np.isfinite(A), A, 0) @ c, np.nan)
    a = innov(lj.to_numpy(), pd.DataFrame(F.har(lj)).shift(1).to_numpy())
    b = innov(d.lv.to_numpy(), pd.DataFrame(d[["h1", "h5", "h22"]].to_numpy()).shift(1).to_numpy())
    if sub is not None:
        a, b = a[sub], b[sub]
    n = len(a)
    def cc(x, y):
        r = []
        for k in range(-K, K + 1):
            u, v = (x[:n - k], y[k:]) if k >= 0 else (x[-k:], y[:n + k])
            m = np.isfinite(u) & np.isfinite(v)
            r.append(np.corrcoef(u[m], v[m])[0, 1])
        return np.array(r)
    r = cc(a, b)
    S = np.array([cc(np.roll(a, int(s)), b) for s in RNG.integers(60, n - 60, nb)])
    return dict(k=list(range(-K, K + 1)), r=r.tolist(), lo=np.percentile(S, 2.5, 0).tolist(), hi=np.percentile(S, 97.5, 0).tolist(), joint95=float(np.percentile(np.abs(S).max(1), 95)), n=int(np.isfinite(a * b).sum()))


# ---------------------------------------------------------------- tout
def run():
    d = frame()
    ix = pd.read_parquet(C.DB / "index.parquet")
    ep = episode()
    t = d.index
    pre = np.asarray(t < pd.Timestamp("2026-02-28"))        # veille des premières frappes
    ex = np.asarray(t < ep["start"])
    if ep["end"] is not None:
        ex |= np.asarray(t > ep["end"])
    # une ligne n'est admise hors crise que si sa cible à h séances reste hors crise
    def clean(u, h):
        s = pd.Series(u.astype(float), t)
        return ((s > 0) & (F.ahead(s, h).fillna(0) == 1)).to_numpy()
    R = dict(episode={k: (str(v.date()) if isinstance(v, pd.Timestamp) else v) for k, v in ep.items()}, k1=k1())

    # K2 : principal, trois horizons
    main = {h: test(d, h, [d["shock:gulf"]]) for h in C.HORIZONS}
    hp = F.holm([main[h]["cw_p"] for h in C.HORIZONS])
    R["k2"] = {h: dict(slim(main[h]), holm=float(p)) for h, p in zip(C.HORIZONS, hp)}
    R["insample"] = {h: full_sample(d, h, "shock:gulf") for h in C.HORIZONS}
    R["insample_pre"] = {h: full_sample(d[pre], h, "shock:gulf") for h in C.HORIZONS}
    R["insample_har"] = {h: full_sample(d, h, "shock:gulf", ("h1", "h5", "h22")) for h in C.HORIZONS}
    # OVX seul contre HAR, pour situer
    R["ovx_vs_har"] = {h: slim(test(d, h, [d.ovx], base=("h1", "h5", "h22"))) for h in C.HORIZONS}
    R["vs_har"] = {h: slim(test(d, h, [d["shock:gulf"]], base=("h1", "h5", "h22"))) for h in C.HORIZONS}
    # calendrier favorable et autre brut
    d0 = frame(lag=0)
    R["lag0"] = {h: slim(test(d0, h, [d0["shock:gulf"]])) for h in C.HORIZONS}
    do = frame(lag="open")
    R["open"] = {h: slim(test(do, h, [do["shock:gulf"]])) for h in C.HORIZONS}
    d6 = frame(name="index_60")                                 # règle du plan à la lettre : trafic habituel sur 60 jours seulement
    R["ref60"] = {h: slim(test(d6, h, [d6["shock:gulf"]])) for h in C.HORIZONS}
    cl = frame("CL=F")
    R["wti"] = {h: slim(test(cl, h, [cl["shock:gulf"]])) for h in C.HORIZONS}

    # K3 : hors épisode, arrêt avant l'épisode, périodes
    R["k3"] = {h: slim(test(d, h, [d["shock:gulf"]], use=clean(ex, h))) for h in C.HORIZONS}
    R["k3_stop"] = {h: slim(test(d, h, [d["shock:gulf"]], use=clean(pre, h))) for h in C.HORIZONS}
    m5 = main[5]
    dd = pd.Series(m5["d"], t[m5["ok"]])
    q0 = pd.Series(m5["q0"], t[m5["ok"]])
    R["by_year"] = {int(y): dict(n=int(len(g)), gain=float(g.sum() / q0[g.index].sum())) for y, g in dd.groupby(dd.index.year)}
    mo = dd.groupby(dd.index.to_period("M")).sum()
    worst, best = mo.idxmin(), mo.idxmax()
    drop = lambda p: float(dd[dd.index.to_period("M") != p].sum() / q0[q0.index.to_period("M") != p].sum())
    R["influence"] = dict(best_month=str(best), gain_without_best=drop(best), worst_month=str(worst), gain_without_worst=drop(worst))
    R["power"] = dict(gain_se=m5["gain_se"], mde=2.49 * m5["gain_se"], blocks=int(m5["n"] // 5), blocks22=int(m5["n"] // 22))

    # K4 : zones témoins et décalages circulaires
    R["zones"] = {z: {h: slim(test(d, h, [d[f"shock:{z}"]])) for h in C.HORIZONS} for z in C.ZONES}
    i0 = np.flatnonzero(d["shock:gulf"].notna())[0]
    x = d["shock:gulf"].to_numpy()[i0:]
    shifts = np.arange(60, len(x) - 60, 4)
    G = np.array([test(d, 5, [np.r_[np.full(i0, np.nan), np.roll(x, s)]])["gain"] for s in shifts])
    R["placebo"] = dict(n=len(G), q95=float(np.percentile(G, 95)), median=float(np.median(G)), p=float((G >= m5["gain"]).mean()), gains=[round(float(g), 5) for g in G])

    # grille complète
    rows = []
    for a, D in (("Brent", d), ("WTI", cl)):
        for z in C.ZONES:
            for c in VARS:
                for h in C.HORIZONS:
                    for bn, base in (("HAR+OVX", ("h1", "h5", "h22", "ovx")), ("HAR", ("h1", "h5", "h22"))):
                        rows.append(dict(asset=a, zone=z, var=c, h=h, base=bn, **slim(test(D, h, [D[f"{c}:{z}"]], base=base))))
    g = pd.DataFrame(rows)
    g["bh"] = F.bh(g.cw_p)
    g.to_csv(C.OUT / "grid.csv", index=False)
    R["grid"] = dict(n=len(g), raw05=int((g.cw_p < 0.05).sum()), bh05=int((g.bh < 0.05).sum()), gain2_bh=int(((g.bh < 0.05) & (g.gain >= 0.02)).sum()),
                     best=g.sort_values("bh").head(12)[["asset", "zone", "var", "h", "base", "gain", "cw_t", "cw_p", "bh"]].to_dict("records"))
    # les deux variables du ciel ensemble
    R["joint"] = {h: slim(test(d, h, [d["shock:gulf"], d["thin:gulf"]])) for h in C.HORIZONS}

    # K5
    R["events"] = event_study(d, ix)
    R["events_ctrl"] = {z: {k: v for k, v in event_study(d, ix, z).items() if k in ("n", "ab5")} for z in C.CONTROLS}
    R["reverse"] = reverse(d)
    R["reverse_pre"] = reverse(d, pre)
    R["leadlag"] = leadlag(d)
    R["leadlag_pre"] = leadlag(d, pre)

    # validation : l'horaire du Brent (contrat CME peu traité) rebondit entre achat et vente, le WTI horaire sert donc d'arbitre
    q = pd.concat([np.log(vol.daily("BZ=F").v), np.log(vol.daily("CL=F").v), np.log(vol.hourly_rv("BZ=F")), np.log(vol.hourly_rv("CL=F"))],
                  axis=1, keys=["gk_brent", "gk_wti", "h_brent", "h_wti"], sort=True)["2024-08":]
    R["vol_check"] = dict(n=int(q.dropna().shape[0]), **{f"{a}~{b}": float(q[a].corr(q[b])) for a, b in (("gk_brent", "h_wti"), ("gk_brent", "h_brent"), ("gk_wti", "h_wti"), ("gk_brent", "gk_wti"))})
    R["shocks"] = shocks(d, ix)
    R["event_sens"] = {f"J>{j:.1%}, q{int(100 * q)}": event_count(ix, d.index, j, q) for j in (.005, .01, .02) for q in (.9, .95)}
    R["onsets"] = onsets(d, ix)
    R["blind"] = blind(ix)
    R["switch_on"] = switch_on(d, ix)
    R["reaction"] = reaction(d)

    s = {}
    k2 = R["k2"][5]
    s["K1"] = bool(R["k1"]["share"] >= .7 and R["k1"]["p"] < .05)
    s["K2"] = bool(k2["gain"] >= .02 and k2["holm"] < .05)
    s["K3"] = bool(R["k3"][5]["gain"] > 0 and R["k3"][5]["cw_p"] < .10)
    s["K4"] = bool(k2["gain"] > R["placebo"]["q95"] and all(k2["gain"] > R["zones"][z][5]["gain"] for z in C.CONTROLS))
    e5 = R["events"]["ab5"]
    s["K5"] = bool(e5["mean"] > 0 and e5["ci"][0] > 0 and e5["n"] >= 8)
    s["verdict"] = "GO" if all(s.values()) else ("CONDITIONNEL" if s["K1"] and s["K2"] and s["K4"] else "KILL")
    R["score"] = s
    d.join(pd.DataFrame(dict(f0=np.nan), d.index)).to_parquet(C.DB / "frame.parquet")
    (C.OUT / "results.json").write_text(json.dumps(R, indent=1, default=float))
    return R


if __name__ == "__main__":
    R = run()
    print(R["score"])
