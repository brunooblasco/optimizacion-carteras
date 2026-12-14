import numpy as np
import pandas as pd
import pytest
from backtest import backtest
from config import Config
from estrategias import igual
from fiscal import irpf_ahorro

IDX = pd.date_range("2015-01-31", periods=60, freq="ME")
SIN_FRICCIONES = dict(comision_pct=0, comision_min=0, spread_pct=0, umbral_operacion=0,
                      min_activos=1, ventana=12, rebalanceo=1)


def _datos(precios, dividendos=None):
    P = pd.DataFrame(precios, index=IDX)
    D = pd.DataFrame(0.0 if dividendos is None else dividendos, index=IDX, columns=P.columns)
    rets = (P + D) / P.shift(1) - 1
    return P, D, rets, pd.Series(0.0, index=IDX)


def test_sin_fricciones_replica_la_rentabilidad():
    precios = {"A": 100 * 1.01 ** np.arange(60), "B": 50 * 1.01 ** np.arange(60)}
    P, D, rets, rf = _datos(precios)
    r, extra, _ = backtest(P, D, rets, rf, igual, Config(aplicar_impuestos=False, **SIN_FRICCIONES))
    assert r.values == pytest.approx(0.01)
    assert extra["Neto tras vender (€)"] == pytest.approx(extra["Valor final (€)"])


def test_dividendos_se_cobran_y_reinvierten():
    P, D, rets, rf = _datos({"A": np.full(60, 100.0)}, {"A": np.full(60, 1.0)})
    r, _, _ = backtest(P, D, rets, rf, igual, Config(aplicar_impuestos=False, **SIN_FRICCIONES))
    assert r.values == pytest.approx(0.01)


def test_impuesto_final_sobre_plusvalia_latente():
    P, D, rets, rf = _datos({"A": np.linspace(100, 200, 60)})
    cfg = Config(**SIN_FRICCIONES)
    r, extra, _ = backtest(P, D, rets, rf, igual, cfg)
    t0 = P.index.get_loc(r.index[0]) - 1                # mes en que se invierte todo
    inicial = 10_000 * 200 / P["A"].iloc[t0]
    ganancia = inicial - 10_000
    assert extra["Neto tras vender (€)"] == pytest.approx(inicial - irpf_ahorro(ganancia, cfg.tramos_ahorro))


def test_costes_reducen_el_resultado():
    precios = {"A": 100 * 1.01 ** np.arange(60), "B": 100 * 0.995 ** np.arange(60)}
    P, D, rets, rf = _datos(precios)
    base = dict(SIN_FRICCIONES, umbral_operacion=0.0)
    sin = backtest(P, D, rets, rf, igual, Config(aplicar_impuestos=False, **base))[1]
    con = backtest(P, D, rets, rf, igual, Config(aplicar_impuestos=False,
                   **dict(base, comision_pct=0.0012, comision_min=1, spread_pct=0.001)))[1]
    assert con["Neto tras vender (€)"] < sin["Neto tras vender (€)"]
    assert con["Costes (€)"] > 0
