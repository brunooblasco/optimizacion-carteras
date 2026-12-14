"""Interfaz web: py -3.14 -m streamlit run app.py"""
import os
from dataclasses import replace

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analisis import estudio_completo
from config import Config, UNIVERSOS, INICIO, FIN, EN_DOLARES, CARTERA_6040
from datos import cargar_precios, cargar_tipo_sin_riesgo, datos_ejemplo

st.set_page_config(page_title="¿La cartera óptima gana?", layout="wide", initial_sidebar_state="expanded")

# ---------------- Estilo ----------------
COLORES = {"Igual": "#8A8F98", "60/40": "#B59F7A", "Markowitz": "#1F4E79", "Ledoit-Wolf": "#4A8BC9",
           "Mín. varianza": "#2E7D5B", "Paridad riesgo": "#7DBB9A", "HRP": "#7A5AA6", "Momentum": "#D9822B"}
REFERENCIAS = {"Igual", "60/40"}
TINTA, GRIS, BORDE = "#1B1F24", "#6B7280", "#E7E4DC"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Source+Serif+4:wght@600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, select {{ font-family: 'Inter', sans-serif; }}
.block-container {{ padding-top: 2.2rem; max-width: 1240px; }}
#MainMenu, footer, [data-testid="stDeployButton"], .stAppDeployButton {{ display: none; }}
h1, h2, h3 {{ font-family: 'Source Serif 4', Georgia, serif !important; color: {TINTA}; letter-spacing: -0.01em; }}
.eyebrow {{ text-transform: uppercase; letter-spacing: .12em; font-size: .72rem; color: #1F4E79; font-weight: 600; }}
.titulo {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 2.35rem; font-weight: 700; line-height: 1.15;
          color: {TINTA}; margin: .3rem 0 .4rem 0; }}
.sub {{ color: {GRIS}; font-size: .95rem; margin-bottom: 1.4rem; }}
.veredicto {{ background: #FFFFFF; border: 1px solid {BORDE}; border-left: 4px solid #1F4E79; border-radius: 10px;
             padding: 1.05rem 1.3rem; margin: .2rem 0 1.3rem 0; font-size: 1.02rem; line-height: 1.55; color: {TINTA}; }}
.veredicto b {{ color: #1F4E79; }}
.kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 1.6rem; }}
.kpi {{ background: #FFFFFF; border: 1px solid {BORDE}; border-radius: 10px; padding: .95rem 1.1rem; }}
.kpi .k {{ font-size: .74rem; color: {GRIS}; text-transform: uppercase; letter-spacing: .06em; font-weight: 600; }}
.kpi .v {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 1.6rem; font-weight: 700; color: {TINTA}; margin-top: .25rem; }}
.kpi .d {{ font-size: .85rem; color: {GRIS}; margin-top: .1rem; }}
.nota {{ color: {GRIS}; font-size: .85rem; line-height: 1.5; }}
[data-testid="stSidebar"] {{ background: #F2F0EA; border-right: 1px solid {BORDE}; }}
[data-testid="stSidebar"] h4 {{ font-family: 'Inter', sans-serif !important; font-size: .74rem; text-transform: uppercase;
     letter-spacing: .1em; color: {GRIS}; margin: 1.1rem 0 .2rem 0; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid {BORDE}; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 500; padding: 8px 14px; }}
</style>""", unsafe_allow_html=True)


def es(x, fmt):
    """Formato numérico español: coma decimal y punto de miles."""
    return format(x, fmt).replace(",", "X").replace(".", ",").replace("X", ".")


def estilo(fig, alto=420, leyenda=True):
    fig.update_layout(separators=",.", height=alto, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="#FFFFFF", font=dict(family="Inter, sans-serif", size=12, color=TINTA),
                      hoverlabel=dict(font_family="Inter"), showlegend=leyenda,
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None))
    fig.update_xaxes(showgrid=False, linecolor=BORDE)
    fig.update_yaxes(gridcolor="#EFEDE6", zeroline=False, linecolor=BORDE)
    return fig


def linea(nombre):
    return dict(color=COLORES.get(nombre, "#999"), width=2.6 if nombre in ("Markowitz", "Igual") else 1.7,
                dash="dot" if nombre in REFERENCIAS else "solid")


# ---------------- Barra lateral ----------------
NOMBRES_UNIVERSO = {"clases": "8 clases de activo", "amplio": "53 ETFs", "largo": "Fondos índice desde 2007"}
BROKERS = {"MyInvestor · 0,12 %, mín. 1 €": (0.0012, 1.0), "Trade Republic · 1 € fijo": (0.0, 1.0),
           "Sin comisiones": (0.0, 0.0)}

with st.sidebar:
    st.markdown("#### Datos")
    universo = st.selectbox("Universo de inversión", list(UNIVERSOS), format_func=NOMBRES_UNIVERSO.get)
    ejemplo = st.toggle("Datos de ejemplo (sin conexión)", value=os.environ.get("CARTERAS_EJEMPLO") == "1")
    st.markdown("#### Inversor")
    broker = st.selectbox("Broker", list(BROKERS))
    capital = st.number_input("Capital inicial (€)", 1_000, 5_000_000, 10_000, step=1_000)
    impuestos = st.toggle("Aplicar IRPF", value=True)
    st.markdown("#### Estrategias")
    ventana = st.select_slider("Historia para estimar (meses)", [12, 24, 36, 48, 60], value=36)
    rebalanceo = st.select_slider("Rebalancear cada (meses)", [1, 3, 6, 12], value=3)
    w_max = st.slider("Peso máximo por activo", 0.10, 1.0, 0.40, 0.05, format="%.2f")
    st.markdown("#### Análisis")
    completo = st.toggle("Robustez, DSR y sensibilidad", value=False, help="Repite el estudio con 72 configuraciones. Tarda más.")
    lanzar = st.button("Actualizar resultados", type="primary", width="stretch")


@st.cache_data(show_spinner="Descargando datos de mercado…")
def datos(universo, ejemplo):
    tickers = UNIVERSOS[universo]
    if ejemplo:
        return datos_ejemplo(tickers)
    P, D, rets = cargar_precios(list(tickers), INICIO, FIN, EN_DOLARES, cache=universo)
    return P, D, rets, cargar_tipo_sin_riesgo(P.index)


@st.cache_data(show_spinner="Simulando las estrategias…")
def estudio(universo, ejemplo, com_pct, com_min, capital, ventana, rebalanceo, w_max, impuestos, completo):
    P, D, rets, rf = datos(universo, ejemplo)
    cfg = replace(Config(cartera_6040=CARTERA_6040[universo]), capital=float(capital), ventana=ventana,
                  rebalanceo=rebalanceo, w_max=w_max, aplicar_impuestos=impuestos,
                  comision_pct=com_pct, comision_min=com_min, n_jobs=1)
    return estudio_completo(P, D, rets, rf, cfg, UNIVERSOS[universo], robusto=completo), rf, P.shape[1]


params = (universo, ejemplo, *BROKERS[broker], capital, ventana, rebalanceo, w_max, impuestos, completo)
if lanzar or "params" not in st.session_state:
    st.session_state.params = params
try:
    res, rf, n_activos = estudio(*st.session_state.params)
except SystemExit as e:
    st.error(f"{e} Prueba con «Datos de ejemplo».")
    st.stop()
if params != st.session_state.params:
    st.sidebar.caption("Has cambiado la configuración: pulsa «Actualizar resultados».")

t, series, c = res["tabla"], res["series"], res["contrastes"]
idx = series["Igual"].index

# ---------------- Cabecera ----------------
st.markdown("<div class='eyebrow'>Backtest walk-forward · Inversor residente en España</div>"
            "<div class='titulo'>¿La cartera «óptima» gana a repartir a partes iguales?</div>"
            f"<div class='sub'>{NOMBRES_UNIVERSO[st.session_state.params[0]]} · {n_activos} activos · "
            f"{idx[0]:%m/%Y} – {idx[-1]:%m/%Y} · tras comisiones, horquilla e IRPF</div>", unsafe_allow_html=True)

neta = t["CAGR neto tras vender"]
mejor_neta, mejor_sh, menor_dd = neta.idxmax(), t["Sharpe"].idxmax(), t["Max drawdown"].idxmax()
sig = c[c["Resultado"].str.startswith("SÍ")]
if sig.empty:
    frase = ("<b>Ninguna estrategia bate de forma estadísticamente significativa</b> al reparto igual ni a la "
             f"cartera 60/40 en este escenario ({len(c)} contrastes, corregidos por comparaciones múltiples).")
else:
    lista = "; ".join(f"{r.Estrategia} {'gana' if r['Dif. Sharpe'] > 0 else 'pierde'} frente a {r['Frente a']}"
                      for _, r in sig.iterrows())
    frase = f"<b>Diferencias significativas:</b> {lista}."
frase += (f" La mayor rentabilidad neta es la de <b>{mejor_neta}</b> ({es(neta[mejor_neta], '.1%')} anual) y la mejor "
          f"relación rentabilidad-riesgo, la de <b>{mejor_sh}</b> (Sharpe {es(t.loc[mejor_sh, 'Sharpe'], '.2f')}).")
st.markdown(f"<div class='veredicto'>{frase}</div>", unsafe_allow_html=True)


def kpi(k, v, d):
    return f"<div class='kpi'><div class='k'>{k}</div><div class='v'>{v}</div><div class='d'>{d}</div></div>"


st.markdown("<div class='kpis'>"
            + kpi("Mayor rentabilidad neta", es(neta[mejor_neta], ".1%"), mejor_neta)
            + kpi("Mejor Sharpe", es(t.loc[mejor_sh, "Sharpe"], ".2f"), mejor_sh)
            + kpi("Menor caída máxima", es(t.loc[menor_dd, "Max drawdown"], ".1%"), menor_dd)
            + kpi("Diferencias significativas", f"{len(sig)} de {len(c)}", "tras corregir por Holm")
            + "</div>", unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Rentabilidad", "Riesgo", "Composición", "Estadística", "Robustez"])

# ---------------- Rentabilidad ----------------
with tab1:
    cap = st.session_state.params[4]
    fig = go.Figure()
    for n, r in series.items():
        v = (1 + r).cumprod() * cap
        fig.add_trace(go.Scatter(x=v.index, y=v, name=n, line=linea(n),
                                 hovertemplate=f"<b>{n}</b><br>%{{x|%b %Y}}<br>%{{y:,.0f}} €<extra></extra>"))
    fig.update_yaxes(type="log", tickformat=",.0f", ticksuffix=" €")
    st.plotly_chart(estilo(fig, 460), width="stretch")
    st.markdown("<div class='nota'>Escala logarítmica. Valor de la cartera tras costes e impuestos ya pagados. "
                "Las líneas punteadas son las referencias sencillas (reparto igual y 60/40).</div>", unsafe_allow_html=True)

    tabla = pd.DataFrame({
        "Rentab. neta anual": neta * 100, "Rentab. bruta anual": t["CAGR"] * 100,
        "Sharpe": t["Sharpe"], "Volatilidad": t["Volatilidad"] * 100, "Caída máx.": t["Max drawdown"] * 100,
        "Neto final (€)": t["Neto tras vender (€)"], "Costes (€)": t["Costes (€)"],
        "Impuestos (€)": t["Impuestos (€)"], "Rotación": t["Rotación media"] * 100}).astype(float)
    pct = lambda: st.column_config.NumberColumn(format="%.1f %%")
    eur = lambda: st.column_config.NumberColumn(format="%,.0f €")
    st.dataframe(tabla.sort_values("Rentab. neta anual", ascending=False), width="stretch", column_config={
        "Rentab. neta anual": st.column_config.ProgressColumn(format="%.1f %%", min_value=0,
                                                              max_value=float(max(tabla["Rentab. neta anual"].max(), 1))),
        "Rentab. bruta anual": pct(), "Volatilidad": pct(), "Caída máx.": pct(), "Rotación": pct(),
        "Sharpe": st.column_config.NumberColumn(format="%.2f"),
        "Neto final (€)": eur(), "Costes (€)": eur(), "Impuestos (€)": eur()})

# ---------------- Riesgo ----------------
with tab2:
    col1, col2 = st.columns([1, 1.25])
    with col1:
        fig = go.Figure()
        for n in t.index:
            fig.add_trace(go.Scatter(
                x=[t.loc[n, "Volatilidad"]], y=[neta[n]], mode="markers+text", name=n, text=[n],
                textposition="top center", textfont=dict(size=11),
                marker=dict(size=16, color=COLORES[n], line=dict(color="white", width=1.5),
                            symbol="diamond" if n in REFERENCIAS else "circle"),
                hovertemplate=f"<b>{n}</b><br>Volatilidad %{{x:.1%}}<br>Rentab. neta %{{y:.1%}}<extra></extra>"))
        v = t["Volatilidad"]
        fig.update_xaxes(title="Volatilidad anual", tickformat=".0%", range=[v.min() * 0.8, v.max() * 1.12])
        fig.update_yaxes(title="Rentabilidad neta anual", tickformat=".1%")
        st.plotly_chart(estilo(fig, 430, leyenda=False), width="stretch")
        st.markdown("<div class='nota'>Arriba a la izquierda es mejor: más rentabilidad con menos riesgo.</div>",
                    unsafe_allow_html=True)
    with col2:
        fig = go.Figure()
        for n, r in series.items():
            v = (1 + r).cumprod()
            dd = v / v.cummax() - 1
            fig.add_trace(go.Scatter(x=dd.index, y=dd, name=n, line=dict(**linea(n), shape="spline", smoothing=0.3),
                                     hovertemplate=f"<b>{n}</b><br>%{{x|%b %Y}}<br>%{{y:.1%}}<extra></extra>"))
        fig.update_yaxes(tickformat=".0%", title="Caída desde máximos")
        st.plotly_chart(estilo(fig, 430, leyenda=False), width="stretch")

    st.markdown("##### Estabilidad en el tiempo")
    m = res["mitades"]
    fig = go.Figure()
    for i, col in enumerate(m.columns):
        fig.add_trace(go.Bar(x=m.index, y=m[col], name=col, marker_color=["#B8C7D9", "#1F4E79"][i],
                             hovertemplate="%{x}<br>Sharpe %{y:.2f}<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Sharpe")
    st.plotly_chart(estilo(fig, 340), width="stretch")
    st.markdown("<div class='nota'>Sharpe en cada mitad del periodo. Si una estrategia solo destaca en una mitad, "
                "su ventaja depende del periodo, no del método.</div>", unsafe_allow_html=True)

# ---------------- Composición ----------------
with tab3:
    p = res["pesos"]
    top = p.drop(columns="Igual").max(axis=1).nlargest(15).index
    p = p.loc[top].sort_values("Markowitz")
    fig = go.Figure(go.Heatmap(z=p.values, x=p.columns, y=p.index, colorscale=[[0, "#FFFFFF"], [0.15, "#DCE6F0"],
                                                                                [1, "#1F4E79"]],
                               text=np.where(p.values >= 0.5, np.round(p.values, 1).astype(str), ""),
                               texttemplate="%{text}", textfont=dict(size=11), xgap=2, ygap=2,
                               hovertemplate="%{y}<br>%{x}: %{z:.1f} %<extra></extra>", colorbar=dict(title="%")))
    fig.update_xaxes(side="top")
    st.plotly_chart(estilo(fig, max(380, 34 * len(p)), leyenda=False), width="stretch")
    st.markdown("<div class='nota'>Peso medio de cada activo (%) a lo largo del backtest. Se muestran los 15 "
                "activos con más peso en alguna estrategia.</div>", unsafe_allow_html=True)

# ---------------- Estadística ----------------
with tab4:
    st.markdown("¿Las diferencias de Sharpe son reales o casualidad? Contraste por **bootstrap por bloques** "
                "(no supone meses independientes) con p-valores **ajustados por Holm** al hacer muchas comparaciones.")
    cc = c.copy()
    cc["Comparación"] = cc["Estrategia"] + "  vs  " + cc["Frente a"]
    fig = go.Figure(go.Bar(
        x=cc["Dif. Sharpe"], y=cc["Comparación"], orientation="h",
        marker_color=np.where(cc["p Holm"] < 0.05, "#1F4E79", "#C9CED6"),
        customdata=np.c_[cc["p"], cc["p Holm"]],
        hovertemplate="%{y}<br>Diferencia de Sharpe %{x:+.2f}<br>p = %{customdata[0]:.3f} · "
                      "p Holm = %{customdata[1]:.3f}<extra></extra>"))
    fig.add_vline(x=0, line_color=TINTA, line_width=1)
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title="Diferencia de Sharpe anual")
    st.plotly_chart(estilo(fig, 40 + 30 * len(cc), leyenda=False), width="stretch")
    st.markdown("<div class='nota'>Barras azules: diferencia significativa al 5 % tras la corrección. "
                "Barras grises: no se puede descartar que sea casualidad.</div>", unsafe_allow_html=True)
    st.dataframe(c, width="stretch", hide_index=True, column_config={
        "Dif. Sharpe": st.column_config.NumberColumn(format="%+.2f"),
        "p": st.column_config.NumberColumn(format="%.3f"), "p Holm": st.column_config.NumberColumn(format="%.3f"),
        "Correlación": st.column_config.NumberColumn(format="%.2f")})

# ---------------- Robustez ----------------
with tab5:
    if "robustez" not in res:
        st.info("Activa «Robustez, DSR y sensibilidad» en la barra lateral y pulsa «Actualizar resultados».")
    else:
        rob, sg = res["robustez"], res["signif"]
        etiquetas = [f"{v} m · cada {r} m" for v, r in zip(rob["Ventana"], rob["Rebalanceo"])]
        z = rob[list(COLORES)].values.astype(float)
        texto = [[f"{z[i, j]:.2f}{'*' if sg.iloc[i, j] else ''}" for j in range(z.shape[1])] for i in range(len(z))]
        st.markdown("##### Sharpe según ventana de estimación y frecuencia de rebalanceo")
        fig = go.Figure(go.Heatmap(z=z, x=list(COLORES), y=etiquetas, text=texto, texttemplate="%{text}",
                                   colorscale="RdBu", zmid=float(np.nanmedian(z)), xgap=2, ygap=2,
                                   hovertemplate="%{y}<br>%{x}: Sharpe %{z:.2f}<extra></extra>"))
        fig.update_xaxes(side="top")
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(estilo(fig, 420, leyenda=False), width="stretch")
        st.markdown("<div class='nota'>* = diferencia significativa frente al reparto igual tras corregir por Holm.</div>",
                    unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("##### Deflated Sharpe Ratio")
            d = res["dsr"]["Prob. de Sharpe real (DSR)"].sort_values()
            fig = go.Figure(go.Bar(x=d, y=d.index, orientation="h", marker_color=[COLORES[n] for n in d.index],
                                   hovertemplate="%{y}: %{x:.0%}<extra></extra>"))
            fig.add_vline(x=0.95, line_dash="dot", line_color=GRIS, annotation_text="95 %")
            fig.update_xaxes(range=[0, 1], tickformat=".0%")
            st.plotly_chart(estilo(fig, 340, leyenda=False), width="stretch")
            st.markdown("<div class='nota'>Probabilidad de que el Sharpe sea real teniendo en cuenta todas las "
                        "configuraciones probadas (Bailey y López de Prado, 2014).</div>", unsafe_allow_html=True)
        with col2:
            st.markdown("##### Sensibilidad a los supuestos")
            s = res["sensibilidad"] * 100
            fig = go.Figure(go.Heatmap(z=s.values, x=s.columns, y=s.index, text=np.round(s.values, 1),
                                       texttemplate="%{text}", colorscale=[[0, "#F6E3CF"], [1, "#1F4E79"]],
                                       xgap=2, ygap=2, showscale=False,
                                       hovertemplate="%{y}<br>%{x}: %{z:.1f} % anual<extra></extra>"))
            fig.update_xaxes(side="top")
            fig.update_yaxes(autorange="reversed")
            st.plotly_chart(estilo(fig, 340, leyenda=False), width="stretch")
            st.markdown("<div class='nota'>Rentabilidad neta anual (%) tras vender todo, según broker, capital, "
                        "tope por activo e impuestos.</div>", unsafe_allow_html=True)

st.markdown("<br><div class='nota'>Proyecto educativo de Bruno Blasco · Desarrollado con ayuda de IA (Claude) · "
            "No es una recomendación de inversión.</div>", unsafe_allow_html=True)
