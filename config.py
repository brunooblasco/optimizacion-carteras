"""Parámetros del estudio. Todo lo configurable está aquí."""
from dataclasses import dataclass, field

# Universo principal: 8 clases de activo bien distintas (el caso de un inversor real).
TICKERS_CLASES = {
    "IWDA.AS": "RV mundo desarrollado",
    "IS3N.DE": "RV emergentes",
    "EXSA.DE": "RV Europa (STOXX 600)",
    "IEAG.AS": "Bonos euro agregados",
    "IBGS.AS": "Deuda pública euro 1-3 años",
    "IBGL.AS": "Deuda pública euro 15-30 años",
    "4GLD.DE": "Oro (Xetra-Gold)",
    "IPRP.AS": "Inmobiliario Europa",
}

# Universo amplio: 53 ETFs UCITS en euros. Cada activo entra cuando tiene historia suficiente;
# los que no descarguen datos se descartan solos. Comprueba los tickers dudosos en justETF.
TICKERS_AMPLIO = {
    # --- Renta variable por regiones ---
    "EUNL.DE": "RV mundo desarrollado",
    "SXR8.DE": "RV S&P 500",
    "SXRV.DE": "RV Nasdaq 100",
    "IS3N.DE": "RV emergentes",
    "EXSA.DE": "RV Europa (STOXX 600)",
    "SXRT.DE": "RV Euro Stoxx 50",
    "SXR7.DE": "RV zona euro (MSCI EMU)",
    "EXS1.DE": "RV Alemania (DAX)",
    "XDJP.DE": "RV Japón (Nikkei 225)",
    "SXR1.DE": "RV Pacífico ex-Japón",
    "IUSN.DE": "RV mundo small caps",
    "EXSE.DE": "RV Europa small caps",
    # --- Factores ---
    "IS3Q.DE": "Factor calidad mundo",
    "IS3S.DE": "Factor value mundo",
    "IS3R.DE": "Factor momentum mundo",
    "XDEB.DE": "Factor mínima volatilidad mundo",
    "ZPRV.DE": "Factor small value EE. UU.",
    "ZPRX.DE": "Factor small value Europa",
    "SPYD.DE": "Dividendo EE. UU. (aristócratas)",
    "TDIV.AS": "Dividendo mundo desarrollado",
    # --- Sectores europeos (STOXX 600) ---
    "EXV1.DE": "Sector bancos Europa",
    "EXV2.DE": "Sector telecos Europa",
    "EXV3.DE": "Sector tecnología Europa",
    "EXV4.DE": "Sector salud Europa",
    "EXV5.DE": "Sector automóvil Europa",
    "EXV6.DE": "Sector materias primas Europa",
    "EXV7.DE": "Sector química Europa",
    "EXV8.DE": "Sector construcción Europa",
    "EXV9.DE": "Sector viajes y ocio Europa",
    "EXH1.DE": "Sector petróleo y gas Europa",
    "EXH2.DE": "Sector servicios financieros Europa",
    "EXH3.DE": "Sector alimentación Europa",
    "EXH4.DE": "Sector industria Europa",
    "EXH5.DE": "Sector seguros Europa",
    "EXH7.DE": "Sector consumo básico Europa",
    "EXH8.DE": "Sector distribución Europa",
    "EXH9.DE": "Sector utilities Europa",
    # --- Temáticos y sectores globales ---
    "QDVE.DE": "Sector tecnología EE. UU.",
    "IQQH.DE": "Energía limpia global",
    "2B76.DE": "Automatización y robótica",
    # --- Renta fija ---
    "XEON.DE": "Monetario euro (€STR)",
    "IBGS.AS": "Deuda pública euro 1-3 años",
    "EUNH.DE": "Deuda pública euro",
    "IBGL.AS": "Deuda pública euro 15-30 años",
    "IBCI.DE": "Deuda euro ligada a inflación",
    "IEAG.AS": "Bonos euro agregados",
    "EUN5.DE": "Bonos corporativos euro",
    "EUNW.DE": "Bonos high yield euro",
    "EUNA.DE": "Bonos globales agregados",
    # --- Materias primas e inmobiliario ---
    "4GLD.DE": "Oro (Xetra-Gold)",
    "EXXY.DE": "Materias primas diversificadas",
    "IPRP.AS": "Inmobiliario Europa",
    "IQQ6.DE": "Inmobiliario mundo desarrollado",
}

# Universo histórico largo: fondos indexados de Vanguard (cotizan en USD, se convierten a EUR
# con el tipo de cambio diario del BCE) y oro. No se pueden comprar desde España: sirven como
# aproximación de los índices para tener historia desde 1999 (crisis de 2000-2002 y 2008).
TICKERS_LARGO = {
    "VFINX": "RV EE. UU. (S&P 500)",
    "NAESX": "RV EE. UU. small caps",
    "VEURX": "RV Europa",
    "VPACX": "RV Pacífico",
    "VEIEX": "RV emergentes",
    "VGSIX": "Inmobiliario EE. UU. (REIT)",
    "VBMFX": "Bonos EE. UU. agregados",
    "VFITX": "Tesoro EE. UU. medio plazo",
    "VUSTX": "Tesoro EE. UU. largo plazo",
    "VWEHX": "Bonos high yield EE. UU.",
    "VIPSX": "Bonos ligados a inflación EE. UU.",
    "GC=F": "Oro (futuro)",
}

UNIVERSOS = {"clases": TICKERS_CLASES, "amplio": TICKERS_AMPLIO, "largo": TICKERS_LARGO}
EN_DOLARES = set(TICKERS_LARGO)          # se convierten a euros

# Cartera 60/40 de referencia en cada universo (se renormaliza si falta algún activo)
CARTERA_6040 = {
    "clases": {"IWDA.AS": 0.6, "IEAG.AS": 0.4},
    "amplio": {"EUNL.DE": 0.6, "IEAG.AS": 0.4},
    "largo": {"VFINX": 0.36, "VEURX": 0.12, "VPACX": 0.06, "VEIEX": 0.06, "VBMFX": 0.4},
}

INICIO, FIN = "2004-01-01", None

# Tipo sin riesgo: facilidad de depósito del BCE (serie real). Respaldo si falla la descarga.
URL_BCE_FX = "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A?format=csvdata"
CARPETA_CACHE = "datos_cache"
URL_BCE = "https://data-api.ecb.europa.eu/service/data/FM/B.U2.EUR.4F.KR.DFR.LEV?format=csvdata"
RF_ANUAL_RESPALDO = 0.024


@dataclass
class Config:
    # --- Backtest ---
    capital: float = 10_000.0      # € iniciales (importa por comisiones mínimas y tramos del IRPF)
    ventana: int = 36              # meses de historia para estimar
    rebalanceo: int = 3            # rebalancear cada N meses
    w_max: float = 0.40            # peso máximo por activo (Markowitz, Ledoit-Wolf, mín. varianza)
    min_activos: int = 10          # el backtest empieza cuando hay al menos estos activos con historia
    umbral_operacion: float = 0.005  # no se ajustan posiciones por menos del 0,5 % de la cartera

    # --- Costes (MyInvestor; Trade Republic: comision_pct=0, comision_min=1) ---
    comision_pct: float = 0.0012
    comision_min: float = 1.0
    spread_pct: float = 0.001      # horquilla completa; cada operación paga la mitad

    # --- Fiscalidad (IRPF 2026, territorio común) ---
    aplicar_impuestos: bool = True
    tramos_ahorro: tuple = ((6_000, 0.19), (50_000, 0.21), (200_000, 0.23),
                            (300_000, 0.27), (float("inf"), 0.30))
    años_compensar: int = 4        # arrastre de saldos negativos
    limite_cruzado: float = 0.25   # compensación entre ganancias patrimoniales y rendimientos (art. 49 LIRPF)
    retencion: float = 0.19        # retención sobre dividendos e intereses (a cuenta del IRPF)
    meses_antiaplicacion: int = 2  # regla de recompra de valores cotizados (art. 33.5.f LIRPF)

    # --- Vehículo (fondos frente a ETFs) ---
    traspasos: bool = False        # fondos: los rebalanceos son traspasos y no tributan hasta el reembolso final
    coste_anual: float = 0.0       # coste anual extra sobre el valor (gestión del roboadvisor, custodia…)
    umbral_desviacion: float = 0.0 # solo rebalancea si algún peso se desvía más de esto (0 = siempre)

    # --- Estrategias ---
    momentum_meses: int = 12
    momentum_top: int = 5
    cartera_6040: dict = field(default_factory=dict)

    # --- Estadística ---
    bootstrap_n: int = 5000
    bloque_meses: int = 6
    ventanas_test: tuple = (24, 36, 60)
    rebalanceos_test: tuple = (1, 3, 12)
    n_jobs: int = -1               # procesos en paralelo (-1 = todos los núcleos)
