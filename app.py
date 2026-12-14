"""Interfaz web: py -3.14 -m streamlit run app.py"""
from dataclasses import replace

import pandas as pd
import streamlit as st

from analisis import estudio_completo
from config import Config, UNIVERSOS, INICIO, FIN, EN_DOLARES, CARTERA_6040
from datos import cargar_precios, cargar_tipo_sin_riesgo, datos_ejemplo
from informes import _fmt_tabla, _fmt_contrastes, _fmt_robustez, _pesos_top, figuras

st.set_page_config(page_title="¿La cartera óptima gana?", layout="wide")
st.title("¿La cartera «óptima» gana a repartir a partes iguales?")
st.caption("Backtest walk-forward para un inversor residente en España: ETFs UCITS, comisiones, "
           "horquilla e IRPF del ahorro. Proyecto educativo, no es una recomendación de inversión.")

BROKERS = {"MyInvestor (0,12 %, mín. 1 €)": (0.0012, 1.0), "Trade Republic (1 € fijo)": (0.0, 1.0),
           "Sin comisiones": (0.0, 0.0)}

with st.sidebar:
    st.header("Configuración")
    universo = st.selectbox("Universo", list(UNIVERSOS), format_func={
        "clases": "8 clases de activo", "amplio": "53 ETFs", "largo": "Fondos índice desde 1999"}.get)
    ejemplo = st.checkbox("Usar datos de ejemplo (sin conexión)", value=False)
    broker = st.selectbox("Broker", list(BROKERS))
    capital = st.number_input("Capital inicial (€)", 1_000, 5_000_000, 10_000, step=1_000)
    ventana = st.select_slider("Meses de historia para estimar", [12, 24, 36, 48, 60], value=36)
    rebalanceo = st.select_slider("Rebalancear cada (meses)", [1, 3, 6, 12], value=3)
    w_max = st.slider("Peso máximo por activo", 0.1, 1.0, 0.4, 0.05)
    impuestos = st.checkbox("Aplicar IRPF", value=True)
    completo = st.checkbox("Análisis completo (robustez, DSR, sensibilidad; tarda más)", value=False)
    lanzar = st.button("Ejecutar", type="primary")


@st.cache_data(show_spinner="Descargando datos…")
def datos(universo, ejemplo):
    tickers = UNIVERSOS[universo]
    if ejemplo:
        return datos_ejemplo(tickers)
    P, D, rets = cargar_precios(list(tickers), INICIO, FIN, EN_DOLARES, cache=universo)
    return P, D, rets, cargar_tipo_sin_riesgo(P.index)


if lanzar:
    P, D, rets, rf = datos(universo, ejemplo)
    com_pct, com_min = BROKERS[broker]
    cfg = replace(Config(cartera_6040=CARTERA_6040[universo]), capital=float(capital), ventana=ventana,
                  rebalanceo=rebalanceo, w_max=w_max, aplicar_impuestos=impuestos,
                  comision_pct=com_pct, comision_min=com_min, n_jobs=1)
    with st.spinner("Ejecutando backtests…"):
        st.session_state.res = estudio_completo(P, D, rets, rf, cfg, UNIVERSOS[universo], robusto=completo)
        st.session_state.cfg = cfg

if "res" in st.session_state:
    res, cfg = st.session_state.res, st.session_state.cfg
    t = res["tabla"]
    mejor = t["CAGR neto tras vender"].idxmax()
    c1, c2, c3 = st.columns(3)
    c1.metric("Mayor rentabilidad neta", mejor, f"{t.loc[mejor, 'CAGR neto tras vender']:.1%} anual")
    c2.metric("Mejor Sharpe", t["Sharpe"].idxmax(), f"{t['Sharpe'].max():.2f}")
    sig = res["contrastes"]["Resultado"].str.startswith("SÍ").sum()
    c3.metric("Diferencias significativas (tras Holm)", f"{sig} de {len(res['contrastes'])}")

    figs = figuras(res, cfg)
    tab1, tab2, tab3, tab4 = st.tabs(["Resultados", "Pesos", "Estadística", "Robustez y sensibilidad"])
    with tab1:
        st.dataframe(_fmt_tabla(t), width="stretch")
        st.pyplot(figs["curvas"])
        st.pyplot(figs["caidas"])
    with tab2:
        st.pyplot(figs["pesos"])
        st.dataframe(_pesos_top(res["pesos"]), width="stretch")
    with tab3:
        st.markdown("Contrastes de Sharpe por **bootstrap por bloques**, con p-valores **ajustados por Holm**.")
        st.dataframe(_fmt_contrastes(res["contrastes"]), width="stretch", hide_index=True)
        st.markdown("**Sharpe por mitades del periodo**")
        st.dataframe(res["mitades"].round(2), width="stretch")
    with tab4:
        if "robustez" in res:
            st.markdown("**Sharpe según ventana y rebalanceo** (* = distinto del reparto igual tras Holm)")
            st.dataframe(_fmt_robustez(res["robustez"], res["signif"]), width="stretch", hide_index=True)
            st.markdown("**Deflated Sharpe Ratio**")
            st.dataframe(res["dsr"].round(3), width="stretch")
            st.markdown("**Sensibilidad: CAGR neto tras vender**")
            st.dataframe(res["sensibilidad"].map("{:.1%}".format), width="stretch")
        else:
            st.info("Marca «Análisis completo» en la barra lateral para ver esta sección.")
else:
    st.info("Elige la configuración en la barra lateral y pulsa **Ejecutar**.")
