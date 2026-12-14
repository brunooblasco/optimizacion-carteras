"""Salida del estudio: consola e informe HTML autocontenido."""
import base64
import io
from datetime import datetime

import pandas as pd

PCT = ["CAGR", "Volatilidad", "Max drawdown", "CAGR neto tras vender", "Rotación media"]
EUR = ["Valor final (€)", "Neto tras vender (€)", "Costes (€)", "Impuestos (€)",
       "Pérdidas bloqueadas 2 meses (€)"]


def _fmt_tabla(t):
    t = t.copy().astype(object)
    for c in t.columns:
        if c in PCT:
            t[c] = [f"{v:.1%}" for v in t[c]]
        elif c in EUR:
            t[c] = [f"{v:,.0f}".replace(",", ".") for v in t[c]]
        elif c == "Sharpe":
            t[c] = [f"{v:.2f}" for v in t[c]]
    return t


def _fmt_robustez(tabla, signif):
    t = tabla.copy().astype(object)
    for c in signif.columns:
        t[c] = [f"{v:.2f}{'*' if s else ''}" for v, s in zip(tabla[c], signif[c])]
    return t


def _fmt_contrastes(c):
    c = c.copy()
    for col in ["Dif. Sharpe", "Correlación"]:
        c[col] = c[col].map("{:+.2f}".format if col == "Dif. Sharpe" else "{:.2f}".format)
    for col in ["p", "p Holm"]:
        c[col] = c[col].map("{:.3f}".format)
    return c


def _pesos_top(pesos, n=15):
    top = pesos.drop(columns="Igual").max(axis=1).nlargest(n).index
    return pesos.loc[top].sort_values("Markowitz", ascending=False).round(1)


def imprimir(res, universo, n_activos, cfg):
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", None)
    idx = res["series"]["Igual"].index
    print(f"\n=== UNIVERSO: {universo} ({n_activos} activos) ===")
    print(f"\n=== ESCENARIO BASE (ventana {cfg.ventana} m, rebalanceo cada {cfg.rebalanceo} m, "
          f"{idx[0]:%Y-%m} a {idx[-1]:%Y-%m}) ===")
    print(_fmt_tabla(res["tabla"]).to_string())
    print("\n=== PESOS MEDIOS (%) — los 15 activos con más peso en alguna estrategia ===")
    print(_pesos_top(res["pesos"]).to_string())
    print("\n=== CONTRASTES DE SHARPE (bootstrap por bloques; p ajustado por Holm) ===")
    print(_fmt_contrastes(res["contrastes"]).to_string(index=False))
    print("\n=== SHARPE POR MITADES DEL PERIODO ===")
    print(res["mitades"].round(2).to_string())
    if "robustez" in res:
        print("\n=== ROBUSTEZ: Sharpe según ventana y rebalanceo (* = distinto del reparto igual tras Holm) ===")
        print(_fmt_robustez(res["robustez"], res["signif"]).to_string(index=False))
        print("\n=== DEFLATED SHARPE RATIO (¿sobrevive el Sharpe a haber probado tantas configuraciones?) ===")
        print(res["dsr"].round(3).to_string())
        print("\n=== SENSIBILIDAD: CAGR neto tras vender todo, según los supuestos ===")
        print(res["sensibilidad"].map("{:.1%}".format).to_string())


# ---------------- Gráficos ----------------
def figuras(res, cfg):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figs = {}
    curvas = pd.DataFrame({k: (1 + v).cumprod() * cfg.capital for k, v in res["series"].items()})

    fig, ax = plt.subplots(figsize=(10, 5))
    curvas.plot(ax=ax, logy=True)
    ax.set_title("Valor de la cartera (€, escala logarítmica)")
    ax.grid(alpha=0.3)
    figs["curvas"] = fig

    fig, ax = plt.subplots(figsize=(10, 4))
    (curvas / curvas.cummax() - 1).plot(ax=ax, linewidth=1)
    ax.set_title("Caída desde máximos")
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.grid(alpha=0.3)
    figs["caidas"] = fig

    fig, ax = plt.subplots(figsize=(10, 6))
    _pesos_top(res["pesos"], 12).drop(columns="Igual").T.plot(kind="barh", stacked=True, ax=ax,
                                                              colormap="tab20")
    ax.set_title("Pesos medios por estrategia (%)")
    ax.legend(fontsize=7, loc="center left", bbox_to_anchor=(1, 0.5))
    fig.tight_layout()
    figs["pesos"] = fig
    return figs


def guardar_png(res, cfg, archivo):
    figs = figuras(res, cfg)
    figs["curvas"].savefig(archivo, dpi=150, bbox_inches="tight")
    print(f"Gráfico guardado en {archivo}")


def _b64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    return base64.b64encode(buf.getvalue()).decode()


CSS = """body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:1100px;margin:40px auto;
padding:0 20px;color:#222}h1{font-size:26px}h2{font-size:19px;margin-top:36px;border-bottom:1px solid #ddd;
padding-bottom:4px}table{border-collapse:collapse;font-size:13px;margin:10px 0}th,td{padding:5px 9px;
border-bottom:1px solid #eee;text-align:right}th{background:#f6f6f6}td:first-child,th:first-child{text-align:left}
img{max-width:100%}.nota{color:#666;font-size:13px}"""


def html(res, universo, n_activos, cfg, archivo):
    figs = figuras(res, cfg)
    idx = res["series"]["Igual"].index
    s = [f"<html><head><meta charset='utf-8'><title>Informe {universo}</title><style>{CSS}</style></head><body>",
         f"<h1>¿La cartera óptima gana a repartir a partes iguales?</h1>",
         f"<p>Universo <b>{universo}</b> ({n_activos} activos) · backtest de {idx[0]:%Y-%m} a {idx[-1]:%Y-%m} · "
         f"ventana {cfg.ventana} meses · rebalanceo cada {cfg.rebalanceo} meses · capital {f"{cfg.capital:,.0f}".replace(",", ".")} € · "
         f"generado el {datetime.now():%d/%m/%Y %H:%M}</p>",
         "<h2>Resultados del escenario base</h2>", _fmt_tabla(res["tabla"]).to_html(),
         f"<img src='data:image/png;base64,{_b64(figs['curvas'])}'>",
         f"<img src='data:image/png;base64,{_b64(figs['caidas'])}'>",
         "<h2>Pesos medios</h2>", f"<img src='data:image/png;base64,{_b64(figs['pesos'])}'>",
         _pesos_top(res["pesos"]).to_html(),
         "<h2>Contrastes de Sharpe</h2><p class='nota'>Bootstrap circular por bloques de "
         f"{cfg.bloque_meses} meses ({cfg.bootstrap_n} remuestreos); p-valores ajustados por Holm.</p>",
         _fmt_contrastes(res["contrastes"]).to_html(index=False),
         "<h2>Sharpe por mitades del periodo</h2>", res["mitades"].round(2).to_html()]
    if "robustez" in res:
        s += ["<h2>Robustez</h2><p class='nota'>Sharpe según ventana de estimación y frecuencia de "
              "rebalanceo. * = diferencia significativa frente al reparto igual tras corregir por Holm.</p>",
              _fmt_robustez(res["robustez"], res["signif"]).to_html(index=False),
              "<h2>Deflated Sharpe Ratio</h2><p class='nota'>Probabilidad de que el Sharpe sea mayor que "
              "cero teniendo en cuenta todas las configuraciones probadas (Bailey y López de Prado, 2014).</p>",
              res["dsr"].round(3).to_html(),
              "<h2>Sensibilidad a los supuestos</h2><p class='nota'>CAGR neto tras vender todo y pagar impuestos.</p>",
              res["sensibilidad"].map("{:.1%}".format).to_html()]
    s.append("<p class='nota'>Proyecto educativo. No es una recomendación de inversión.</p></body></html>")
    with open(archivo, "w", encoding="utf-8") as f:
        f.write("\n".join(s))
    print(f"Informe guardado en {archivo}")
