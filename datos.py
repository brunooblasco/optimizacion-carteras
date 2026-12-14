"""Descarga y validación de datos.

Precios: cierre sin ajustar por dividendos (Close) y cierre ajustado (Adj Close) de Yahoo.
El dividendo de cada mes se deduce de la diferencia entre ambas rentabilidades, así queda
coherente con el ajuste de Yahoo aunque falte el calendario de dividendos."""
import io
import os

import numpy as np
import pandas as pd

from config import URL_BCE, URL_BCE_FX, RF_ANUAL_RESPALDO, CARPETA_CACHE

SALTO = 0.15          # un movimiento diario > 15 % que se deshace al día siguiente es un error de datos
SALTO_AVISO = 0.20    # movimientos diarios > 20 % que no se deshacen: se avisan
DIAS_PLANOS = 15      # días seguidos con el mismo precio: posible dato congelado


def _quitar_picos(px):
    """Pone a NaN los días con un pico aislado (sube y baja, o baja y sube, más del umbral)."""
    r = px.pct_change(fill_method=None)
    pico = (r.abs() > SALTO) & (r.shift(-1).abs() > SALTO * 0.66) & (np.sign(r) != np.sign(r.shift(-1)))
    return px.mask(pico), pico


def validar(close, adj):
    informe = {}
    close, p1 = _quitar_picos(close)
    adj, p2 = _quitar_picos(adj)
    close, adj = close.mask(p2), adj.mask(p1)          # mismo día fuera en ambas series
    picos = (p1 | p2).sum()
    for c in close.columns:
        s = close[c].dropna()
        r = s.pct_change(fill_method=None).abs()
        planos = (s.diff() == 0).astype(int)
        racha = planos.groupby((planos == 0).cumsum()).cumsum().max()
        avisos = []
        if picos[c]:
            avisos.append(f"{int(picos[c])} picos corregidos")
        if (r > SALTO_AVISO).sum():
            avisos.append(f"{int((r > SALTO_AVISO).sum())} saltos >20 % sin revertir")
        if racha >= DIAS_PLANOS:
            avisos.append(f"precio sin cambios {int(racha)} días seguidos")
        if avisos:
            informe[c] = "; ".join(avisos)
    return close.ffill(), adj.ffill(), informe


def _csv_bce(url):
    import requests                                      # usa certifi: evita errores SSL en Windows
    texto = requests.get(url, timeout=30).text
    df = pd.read_csv(io.StringIO(texto), usecols=["TIME_PERIOD", "OBS_VALUE"], parse_dates=["TIME_PERIOD"])
    return df.set_index("TIME_PERIOD")["OBS_VALUE"].sort_index()


def cargar_eurusd(inicio, fin):
    """Dólares por euro, diario (BCE desde 1999; si falla, Yahoo desde 2003)."""
    try:
        fx = _csv_bce(URL_BCE_FX)
        print("Tipo de cambio EUR/USD: BCE")
    except Exception as e:
        import yfinance as yf
        print(f"Aviso: no se pudo descargar el EUR/USD del BCE ({e}); se usa Yahoo (desde 2003)")
        fx = yf.download("EURUSD=X", start=inicio, end=fin, auto_adjust=False, progress=False)["Close"].squeeze()
    return fx.loc[inicio:fin] if fin else fx.loc[inicio:]


def a_euros(df, eurusd):
    """Convierte precios en dólares a euros con el cambio del mismo día (o el último publicado)."""
    fx = eurusd.reindex(df.index.union(eurusd.index)).ffill().reindex(df.index)
    return df.div(fx, axis=0)


def descargar(tickers, inicio, fin, en_dolares=()):
    import yfinance as yf
    raw = yf.download(list(tickers), start=inicio, end=fin, auto_adjust=False, progress=False)
    close, adj = raw["Close"], raw["Adj Close"]
    if isinstance(close, pd.Series):
        close, adj = close.to_frame(tickers[0]), adj.to_frame(tickers[0])
    usd = [c for c in close.columns if c in set(en_dolares)]
    if usd:
        fx = cargar_eurusd(inicio, fin)
        close[usd], adj[usd] = a_euros(close[usd], fx), a_euros(adj[usd], fx)
    return close, adj


def cargar_precios(tickers, inicio, fin, en_dolares=(), cache=None, refrescar=False):
    """Descarga (o lee de la caché) los precios diarios, los valida y los pasa a mensual.
    La caché hace que los resultados sean reproducibles: se reutilizan los mismos datos."""
    ruta = os.path.join(CARPETA_CACHE, f"{cache}.csv") if cache else None
    if ruta and os.path.exists(ruta) and not refrescar:
        tabla = pd.read_csv(ruta, header=[0, 1], index_col=0, parse_dates=True)
        close, adj = tabla["Close"], tabla["Adj Close"]
        print(f"Datos leídos de la caché ({ruta}). Usa --refrescar para descargarlos de nuevo.")
    else:
        close, adj = descargar(tickers, inicio, fin, en_dolares)
        if ruta and close.notna().any().any():
            os.makedirs(CARPETA_CACHE, exist_ok=True)
            pd.concat({"Close": close, "Adj Close": adj}, axis=1).to_csv(ruta)
    vacios = [c for c in close.columns if close[c].isna().all() or adj[c].isna().all()]
    if vacios:
        print(f"Aviso: sin datos para {vacios}, se descartan")
        close, adj = close.drop(columns=vacios), adj.drop(columns=vacios)
    if close.empty:
        raise SystemExit("No se han descargado precios: revisa la conexión a internet y los tickers.")
    close, adj, informe = validar(close.dropna(how="all"), adj.dropna(how="all"))
    if informe:
        print("Validación de datos:")
        for c, txt in informe.items():
            print(f"  {c}: {txt}")
    print(f"{close.shape[1]} activos con datos, desde {close.index[0]:%Y-%m} hasta {close.index[-1]:%Y-%m}")
    return mensualizar(close, adj)


def mensualizar(close, adj):
    """Devuelve precios mensuales P, dividendo por participación D y rentabilidad total mensual."""
    P = close.resample("ME").last()
    A = adj.resample("ME").last()
    r_tot = A.pct_change(fill_method=None)
    r_pr = P.pct_change(fill_method=None)
    rend_div = (r_tot - r_pr)
    rend_div = rend_div.where(rend_div > 1e-4, 0.0)      # ruido de redondeo
    D = (rend_div * P.shift(1)).fillna(0.0)
    rets = (r_pr + rend_div).where(P.notna() & P.shift(1).notna())
    return P.iloc[1:], D.iloc[1:], rets.iloc[1:]


def cargar_tipo_sin_riesgo(indice):
    """Tipo sin riesgo mensual (tanto por uno) alineado con las fechas mensuales."""
    try:
        anual = _csv_bce(URL_BCE) / 100
        anual = anual.resample("ME").mean().ffill().reindex(indice, method="ffill").bfill()
        print(f"Tipo sin riesgo: facilidad de depósito del BCE "
              f"({anual.min():.2%} a {anual.max():.2%}, media {anual.mean():.2%})")
    except Exception as e:
        print(f"Aviso: no se pudo descargar el tipo del BCE ({e}); se usa {RF_ANUAL_RESPALDO:.1%} fijo")
        anual = pd.Series(RF_ANUAL_RESPALDO, index=indice)
    return anual / 12


def datos_ejemplo(tickers, inicio="2004-01-01", fin="2026-12-31", semilla=3):
    """Datos inventados (sin conexión) para demos y pruebas: precios diarios con dividendos,
    fechas de inicio escalonadas y un pico erróneo para probar la validación."""
    cols = list(tickers)
    rng = np.random.default_rng(semilla)
    dias = pd.bdate_range(inicio, fin)
    r = rng.normal(0.0002, 0.009, (len(dias), len(cols))) * rng.uniform(0.3, 1.5, len(cols))
    adj = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=dias, columns=cols)
    close = adj.copy()
    f = np.ones(len(dias))
    f[::126] = 0.99                                   # reparto semestral del 1 %
    for c in cols[::3]:
        close[c] = adj[c] * np.cumprod(f)
    for j in range(len(cols)):
        ini = rng.integers(0, 2500)
        close.iloc[:ini, j] = np.nan
        adj.iloc[:ini, j] = np.nan
    close.iloc[3000, 0] *= 3
    adj.iloc[3000, 0] *= 3
    close, adj, _ = validar(close, adj)
    P, D, rets = mensualizar(close, adj)
    return P, D, rets, pd.Series(0.01 / 12, index=P.index)
