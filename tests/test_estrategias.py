import numpy as np
import pandas as pd
import pytest
from config import Config
from estrategias import max_sharpe, min_varianza, paridad_riesgo, momentum

rng = np.random.default_rng(42)
A = rng.normal(size=(5, 5))
COV = (A @ A.T + np.eye(5)) * 1e-3
MU = np.array([0.010, 0.006, 0.004, 0.008, 0.002])


def _simplex_acotado(n_muestras, n, w_max):
    w = rng.dirichlet(np.ones(n), n_muestras)
    return w[(w <= w_max).all(axis=1)]


def test_max_sharpe_es_optimo_global():
    w = max_sharpe(MU, COV, 0.001, 0.4)
    assert w.sum() == pytest.approx(1) and (w >= -1e-9).all() and (w <= 0.4 + 1e-6).all()
    sh = lambda W: (W @ MU - 0.001) / np.sqrt(np.einsum("ij,jk,ik->i", W, COV, W))
    mejor_aleatorio = sh(_simplex_acotado(200_000, 5, 0.4)).max()
    assert sh(w[None])[0] >= mejor_aleatorio - 1e-9


def test_sin_cartera_tangente_usa_minima_varianza():
    w = max_sharpe(MU, COV, 0.05, 0.4)
    assert w == pytest.approx(min_varianza(COV, 0.4), abs=1e-6)


def test_minima_varianza_es_optima():
    w = min_varianza(COV, 0.4)
    W = _simplex_acotado(200_000, 5, 0.4)
    assert w @ COV @ w <= np.einsum("ij,jk,ik->i", W, COV, W).min() + 1e-12


def test_paridad_iguala_contribuciones():
    w = paridad_riesgo(COV)
    contrib = w * (COV @ w)
    assert w.sum() == pytest.approx(1)
    assert contrib.max() / contrib.min() == pytest.approx(1, abs=1e-5)


def test_momentum_elige_los_que_mas_suben():
    r = pd.DataFrame(np.tile([0.01, 0.03, -0.01, 0.02, 0.00, 0.025], (12, 1)))
    w = momentum(r, 0, Config(momentum_top=3))
    assert set(np.nonzero(w)[0]) == {1, 3, 5}


def test_hrp_reparte_por_grupos():
    from estrategias import hrp
    # dos grupos de activos muy correlacionados entre sí; el segundo, mucho más volátil
    corr = np.array([[1, .9, 0, 0], [.9, 1, 0, 0], [0, 0, 1, .9], [0, 0, .9, 1]])
    vol = np.array([0.01, 0.01, 0.05, 0.05])
    w = hrp(corr * np.outer(vol, vol))
    assert w.sum() == pytest.approx(1) and (w > 0).all()
    assert w[0] == pytest.approx(w[1]) and w[2] == pytest.approx(w[3])
    assert w[:2].sum() / w[2:].sum() == pytest.approx(25, rel=1e-6)   # inversa de la varianza


def test_sesenta_cuarenta_renormaliza():
    from estrategias import sesenta_cuarenta
    r = pd.DataFrame(np.zeros((5, 3)), columns=["RV", "RF", "ORO"])
    cfg = Config(cartera_6040={"RV": 0.6, "RF": 0.4, "OTRO": 0.5})
    assert sesenta_cuarenta(r, 0, cfg) == pytest.approx([0.6, 0.4, 0])
