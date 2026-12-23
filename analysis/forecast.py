"""HAR en logs, hors échantillon en fenêtre croissante, pertes et tests."""
import numpy as np
from scipy import stats


def expanding_ols(X, y, h, min_train, use=None):
    """Prévision de y[t] (moyenne sur t+1..t+h) avec les lignes i <= t - h seulement. Équations normales cumulées.
    use : lignes admises (apprentissage et évaluation). Rend prévision et variance résiduelle d'apprentissage."""
    n, p = X.shape
    good = np.isfinite(X).all(1) & np.isfinite(y)
    if use is not None:
        good &= use
    X0, y0 = np.where(good[:, None], X, 0.0), np.where(good, y, 0.0)
    XX = np.cumsum(X0[:, :, None] * X0[:, None, :], 0)
    Xy = np.cumsum(X0 * y0[:, None], 0)
    yy, m = np.cumsum(y0 ** 2), np.cumsum(good)
    f, s2 = np.full(n, np.nan), np.full(n, np.nan)
    ev = np.isfinite(X).all(1) if use is None else np.isfinite(X).all(1) & use
    t = np.array([i for i in range(h, n) if ev[i] and m[i - h] >= min_train], int)
    if len(t) == 0:
        return f, s2
    A, b = XX[t - h] + 1e-9 * np.eye(p), Xy[t - h]
    c = np.linalg.solve(A, b[:, :, None])[:, :, 0]
    f[t] = (c * X[t]).sum(1)
    s2[t] = (yy[t - h] - (c * b).sum(1)) / (m[t - h] - p)
    return f, s2


def qlike(v, f, s2):
    """v variance réalisée, f prévision de log variance ; correction de moyenne log-normale."""
    r = v / np.exp(f + 0.5 * s2)
    return r - np.log(r) - 1


def nw_mean(x, lag):
    """Moyenne et erreur type de Newey-West."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n, m = len(x), x.mean()
    e = x - m
    g = e @ e / n
    for k in range(1, min(lag, n - 1) + 1):
        g += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return m, np.sqrt(max(g, 1e-300) / n), n


def compare(v, y, f0, s0, f1, s1, h):
    """Gain de l'ajout (modèle 1) sur la référence emboîtée (modèle 0)."""
    ok = np.isfinite(f0) & np.isfinite(f1) & np.isfinite(y)
    v, y, f0, s0, f1, s1 = (a[ok] for a in (v, y, f0, s0, f1, s1))
    q0, q1 = qlike(v, f0, s0), qlike(v, f1, s1)
    lag = max(h, int(4 * (len(y) / 100) ** (2 / 9))) + (h if h > 1 else 0)
    dm, se, n = nw_mean(q0 - q1, lag)
    e0, e1 = (y - f0) ** 2, (y - f1) ** 2
    cw, cse, _ = nw_mean(e0 - e1 + (f0 - f1) ** 2, lag)
    return dict(n=n, qlike0=q0.mean(), qlike1=q1.mean(), gain=1 - q1.mean() / q0.mean(), gain_se=se / q0.mean(),
                gain_mse=1 - e1.mean() / e0.mean(), dm_t=dm / se, cw_t=cw / cse, cw_p=float(stats.norm.sf(cw / cse)),
                d=q0 - q1, q0=q0, ok=ok)


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    a = np.maximum.accumulate((len(p) - np.arange(len(p))) * p[o])
    r = np.empty_like(a)
    r[o] = np.minimum(a, 1)
    return r


def bh(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    a = np.minimum.accumulate((p[o] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
    r = np.empty_like(a)
    r[o] = np.minimum(a, 1)
    return r


def har(x, lags=(1, 5, 22)):
    """Moyennes passées de x (Series), log appliqué par l'appelant si besoin."""
    return np.column_stack([x.rolling(k, min_periods=max(1, int(0.8 * k))).mean() for k in lags])


def ahead(x, h):
    """Moyenne de x sur t+1..t+h."""
    return x[::-1].rolling(h, min_periods=h).mean()[::-1].shift(-1)
