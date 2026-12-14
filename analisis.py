"""Cálculos del estudio. Cada función devuelve tablas (DataFrames) que luego se imprimen
o se pasan al informe HTML."""
from dataclasses import replace

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from backtest import backtest
from estadistica import metricas, sharpe, contraste_sharpe, holm, veredicto, deflated_sharpe
from estrategias import ESTRATEGIAS, OPTIMIZADAS


def _correr(P, D, rets, rf, nombre, cfg, ventana=None, rebalanceo=None):
    return backtest(P, D, rets, rf, ESTRATEGIAS[nombre], cfg, ventana, rebalanceo)


def _paralelo(cfg, tareas):
    return Parallel(n_jobs=cfg.n_jobs)(delayed(_correr)(*t) for t in tareas)


def escenario_base(P, D, rets, rf, cfg, nombres):
    res = _paralelo(cfg, [(P, D, rets, rf, n, cfg) for n in ESTRATEGIAS])
    series, filas, pesos, pesos_t = {}, {}, {}, {}
    for nombre, (r, extra, w) in zip(ESTRATEGIAS, res):
        series[nombre], pesos[nombre] = r, w
        cagr_neto = (extra["Neto tras vender (€)"] / cfg.capital) ** (12 / len(r)) - 1
        filas[nombre] = {**metricas(r, rf), "CAGR neto tras vender": cagr_neto, **extra}
    tabla = pd.DataFrame(filas).T
    pesos = pd.DataFrame(pesos, index=[nombres.get(c, c) for c in P.columns]) * 100

    pares = [(n, "Igual") for n in ESTRATEGIAS if n != "Igual"] + \
            [(n, "60/40") for n in OPTIMIZADAS] + \
            [("Markowitz", "Momentum"), ("Ledoit-Wolf", "Momentum")]
    tests = [contraste_sharpe(series[a], series[b], rf, cfg.bootstrap_n, cfg.bloque_meses) for a, b in pares]
    p_holm = holm([p for _, p in tests])
    contrastes = pd.DataFrame([{"Estrategia": a, "Frente a": b, "Dif. Sharpe": d, "p": p,
                                "p Holm": ph, "Correlación": series[a].corr(series[b]),
                                "Resultado": veredicto(d, ph)}
                               for (a, b), (d, p), ph in zip(pares, tests, p_holm)])
    return {"series": series, "tabla": tabla, "pesos": pesos, "contrastes": contrastes}


def mitades(series, rf):
    idx = next(iter(series.values())).index
    m = len(idx) // 2
    tramos = {f"{idx[0]:%Y-%m} a {idx[m - 1]:%Y-%m}": slice(0, m),
              f"{idx[m]:%Y-%m} a {idx[-1]:%Y-%m}": slice(m, None)}
    return pd.DataFrame({t: {n: sharpe(s.iloc[sl], rf) for n, s in series.items()}
                         for t, sl in tramos.items()})


def robustez(P, D, rets, rf, cfg):
    """Sharpe de cada estrategia en cada combinación de ventana y rebalanceo, con test frente al
    reparto igual corregido por Holm. Devuelve también los Sharpe mensuales de todos los ensayos
    (para el Deflated Sharpe Ratio)."""
    combos = [(v, reb) for v in cfg.ventanas_test for reb in cfg.rebalanceos_test]
    tareas = [(P, D, rets, rf, n, cfg, v, reb) for v, reb in combos for n in ESTRATEGIAS]
    res = iter(_paralelo(cfg, tareas))
    filas, pvals, celdas, ensayos = [], [], [], []
    for v, reb in combos:
        series = {n: next(res)[0] for n in ESTRATEGIAS}
        fila = {"Ventana": v, "Rebalanceo": reb, "Inicio": f"{series['Igual'].index[0]:%Y-%m}"}
        for n, r in series.items():
            fila[n] = sharpe(r, rf)
            ensayos.append(fila[n] / np.sqrt(12))
            if n != "Igual":
                celdas.append((len(filas), n))
                pvals.append(contraste_sharpe(r, series["Igual"], rf, cfg.bootstrap_n, cfg.bloque_meses)[1])
        filas.append(fila)
    tabla = pd.DataFrame(filas)
    signif = pd.DataFrame(False, index=tabla.index, columns=list(ESTRATEGIAS))
    for (i, n), ph in zip(celdas, holm(pvals)):
        signif.loc[i, n] = ph < 0.05
    return tabla, signif, ensayos


def deflactado(series, rf, ensayos):
    filas = {}
    for n, r in series.items():
        dsr, sr0 = deflated_sharpe(r, rf, ensayos)
        filas[n] = {"Sharpe": sharpe(r, rf), "Sharpe exigido por nº de ensayos": sr0,
                    "Prob. de Sharpe real (DSR)": dsr}
    return pd.DataFrame(filas).T


ESCENARIOS = {
    "Base (MyInvestor, 10.000 €, tope 40 %)": {},
    "Trade Republic (1 € fijo)": {"comision_pct": 0.0, "comision_min": 1.0},
    "Sin costes": {"comision_pct": 0.0, "comision_min": 0.0, "spread_pct": 0.0},
    "Capital 50.000 €": {"capital": 50_000.0},
    "Capital 250.000 €": {"capital": 250_000.0},
    "Tope por activo 25 %": {"w_max": 0.25},
    "Sin tope por activo": {"w_max": 1.0},
    "Sin impuestos": {"aplicar_impuestos": False},
}


def sensibilidad(P, D, rets, rf, cfg):
    """CAGR neto tras vender todo, en cada escenario de supuestos."""
    tareas = [(P, D, rets, rf, n, replace(cfg, **cambios))
              for cambios in ESCENARIOS.values() for n in ESTRATEGIAS]
    res = iter(_paralelo(cfg, tareas))
    filas = {}
    for esc, cambios in ESCENARIOS.items():
        capital = cambios.get("capital", cfg.capital)
        fila = {}
        for n in ESTRATEGIAS:
            r, extra, _ = next(res)
            fila[n] = (extra["Neto tras vender (€)"] / capital) ** (12 / len(r)) - 1
        filas[esc] = fila
    return pd.DataFrame(filas).T


def estudio_completo(P, D, rets, rf, cfg, nombres, robusto=True):
    base = escenario_base(P, D, rets, rf, cfg, nombres)
    out = {**base, "mitades": mitades(base["series"], rf)}
    if robusto:
        out["robustez"], out["signif"], ensayos = robustez(P, D, rets, rf, cfg)
        out["dsr"] = deflactado(base["series"], rf, ensayos)
        out["sensibilidad"] = sensibilidad(P, D, rets, rf, cfg)
    return out
