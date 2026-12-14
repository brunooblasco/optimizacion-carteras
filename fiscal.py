"""Motor fiscal del IRPF para un residente en España que invierte en ETFs cotizados.

- Coste de adquisición y valor de transmisión incluyen comisiones y horquilla.
- FIFO: se venden primero las participaciones compradas primero (art. 37.2 LIRPF).
- Regla antiaplicación: una pérdida no se computa si se compran valores homogéneos en los
  2 meses anteriores o posteriores; se imputa al vender esos valores (art. 33.5.f LIRPF).
- Base del ahorro: ganancias/pérdidas patrimoniales (GP) y rendimientos del capital
  mobiliario (RCM: dividendos e intereses), con compensación cruzada del 25 % y arrastre
  de saldos negativos durante 4 años (art. 49 LIRPF).
- Retención del 19 % sobre dividendos e intereses, a cuenta de la cuota anual.
"""
from collections import defaultdict
from dataclasses import dataclass

EPS = 1e-10


def irpf_ahorro(base, tramos):
    cuota, desde = 0.0, 0.0
    for hasta, tipo in tramos:
        if base <= desde:
            break
        cuota += (min(base, hasta) - desde) * tipo
        desde = hasta
    return cuota


@dataclass
class Lote:
    mes: int                    # índice del mes de compra
    acciones: float
    coste_unit: float           # € por participación (incluye comisión y horquilla)
    perdida_diferida: float = 0.0   # € (≤ 0) bloqueada por antiaplicación, se imputa al vender el lote
    bloqueo_libre: float = 0.0      # participaciones que aún pueden bloquear una pérdida


class Fiscalidad:
    def __init__(self, cfg, n_activos):
        self.cfg = cfg
        self.lotes = [[] for _ in range(n_activos)]
        self.gp = defaultdict(float)
        self.rcm = defaultdict(float)
        self.retenido = defaultdict(float)
        self.arrastre = []          # [año de origen, importe > 0]
        self.pendientes = []        # pérdidas que aún pueden quedar bloqueadas por recompras futuras
        self.diferido_total = 0.0   # métrica: pérdidas bloqueadas por la regla de los 2 meses

    def acciones(self, i):
        return sum(l.acciones for l in self.lotes[i])

    # ---------- Operaciones ----------
    def _diferir(self, año, perdida, lote):
        """Saca 'perdida' (≤ 0) del año y la ata al lote recomprado."""
        self.gp[año] -= perdida
        lote.perdida_diferida += perdida
        self.diferido_total -= perdida

    def comprar(self, i, mes, acciones, coste_total):
        lote = Lote(mes, acciones, coste_total / acciones, bloqueo_libre=acciones)
        self.lotes[i].append(lote)
        M = self.cfg.meses_antiaplicacion
        for p in self.pendientes:   # pérdidas de ventas de los 2 meses anteriores
            if p["activo"] == i and 0 < mes - p["mes"] <= M and lote.bloqueo_libre > EPS:
                k = min(p["acciones"], lote.bloqueo_libre)
                self._diferir(p["año"], p["perdida_unit"] * k, lote)
                p["acciones"] -= k
                lote.bloqueo_libre -= k
        self.pendientes = [p for p in self.pendientes if p["acciones"] > EPS]
        return lote

    def vender(self, i, mes, año, acciones, ingreso_neto):
        """Vende por FIFO. Devuelve el resultado imputado al año (incluye pérdidas liberadas)."""
        precio_unit = ingreso_neto / acciones
        resto, resultado, liberado = acciones, 0.0, 0.0
        while resto > EPS and self.lotes[i]:
            l = self.lotes[i][0]
            k = min(resto, l.acciones)
            frac = k / l.acciones
            resultado += k * (precio_unit - l.coste_unit)
            liberado += l.perdida_diferida * frac
            l.perdida_diferida *= 1 - frac
            l.bloqueo_libre *= 1 - frac
            l.acciones -= k
            resto -= k
            if l.acciones <= EPS:
                self.lotes[i].pop(0)
        self.gp[año] += resultado + liberado

        if resultado < 0:
            perdida_unit, pend = resultado / acciones, acciones
            M = self.cfg.meses_antiaplicacion
            for l in self.lotes[i]:   # compras de los 2 meses anteriores que siguen en cartera
                if 0 < mes - l.mes <= M and l.bloqueo_libre > EPS and pend > EPS:
                    k = min(pend, l.bloqueo_libre)
                    self._diferir(año, perdida_unit * k, l)
                    l.bloqueo_libre -= k
                    pend -= k
            if pend > EPS:
                self.pendientes.append({"activo": i, "mes": mes, "año": año,
                                        "acciones": pend, "perdida_unit": perdida_unit})
        return resultado + liberado

    def caducar_pendientes(self, mes):
        M = self.cfg.meses_antiaplicacion
        self.pendientes = [p for p in self.pendientes if mes - p["mes"] <= M]

    def rendimiento(self, año, bruto):
        """Dividendo o interés: suma al RCM, retiene y devuelve el neto cobrado."""
        if bruto <= 0:
            return 0.0
        self.rcm[año] += bruto
        self.retenido[año] += bruto * self.cfg.retencion
        return bruto * (1 - self.cfg.retencion)

    # ---------- Liquidación anual ----------
    def cerrar_año(self, año):
        """Cuota diferencial del año (positivo = a pagar, negativo = devolución)."""
        cfg = self.cfg
        gp, rcm = self.gp.pop(año, 0.0), self.rcm.pop(año, 0.0)
        retenido = self.retenido.pop(año, 0.0)
        self.arrastre = [p for p in self.arrastre if año - p[0] <= cfg.años_compensar]
        capacidad = cfg.limite_cruzado * rcm
        nueva = 0.0
        if gp < 0:
            uso = min(-gp, capacidad)
            rcm -= uso
            capacidad -= uso
            nueva, gp = -gp - uso, 0.0
        else:
            for p in self.arrastre:                 # saldos negativos anteriores contra GP del año
                uso = min(p[1], gp)
                p[1] -= uso
                gp -= uso
        for p in self.arrastre:                     # y el resto, hasta el 25 % del RCM
            uso = min(p[1], capacidad)
            p[1] -= uso
            rcm -= uso
            capacidad -= uso
        self.arrastre = [p for p in self.arrastre if p[1] > EPS]
        if nueva > EPS:
            self.arrastre.append([año, nueva])
        return irpf_ahorro(gp + rcm, cfg.tramos_ahorro) - retenido

    def años_abiertos(self):
        return sorted(set(self.gp) | set(self.rcm) | set(self.retenido))
