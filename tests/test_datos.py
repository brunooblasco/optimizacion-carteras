import numpy as np
import pandas as pd
import pytest
from datos import a_euros, mensualizar, validar, datos_ejemplo

DIAS = pd.bdate_range("2020-01-01", "2021-12-31")


def test_conversion_a_euros_usa_el_cambio_del_dia_o_el_anterior():
    usd = pd.DataFrame({"X": [110.0, 110.0, 110.0]}, index=DIAS[:3])
    fx = pd.Series([1.10, 1.25], index=[DIAS[0], DIAS[2]])        # falta el cambio del día 2
    eur = a_euros(usd, fx)["X"].values
    assert eur == pytest.approx([100.0, 100.0, 88.0])


def test_validacion_elimina_picos_aislados():
    s = pd.DataFrame({"A": np.full(len(DIAS), 100.0)}, index=DIAS)
    s.iloc[50, 0] = 300.0
    close, adj, inf = validar(s.copy(), s.copy())
    assert close["A"].max() == pytest.approx(100.0) and "A" in inf


def test_dividendos_se_deducen_de_ambos_precios():
    adj = pd.DataFrame({"A": np.full(len(DIAS), 100.0)}, index=DIAS)
    close = adj.copy()
    close.loc[DIAS >= "2020-06-15", "A"] = 98.0                     # reparte 2 € el 15 de junio
    P, D, rets = mensualizar(close, adj)
    assert D.loc["2020-06-30", "A"] == pytest.approx(2.0)
    assert D["A"].drop(pd.Timestamp("2020-06-30")).abs().max() == pytest.approx(0)
    assert rets["A"].dropna().abs().max() == pytest.approx(0)      # rentabilidad total nula


def test_datos_de_ejemplo_son_coherentes():
    P, D, rets, rf = datos_ejemplo(["A", "B", "C", "D"])
    assert P.shape == D.shape == rets.shape and len(rf) == len(P)
    assert (D >= 0).all().all() and (D > 0).any().any()
