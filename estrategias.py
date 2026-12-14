"""Estrategias de asignación. Todas reciben el histórico de rentabilidades mensuales totales
(solo de los activos disponibles), el tipo sin riesgo mensual y la configuración, y devuelven
pesos que suman 1. Las optimizaciones se plantean como problemas convexos, así que el óptimo
que se encuentra es el global."""
import numpy as np
from scipy.cluster.hierarchy import linkage, leaves_list
from scipy.optimize import minimize
from scipy.spatial.distance import squareform
from sklearn.covariance import LedoitWolf

OPC = {"ftol": 1e-12, "maxiter": 2000}


def _limpia(w):
    w = np.clip(w, 0, None)
    return w / w.sum()


def min_varianza(cov, w_max):
    n = len(cov)
    res = minimize(lambda w: w @ cov @ w, np.full(n, 1 / n), jac=lambda w: 2 * cov @ w,
                   method="SLSQP", bounds=[(0, w_max)] * n, options=OPC,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)}])
    return _limpia(res.x) if res.success else np.full(n, 1 / n)


def max_sharpe(mu, cov, rf, w_max):
    """Cartera tangente con 0 ≤ w ≤ w_max, en su forma convexa (Cornuéjols y Tütüncü):
    min y'Σy  s.a.  (μ - rf)'y = 1,  y ≥ 0,  y_i ≤ w_max·Σy  →  w = y / Σy.
    Si ningún activo bate al tipo sin riesgo, no existe cartera tangente: se usa la de mínima varianza."""
    n = len(mu)
    ex = mu - rf
    if ex.max() <= 0:
        return min_varianza(cov, w_max)
    y0 = np.where(ex > 0, ex, 0)
    y0 = y0 / (ex @ y0)
    cons = [{"type": "eq", "fun": lambda y: ex @ y - 1, "jac": lambda y: ex},
            {"type": "ineq", "fun": lambda y: w_max * y.sum() - y,
             "jac": lambda y: w_max * np.ones((n, n)) - np.eye(n)}]
    res = minimize(lambda y: y @ cov @ y, y0, jac=lambda y: 2 * cov @ y, method="SLSQP",
                   bounds=[(0, None)] * n, constraints=cons, options=OPC)
    if not res.success or res.x.sum() <= 0:
        return min_varianza(cov, w_max)
    return _limpia(res.x)


def paridad_riesgo(cov):
    """Equal Risk Contribution en su forma convexa (Spinu, 2013):
    min ½ y'Σy - Σ (1/n)·log y_i  →  w = y / Σy. Solución única; sin tope de peso por definición."""
    n = len(cov)
    b = np.full(n, 1 / n)
    res = minimize(lambda y: 0.5 * y @ cov @ y - b @ np.log(y), 1 / np.sqrt(np.diag(cov)),
                   jac=lambda y: cov @ y - b / y, method="L-BFGS-B",
                   bounds=[(1e-12, None)] * n, options={"ftol": 1e-15, "gtol": 1e-12, "maxiter": 5000})
    return _limpia(res.x)


def hrp(cov):
    """Hierarchical Risk Parity (López de Prado, 2016): agrupa los activos por correlación,
    los ordena según el árbol y reparte el riesgo por bisección recursiva. No invierte la
    matriz de covarianzas, así que es estable con muchos activos y poca historia."""
    n = len(cov)
    if n == 1:
        return np.ones(1)
    vol = np.sqrt(np.diag(cov))
    corr = np.clip(cov / np.outer(vol, vol), -1, 1)
    dist = np.sqrt(np.clip(0.5 * (1 - corr), 0, None))
    np.fill_diagonal(dist, 0)
    orden = leaves_list(linkage(squareform(dist, checks=False), method="single"))
    w = np.ones(n)
    grupos = [orden]
    while grupos:
        nuevos = []
        for g in grupos:
            if len(g) < 2:
                continue
            izq, der = g[:len(g) // 2], g[len(g) // 2:]
            var = []
            for s in (izq, der):
                c = cov[np.ix_(s, s)]
                ivp = 1 / np.diag(c)
                ivp /= ivp.sum()
                var.append(ivp @ c @ ivp)
            alfa = 1 - var[0] / (var[0] + var[1])
            w[izq] *= alfa
            w[der] *= 1 - alfa
            nuevos += [izq, der]
        grupos = nuevos
    return w / w.sum()


# ---------- Estrategias (misma firma) ----------
def igual(r, rf, cfg):
    return np.full(r.shape[1], 1 / r.shape[1])


def markowitz(r, rf, cfg):
    return max_sharpe(r.mean().values, r.cov().values, rf, cfg.w_max)


def ledoit_wolf(r, rf, cfg):
    return max_sharpe(r.mean().values, LedoitWolf().fit(r.values).covariance_, rf, cfg.w_max)


def paridad(r, rf, cfg):
    return paridad_riesgo(LedoitWolf().fit(r.values).covariance_)


def sesenta_cuarenta(r, rf, cfg):
    """Cartera 60/40 fija (cfg.cartera_6040); se renormaliza si falta algún activo."""
    w = np.array([cfg.cartera_6040.get(c, 0.0) for c in r.columns])
    return w / w.sum() if w.sum() > 0 else igual(r, rf, cfg)


def minima_varianza(r, rf, cfg):
    return min_varianza(LedoitWolf().fit(r.values).covariance_, cfg.w_max)


def hrp_estrategia(r, rf, cfg):
    return hrp(LedoitWolf().fit(r.values).covariance_)


def momentum(r, rf, cfg):
    subida = (1 + r.iloc[-cfg.momentum_meses:]).prod().values - 1
    k = min(cfg.momentum_top, len(subida))
    w = np.zeros(len(subida))
    w[np.argsort(subida)[-k:]] = 1 / k
    return w


ESTRATEGIAS = {"Igual": igual, "60/40": sesenta_cuarenta, "Markowitz": markowitz,
               "Ledoit-Wolf": ledoit_wolf, "Mín. varianza": minima_varianza,
               "Paridad riesgo": paridad, "HRP": hrp_estrategia, "Momentum": momentum}
OPTIMIZADAS = ["Markowitz", "Ledoit-Wolf", "Mín. varianza", "Paridad riesgo", "HRP"]
