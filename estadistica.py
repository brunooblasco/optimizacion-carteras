"""Métricas y contrastes estadísticos."""
import numpy as np


def sharpe(r, rf):
    x = r - rf.reindex(r.index)
    return x.mean() / x.std() * np.sqrt(12)


def metricas(r, rf):
    curva = (1 + r).cumprod()
    return {"CAGR": curva.iloc[-1] ** (12 / len(r)) - 1,
            "Volatilidad": r.std() * np.sqrt(12),
            "Sharpe": sharpe(r, rf),
            "Max drawdown": (curva / curva.cummax() - 1).min()}


def contraste_sharpe(r1, r2, rf, n=5000, bloque=6, semilla=0):
    """Diferencia de Sharpe anual (r1 - r2) y p-valor por bootstrap circular por bloques
    (en la línea de Ledoit y Wolf, 2008): no supone meses independientes ni normalidad."""
    rfv = rf.reindex(r1.index).values
    X = np.column_stack([r1.values - rfv, r2.values - rfv])
    T = len(X)

    def dif(M):
        s = M.std(axis=-2, ddof=1)
        sh = M.mean(axis=-2) / np.where(s > 0, s, np.nan) * np.sqrt(12)
        return sh[..., 0] - sh[..., 1]

    d = dif(X)
    if not np.isfinite(d) or np.allclose(X[:, 0], X[:, 1]):
        return 0.0, 1.0
    rng = np.random.default_rng(semilla)
    nb = int(np.ceil(T / bloque))
    idx = (rng.integers(0, T, (n, nb))[:, :, None] + np.arange(bloque)).reshape(n, -1)[:, :T] % T
    d_boot = dif(X[idx])
    p = np.nanmean(np.abs(d_boot - d) >= abs(d))
    return float(d), max(float(p), 1 / n)


def holm(pvalores):
    """p-valores ajustados por Holm (comparaciones múltiples)."""
    p = np.asarray(pvalores, dtype=float)
    ajust = np.empty_like(p)
    acum = 0.0
    for k, i in enumerate(np.argsort(p)):
        acum = max(acum, min(1.0, (len(p) - k) * p[i]))
        ajust[i] = acum
    return ajust


def veredicto(d, p):
    return "no significativo" if p >= 0.05 else ("SÍ, gana" if d > 0 else "SÍ, pierde")


def deflated_sharpe(r, rf, sharpes_ensayos):
    """Deflated Sharpe Ratio (Bailey y López de Prado, 2014): probabilidad de que el Sharpe
    sea mayor que cero teniendo en cuenta cuántas configuraciones se han probado (ensayos),
    su dispersión y la asimetría y colas gruesas de las rentabilidades. Todo en base mensual."""
    from scipy.stats import norm, skew, kurtosis
    x = (r - rf.reindex(r.index)).values
    T, sr = len(x), x.mean() / x.std(ddof=1)
    ensayos = np.asarray(sharpes_ensayos, dtype=float)
    ensayos = ensayos[np.isfinite(ensayos)]
    N = len(ensayos)
    gamma = 0.5772156649
    if N > 1 and ensayos.var(ddof=1) > 0:
        sr0 = np.sqrt(ensayos.var(ddof=1)) * ((1 - gamma) * norm.ppf(1 - 1 / N)
                                               + gamma * norm.ppf(1 - 1 / (N * np.e)))
    else:
        sr0 = 0.0
    g3, g4 = skew(x), kurtosis(x, fisher=False)
    den = np.sqrt(max(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2, 1e-12))
    return float(norm.cdf((sr - sr0) * np.sqrt(T - 1) / den)), float(sr0 * np.sqrt(12))
