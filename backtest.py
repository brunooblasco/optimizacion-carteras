"""Motor de backtest walk-forward con participaciones, lotes fiscales y caja.

Cronología de cada mes t (fin de mes):
  1. Se cobran los dividendos del mes (netos de retención) y los intereses de la caja.
  2. Febrero: se liquida el IRPF del año anterior (ya ha pasado la ventana de 2 meses de la
     regla antiaplicación). Junio: se paga (o se cobra la devolución).
  3. Se valora la cartera.
  4. Si toca, se rebalancea al cierre con la información disponible hasta ese cierre.
Al final se vende todo y se liquidan los años pendientes para obtener el valor neto."""
import numpy as np
import pandas as pd

from fiscal import Fiscalidad


def primer_mes(rets, ventana, minimo):
    completos = rets.notna().rolling(ventana).sum() == ventana
    ok = completos.sum(axis=1).values >= minimo
    if not ok.any():
        raise ValueError("Ningún mes tiene suficientes activos con historia completa.")
    return max(ventana - 1, int(np.argmax(ok)))


class Cartera:
    def __init__(self, cfg, n):
        self.cfg = cfg
        self.acc = np.zeros(n)
        self.caja = cfg.capital
        self.fis = Fiscalidad(cfg, n)
        self.costes = 0.0

    def _comision(self, importe):
        return max(self.cfg.comision_pct * importe, self.cfg.comision_min)

    def vender(self, i, acciones, precio, t, año):
        acciones = min(acciones, self.acc[i])
        if acciones <= 1e-12:
            return
        bruto = acciones * precio * (1 - self.cfg.spread_pct / 2)
        com = self._comision(bruto)
        self.costes += com + acciones * precio * self.cfg.spread_pct / 2
        self.caja += bruto - com
        self.acc[i] -= acciones
        if not self.cfg.traspasos:
            self.fis.vender(i, t, año, acciones, bruto - com)

    def comprar(self, i, importe, precio, t):
        if importe <= 0:
            return
        com = self._comision(importe)
        acciones = importe / (precio * (1 + self.cfg.spread_pct / 2))
        self.costes += com + acciones * precio * self.cfg.spread_pct / 2
        self.caja -= importe + com
        self.acc[i] += acciones
        if not self.cfg.traspasos:
            self.fis.comprar(i, t, acciones, importe + com)

    def valor(self, precios):
        return self.acc @ precios + self.caja


def backtest(P, D, rets, rf, estrategia, cfg, ventana=None, rebalanceo=None):
    ventana = ventana or cfg.ventana
    rebalanceo = rebalanceo or cfg.rebalanceo
    n, T = P.shape[1], len(P)
    Pv, Dv, rfv = np.nan_to_num(P.values), D.values, rf.reindex(P.index).values
    fechas = P.index
    t0 = primer_mes(rets, ventana, min(cfg.min_activos, n))
    c = Cartera(cfg, n)
    impuesto_a_pagar, impuestos, valores, rotacion, pesos = 0.0, 0.0, [], [], []

    def pagar(importe, t, año):
        nonlocal impuestos
        impuestos += importe
        c.caja -= importe
        if c.caja < 0:                       # falta liquidez: se vende a prorrata (y tributa)
            valor_pos = c.acc * Pv[t]
            necesario = -c.caja * 1.01 + cfg.comision_min * (valor_pos > 0).sum()
            for i in np.where(valor_pos > 0)[0]:
                c.vender(i, c.acc[i] * min(1, necesario / valor_pos.sum()), Pv[t, i], t, año)

    for t in range(t0, T):
        fecha, año = fechas[t], fechas[t].year
        if t > t0:
            dividendos = c.acc @ Dv[t]
            interes = c.caja * max(rfv[t], 0) if c.caja > 0 else 0.0           # caja remunerada
            for bruto in (dividendos, interes):
                tributa = cfg.aplicar_impuestos and not cfg.traspasos   # fondos de acumulación: no reparten
                c.caja += c.fis.rendimiento(año, bruto) if tributa else bruto
            if cfg.coste_anual:
                c.costes += (c.acc @ Pv[t]) * cfg.coste_anual / 12
                c.acc *= 1 - cfg.coste_anual / 12
        c.fis.caducar_pendientes(t)
        if cfg.aplicar_impuestos:
            if fecha.month == 2:
                impuesto_a_pagar += c.fis.cerrar_año(año - 1)
            if fecha.month == 6 and impuesto_a_pagar != 0:
                pagar(impuesto_a_pagar, t, año)
                impuesto_a_pagar = 0.0
        V = c.valor(Pv[t])
        valores.append(V)

        if (t - t0) % rebalanceo == 0:
            hist = rets.iloc[t - ventana + 1:t + 1]
            disp = hist.notna().all().values & (Pv[t] > 0)
            w = np.zeros(n)
            w[disp] = estrategia(hist.loc[:, disp], np.nanmean(rfv[t - ventana + 1:t + 1]), cfg)
            pesos.append(w)
            if cfg.umbral_desviacion and t > t0 and np.abs(w - c.acc * Pv[t] / V).max() < cfg.umbral_desviacion:
                continue                                  # dentro de la banda: no se rebalancea
            delta = w * V - c.acc * Pv[t]
            delta[np.abs(delta) < cfg.umbral_operacion * V] = 0
            for i in np.where(delta < 0)[0]:
                c.vender(i, -delta[i] / Pv[t, i], Pv[t, i], t, año)
            compras = np.clip(delta, 0, None)
            if compras.sum() > 0:
                coste = sum(compras[i] + c._comision(compras[i]) for i in np.where(compras > 0)[0])
                f = min(1.0, c.caja / coste) if coste > 0 else 0
                for i in np.where(compras > 0)[0]:
                    c.comprar(i, compras[i] * f, Pv[t, i], t)
            rotacion.append(np.abs(delta).sum() / V)

    # Liquidación final: vender todo y cerrar los años abiertos
    for i in np.where(c.acc > 0)[0]:
        c.vender(i, c.acc[i], Pv[T - 1, i], T - 1, fechas[T - 1].year)
    if cfg.aplicar_impuestos and cfg.traspasos:          # reembolso final: tributa todo lo ganado
        from fiscal import irpf_ahorro
        impuesto_a_pagar += irpf_ahorro(max(c.caja - cfg.capital, 0), cfg.tramos_ahorro)
    elif cfg.aplicar_impuestos:
        for año in c.fis.años_abiertos():
            impuesto_a_pagar += c.fis.cerrar_año(año)
    neto = c.caja - impuesto_a_pagar

    serie = pd.Series(valores, index=fechas[t0:])
    r = serie.pct_change().iloc[1:]
    extra = {"Valor final (€)": serie.iloc[-1], "Neto tras vender (€)": neto,
             "Costes (€)": c.costes, "Impuestos (€)": impuestos + impuesto_a_pagar,
             "Pérdidas bloqueadas 2 meses (€)": c.fis.diferido_total,
             "Rotación media": float(np.mean(rotacion))}
    return r, extra, np.mean(pesos, axis=0)
