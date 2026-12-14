"""Auditoría de carteras modelo: compara carteras concretas, neto de costes e IRPF, y contrasta
si las diferencias son estadísticamente reales.

Ejemplo incluido: cartera 6 de Indexa Capital (60 % acciones / 40 % bonos) frente a hacerse uno
mismo una 60/40 con fondos indexados o con ETFs.

Uso:
    py -3.14 auditoria.py              # datos reales
    py -3.14 auditoria.py --ejemplo    # datos inventados, sin conexión
"""
import argparse
from dataclasses import replace

import numpy as np
import pandas as pd

from backtest import backtest
from config import Config, INICIO, FIN
from datos import cargar_precios, cargar_tipo_sin_riesgo, datos_ejemplo
from estadistica import metricas, contraste_sharpe, holm, veredicto

# Cartera 6 de Indexa (fondos Vanguard), replicada con ETFs UCITS equivalentes.
# Fuente de los pesos: Finect, «Fondos indexados de Indexa Capital en la cartera mediana» (act. mayo 2026).
INDEXA_6 = {
    "SXR8.DE": 0.27,   # Vanguard U.S. 500 Stock Index           -> iShares Core S&P 500
    "EXSA.DE": 0.16,   # Vanguard European Stock Index           -> iShares STOXX Europe 600
    "IS3N.DE": 0.06,   # Vanguard Emerging Markets Stock Index   -> iShares Core MSCI EM IMI
    "XDJP.DE": 0.05,   # Vanguard Japan Stock Index              -> Xtrackers Nikkei 225
    "IUSN.DE": 0.06,   # Vanguard Global Small-Cap Index         -> iShares MSCI World Small Cap
    "EUNH.DE": 0.11,   # Vanguard Euro Government Bond Index     -> iShares Core Euro Govt Bond
    "EUN5.DE": 0.07,   # Vanguard Euro Investment Grade Bond     -> iShares Core Euro Corp Bond
    "IBCI.DE": 0.04,   # Vanguard Eurozone Inflation-Linked Bond -> iShares Euro Inflation Linked Govt
    "EUNA.DE": 0.18,   # Vanguard U.S. Government + U.S. IG Credit (EUR hedged) -> iShares Global Aggregate Bond EUR Hedged
}
SESENTA_CUARENTA = {"IWDA.AS": 0.60, "IEAG.AS": 0.40}

NOMBRES = {"SXR8.DE": "RV EE. UU.", "EXSA.DE": "RV Europa", "IS3N.DE": "RV emergentes", "XDJP.DE": "RV Japón",
           "IUSN.DE": "RV small caps", "EUNH.DE": "Deuda pública euro", "EUN5.DE": "Bonos corporativos euro",
           "IBCI.DE": "Bonos ligados a inflación", "EUNA.DE": "Bonos globales (cubiertos)",
           "IWDA.AS": "RV mundo", "IEAG.AS": "Bonos euro agregados"}

# Supuestos de cada forma de invertir. Los ETFs ya llevan su comisión (TER) dentro del precio, así que
# coste_anual es solo lo que se paga además: gestión, custodia y la diferencia de TER de los fondos.
FONDOS = dict(traspasos=True, comision_pct=0.0, comision_min=0.0, spread_pct=0.0)
CARTERAS = {
    "Indexa 6 (fondos, gestionada)": (INDEXA_6, dict(FONDOS, coste_anual=0.0035, umbral_desviacion=0.015, rebalanceo=1)),
    "Indexa 6 copiada con ETFs": (INDEXA_6, dict(rebalanceo=12)),
    "60/40 con 2 fondos indexados": (SESENTA_CUARENTA, dict(FONDOS, coste_anual=0.0, rebalanceo=12)),
    "60/40 con 2 ETFs": (SESENTA_CUARENTA, dict(rebalanceo=12)),
}
REFERENCIA = "Indexa 6 (fondos, gestionada)"


def pesos_fijos(pesos):
    def estrategia(r, rf, cfg):
        w = np.array([pesos.get(c, 0.0) for c in r.columns])
        return w / w.sum()
    return estrategia


def auditar(P, D, rets, rf, capital=10_000):
    todos = sorted({t for p, _ in CARTERAS.values() for t in p})
    P, D, rets = P[todos], D[todos], rets[todos]
    series, filas = {}, {}
    for nombre, (pesos, cambios) in CARTERAS.items():
        cfg = replace(Config(capital=capital, ventana=2, min_activos=len(todos)), **cambios)
        r, extra, _ = backtest(P, D, rets, rf, pesos_fijos(pesos), cfg)
        series[nombre] = r
        neto_anual = (extra["Neto tras vender (€)"] / capital) ** (12 / len(r)) - 1
        filas[nombre] = {**metricas(r, rf), "CAGR neto tras vender": neto_anual, **extra}
    return series, pd.DataFrame(filas).T


def informe(series, tabla, rf, capital):
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", None)
    idx = series[REFERENCIA].index
    print(f"\n=== AUDITORÍA: cartera 6 de Indexa frente a alternativas ({idx[0]:%Y-%m} a {idx[-1]:%Y-%m}, "
          f"{f'{capital:,.0f}'.replace(',', '.')} € iniciales) ===")
    t = tabla[["CAGR neto tras vender", "CAGR", "Volatilidad", "Sharpe", "Max drawdown",
               "Neto tras vender (€)", "Costes (€)", "Impuestos (€)"]].copy()
    for c in ["CAGR neto tras vender", "CAGR", "Volatilidad", "Max drawdown"]:
        t[c] = t[c].map("{:.1%}".format)
    t["Sharpe"] = t["Sharpe"].map("{:.2f}".format)
    for c in ["Neto tras vender (€)", "Costes (€)", "Impuestos (€)"]:
        t[c] = t[c].map(lambda v: f"{v:,.0f}".replace(",", "."))
    print(t.to_string())

    print(f"\n=== ¿LAS DIFERENCIAS FRENTE A «{REFERENCIA}» SON REALES? (bootstrap por bloques, Holm) ===")
    otras = [n for n in series if n != REFERENCIA]
    tests = [contraste_sharpe(series[n], series[REFERENCIA], rf) for n in otras]
    for n, (d, p), ph in zip(otras, tests, holm([p for _, p in tests])):
        dif_neta = tabla.loc[n, "CAGR neto tras vender"] - tabla.loc[REFERENCIA, "CAGR neto tras vender"]
        print(f"  {n:32s} rentab. neta {dif_neta:+.2%} anual · dif. Sharpe {d:+.2f} · p Holm = {ph:.3f} · {veredicto(d, ph)}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ax = pd.DataFrame({k: (1 + v).cumprod() * capital for k, v in series.items()}).plot(
        figsize=(10, 5), title="Cartera 6 de Indexa frente a alternativas (€, antes del IRPF final)")
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("auditoria_indexa.png", dpi=150)
    print("\nGráfico guardado en auditoria_indexa.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ejemplo", action="store_true")
    ap.add_argument("--capital", type=float, default=10_000)
    a = ap.parse_args()
    todos = sorted({t for p, _ in CARTERAS.values() for t in p})
    if a.ejemplo:
        P, D, rets, rf = datos_ejemplo(todos)
    else:
        P, D, rets = cargar_precios(todos, INICIO, FIN, cache="auditoria_indexa")
        rf = cargar_tipo_sin_riesgo(P.index)
    series, tabla = auditar(P, D, rets, rf, a.capital)
    informe(series, tabla, rf, a.capital)
    print("\nSupuestos: Indexa = 0,35 % anual sobre lo que ya cobran los ETFs equivalentes, rebalanceo si algún "
          "peso se desvía más de 1,5 puntos, traspasos sin tributar. ETFs = MyInvestor, rebalanceo anual con IRPF.")


if __name__ == "__main__":
    main()
