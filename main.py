"""¿La cartera "óptima" gana a repartir a partes iguales?

Uso:
    py -3.14 main.py                 # universo de 8 clases de activo
    py -3.14 main.py amplio          # 53 ETFs
    py -3.14 main.py largo           # fondos indexados desde 1999 (en euros)
    py -3.14 main.py --refrescar     # vuelve a descargar los datos (si no, usa la caché)
    py -3.14 main.py --rapido        # sin robustez, DSR ni sensibilidad
    py -3.14 main.py --ejemplo       # datos inventados, sin conexión
    py -3.14 -m pytest               # tests
    py -3.14 -m streamlit run app.py # interfaz web
"""
import argparse

from analisis import estudio_completo
from config import Config, UNIVERSOS, INICIO, FIN, EN_DOLARES, CARTERA_6040
from datos import cargar_precios, cargar_tipo_sin_riesgo, datos_ejemplo
from informes import imprimir, html, guardar_png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("universo", nargs="?", default="clases", choices=list(UNIVERSOS))
    ap.add_argument("--refrescar", action="store_true")
    ap.add_argument("--rapido", action="store_true")
    ap.add_argument("--ejemplo", action="store_true")
    a = ap.parse_args()
    tickers = UNIVERSOS[a.universo]
    if a.ejemplo:
        P, D, rets, rf = datos_ejemplo(tickers)
    else:
        P, D, rets = cargar_precios(list(tickers), INICIO, FIN, EN_DOLARES, cache=a.universo,
                                    refrescar=a.refrescar)
        rf = cargar_tipo_sin_riesgo(P.index)
    cfg = Config(cartera_6040=CARTERA_6040[a.universo])
    res = estudio_completo(P, D, rets, rf, cfg, tickers, robusto=not a.rapido)
    imprimir(res, a.universo, P.shape[1], cfg)
    guardar_png(res, cfg, f"curvas_{a.universo}.png")
    html(res, a.universo, P.shape[1], cfg, f"informe_{a.universo}.html")


if __name__ == "__main__":
    main()
