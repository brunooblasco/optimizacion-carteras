import numpy as np
import pandas as pd
import pytest
from estadistica import holm, contraste_sharpe

IDX = pd.date_range("2010-01-31", periods=180, freq="ME")
RF = pd.Series(0.0, index=IDX)


def test_holm():
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_series_identicas_no_difieren():
    r = pd.Series(np.random.default_rng(0).normal(0.005, 0.03, 180), index=IDX)
    assert contraste_sharpe(r, r.copy(), RF)[1] == 1.0


def test_detecta_diferencia_clara():
    rng = np.random.default_rng(1)
    a = pd.Series(rng.normal(0.02, 0.02, 180), index=IDX)
    b = pd.Series(rng.normal(0.00, 0.02, 180), index=IDX)
    d, p = contraste_sharpe(a, b, RF, n=2000)
    assert d > 0 and p < 0.01


def test_no_detecta_diferencia_inexistente():
    rng = np.random.default_rng(2)
    a = pd.Series(rng.normal(0.005, 0.03, 180), index=IDX)
    b = pd.Series(rng.normal(0.005, 0.03, 180), index=IDX)
    assert contraste_sharpe(a, b, RF, n=2000)[1] > 0.05


def test_deflated_sharpe_penaliza_muchos_ensayos():
    from estadistica import deflated_sharpe
    rng = np.random.default_rng(5)
    r = pd.Series(rng.normal(0.006, 0.03, 180), index=IDX)
    pocos, _ = deflated_sharpe(r, RF, [0.2, 0.21])
    muchos, _ = deflated_sharpe(r, RF, rng.normal(0.1, 0.08, 500))
    assert 0 <= muchos < pocos <= 1
