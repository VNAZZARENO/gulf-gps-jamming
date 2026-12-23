import numpy as np
import pandas as pd

from analysis import forecast as F
from analysis.index import shock, zone_daily
from analysis.vol import gk
from data.gpsjam import zone_of


def test_zones():
    assert zone_of(26.5, 56.3) == ["gulf", "hormuz"]
    assert zone_of(24.7, 46.7) == []            # Riyad
    assert zone_of(33.3, 44.4) == []            # Bagdad
    assert zone_of(34.0, 33.0) == ["eastmed"]


def grid(T=80, H=10, n=50., b=1.):
    d = pd.date_range("2024-01-01", periods=T)
    return pd.DataFrame(n, d, range(H)), pd.DataFrame(b, d, range(H))


def test_single_bad_aircraft_is_ignored_and_share_is_exact():
    n, b = grid()
    assert (zone_daily(n, b).J_raw == 0).all()
    b.iloc[-1] = 11.
    assert np.isclose(zone_daily(n, b).J_raw.iloc[-1], 10 / 50)


def test_empty_sky_is_missing():
    n, b = grid()
    n.iloc[-1, :8] = 0.
    b.iloc[-1] = 0.
    d = zone_daily(n, b)
    assert d.ok.iloc[-2] and not d.ok.iloc[-1]


def test_shock_uses_the_past():
    x = pd.Series(np.r_[np.zeros(100), 3 * np.ones(3)])
    s = shock(x)
    assert np.isclose(s.iloc[-1], 3) and np.isclose(s.iloc[99], 0)
    y = x.copy()
    y.iloc[-1] = 99
    assert np.allclose(shock(y).iloc[:-1].dropna(), s.iloc[:-1].dropna())


def test_expanding_matches_direct_ols_and_never_looks_ahead():
    r = np.random.default_rng(0)
    X = np.column_stack([np.ones(300), r.normal(size=(300, 2))])
    y = X @ [1, 2, -1] + r.normal(size=300)
    f, _ = F.expanding_ols(X, y, 5, 50)
    c = np.linalg.lstsq(X[:196], y[:196], rcond=None)[0]
    assert np.isclose(f[200], X[200] @ c)
    y2 = y.copy()
    y2[196:] = 1e3
    assert np.isclose(F.expanding_ols(X, y2, 5, 50)[0][200], f[200])


def test_ahead():
    x = pd.Series(np.arange(10.))
    assert F.ahead(x, 3).iloc[2] == 4 and np.isnan(F.ahead(x, 3).iloc[7])


def test_clark_west_finds_a_real_signal_and_rejects_noise():
    r = np.random.default_rng(1)
    z, e = r.normal(size=(2, 1500))
    y = 0.5 * z + e
    one = np.ones((1500, 1))
    f0, s0 = F.expanding_ols(one, y, 1, 100)
    f1, s1 = F.expanding_ols(np.c_[one, z], y, 1, 100)
    assert F.compare(np.exp(y), y, f0, s0, f1, s1, 1)["cw_t"] > 5
    ts = []
    for k in range(40):
        f2, s2 = F.expanding_ols(np.c_[one, r.normal(size=1500)], y, 1, 100)
        ts.append(F.compare(np.exp(y), y, f0, s0, f2, s2, 1)["cw_t"])
    assert abs(np.mean(ts)) < 0.8


def test_gk_recovers_the_variance_of_a_random_walk():
    r = np.random.default_rng(2)
    p = np.exp(np.cumsum(r.normal(0, 0.02 / 40, size=(1500, 1600)), 1))
    v = gk(np.ones(1500), np.maximum(p.max(1), 1), np.minimum(p.min(1), 1), p[:, -1])
    assert abs(v.mean() / 0.02 ** 2 - 1) < 0.08


def test_corrections():
    assert np.allclose(F.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
    assert np.allclose(F.bh([0.01, 0.04, 0.03]), [0.03, 0.04, 0.04])


def test_a_month_of_empty_sky_does_not_become_normal():
    n, b = grid(T=200)
    n.iloc[150:] = 4.
    b.iloc[150:] = 0.
    assert zone_daily(n, b, long_win=None).ok.iloc[-1]          # défaut de la médiane courte seule
    assert not zone_daily(n, b).ok.iloc[150:].any()


def test_published_file_only():
    import config as C
    from analysis.run import align
    s = pd.Series(np.arange(10.), pd.date_range("2026-03-02", periods=10))      # lundi 2 mars
    ses = pd.DatetimeIndex(["2026-03-05", "2026-03-06", "2026-03-09"])
    assert list(align(s, ses)) == [2, 3, 6]                     # la veille ; pour le lundi, le dimanche
    assert list(align(s, ses, "open"))[:2] == [2, 5]            # avant l'ouverture du lundi : le samedi
