import pytest
from config import Config
from fiscal import Fiscalidad, irpf_ahorro

CFG = Config()


def test_tramos_irpf():
    assert irpf_ahorro(10_000, CFG.tramos_ahorro) == pytest.approx(6000 * .19 + 4000 * .21)
    assert irpf_ahorro(60_000, CFG.tramos_ahorro) == pytest.approx(1140 + 44000 * .21 + 10000 * .23)
    assert irpf_ahorro(-5, CFG.tramos_ahorro) == 0


def test_fifo_vende_primero_lo_mas_antiguo():
    f = Fiscalidad(CFG, 1)
    f.comprar(0, 0, 10, 100)          # 10 a 10 €
    f.comprar(0, 10, 10, 200)         # 10 a 20 €
    r = f.vender(0, 20, 2020, 15, 15 * 25)
    assert r == pytest.approx(10 * 15 + 5 * 5)     # con coste medio saldría 150
    assert f.acciones(0) == pytest.approx(5)
    assert f.lotes[0][0].coste_unit == pytest.approx(20)


def test_antiaplicacion_recompra_posterior_y_liberacion():
    f = Fiscalidad(CFG, 1)
    f.comprar(0, 0, 10, 200)
    f.vender(0, 5, 2020, 10, 150)     # pérdida de 50
    f.comprar(0, 6, 10, 160)          # recompra al mes siguiente: pérdida bloqueada
    assert f.gp[2020] == pytest.approx(0)
    assert f.diferido_total == pytest.approx(50)
    f.vender(0, 20, 2021, 10, 180)    # +20 de la venta, -50 liberados
    assert f.gp[2021] == pytest.approx(-30)


def test_antiaplicacion_compra_anterior():
    f = Fiscalidad(CFG, 1)
    f.comprar(0, 0, 10, 200)
    f.comprar(0, 9, 10, 150)          # compra 1 mes antes de la venta
    f.vender(0, 10, 2020, 10, 150)    # vende (FIFO) las de 20 € con pérdida de 50
    assert f.gp[2020] == pytest.approx(0)
    assert f.lotes[0][0].perdida_diferida == pytest.approx(-50)


def test_sin_bloqueo_fuera_de_plazo():
    f = Fiscalidad(CFG, 1)
    f.comprar(0, 0, 10, 200)
    f.vender(0, 5, 2020, 10, 150)
    f.caducar_pendientes(8)
    f.comprar(0, 8, 10, 160)          # 3 meses después: la pérdida cuenta
    assert f.gp[2020] == pytest.approx(-50)


def test_bloqueo_parcial():
    f = Fiscalidad(CFG, 1)
    f.comprar(0, 0, 10, 200)
    f.vender(0, 5, 2020, 10, 150)     # -5 €/participación
    f.comprar(0, 6, 4, 60)            # solo recompra 4
    assert f.gp[2020] == pytest.approx(-30)


def test_compensacion_25_por_ciento_y_retenciones():
    f = Fiscalidad(CFG, 1)
    f.gp[2020] = -1000
    f.rendimiento(2020, 2000)         # dividendos: retiene 380
    cuota = f.cerrar_año(2020)
    assert cuota == pytest.approx(irpf_ahorro(1500, CFG.tramos_ahorro) - 380)
    assert f.arrastre == [[2020, pytest.approx(500)]]


def test_arrastre_compensa_y_caduca_a_los_4_años():
    f = Fiscalidad(CFG, 1)
    f.gp[2020] = -300
    f.cerrar_año(2020)
    f.gp[2021] = 1000
    assert f.cerrar_año(2021) == pytest.approx(irpf_ahorro(700, CFG.tramos_ahorro))

    g = Fiscalidad(CFG, 1)
    g.gp[2020] = -300
    g.cerrar_año(2020)
    g.gp[2025] = 1000                 # han pasado 5 años: ya no se puede compensar
    assert g.cerrar_año(2025) == pytest.approx(irpf_ahorro(1000, CFG.tramos_ahorro))
