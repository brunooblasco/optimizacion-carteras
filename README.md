# ¿La cartera "óptima" gana a repartir a partes iguales?

Backtest walk-forward de estrategias de asignación de activos para un **inversor particular residente en España**: ETFs UCITS reales, comisiones de broker, horquilla compra-venta, IRPF del ahorro con FIFO, regla de los dos meses y dividendos, y una validación estadística que corrige por comparaciones múltiples y por sobreajuste.

**[Probar la aplicación web](https://optimizacion-carteras.streamlit.app)**: cambia el broker, el capital o la estrategia y mira los resultados al momento.

## Pregunta

Los modelos de optimización de carteras prometen la mejor combinación de rentabilidad y riesgo, pero estiman rentabilidades y covarianzas con datos pasados muy ruidosos. Este proyecto comprueba si esa optimización aporta valor **fuera de la muestra**, **después de costes e impuestos reales** y **con significación estadística**, frente a alternativas sencillas.

## Conclusiones

> **Ninguna estrategia bate de forma estadísticamente demostrable al reparto igual ni a una cartera 60/40, en ninguno de los tres universos, ni siquiera con 20 años de historia.** De los 42 contrastes del escenario base, ninguno es significativo tras corregir por comparaciones múltiples, y tampoco ninguno de los 189 de las pruebas de robustez.

1. **La ventaja de Markowitz depende del periodo.** En los universos de ETFs europeos (2011-2026 y 2017-2026) tiene el mejor Sharpe (0,83), pero casi toda su ventaja llega a partir de 2022, de la mano del oro y de la renta variable mundial. Con 20 años de historia (universo `largo`, 2007-2026), Markowitz y Ledoit-Wolf tienen **el peor Sharpe (0,52) y la peor caída (-29 % y -30 %)**.
2. **Una 60/40 consigue casi lo mismo con mucha menos actividad.** En el universo principal obtiene la misma rentabilidad neta que Markowitz (6,0 % anual) con una rotación cinco veces menor. Con 20 años de historia, es la que tiene mejor Sharpe junto con la paridad de riesgo.
3. **Las estrategias defensivas protegen, pero cuestan rentabilidad.** Mínima varianza, paridad de riesgo y HRP reducen la caída máxima a la mitad en el universo `largo` (-11 % a -14 % frente a -23 % del reparto igual). En euros, en cambio, rinden poco: se cargan de deuda a corto plazo y monetarios, que pagaron tipos negativos hasta 2022.
4. **Contra lo esperado, Markowitz no se hunde con 53 activos.** El tope del 40 % y su tendencia a refugiarse en el monetario y la deuda a corto plazo lo estabilizan. El que se hunde es la mínima varianza, que acaba casi toda en liquidez (1,2 % anual).
5. **Los costes y el broker apenas importan; los impuestos y el tope de peso, sí.** Cambiar de broker, de capital o incluso eliminar todos los costes mueve la rentabilidad menos de medio punto al año. El IRPF resta hasta 1,6 puntos. Quitar el tope por activo cambia el resultado de Markowitz hasta 1,6 puntos, al alza o a la baja según el universo: es un parámetro frágil.

**Para un inversor particular:** sin evidencia de que optimizar aporte valor, una cartera sencilla (60/40 o reparto igual) con pocos rebalanceos es la opción más robusta.

## Resultados

Rentabilidad anual neta tras costes, vender todo y pagar el IRPF; Sharpe y caída máxima de la serie mensual; DSR = probabilidad de que el Sharpe sea real teniendo en cuenta las 72 configuraciones probadas. Escenario base: ventana de 36 meses, rebalanceo trimestral, 10.000 € en MyInvestor.

**Universo `clases`: 8 ETFs UCITS, 2017-07 a 2026-12**

| Estrategia | Rentab. neta | Sharpe | Caída máx. | DSR | Rotación |
|---|---|---|---|---|---|
| Reparto igual | 4,2 % | 0,48 | -17,2 % | 0,50 | 5,6 % |
| 60/40 | 6,0 % | 0,67 | -15,5 % | 0,71 | 5,3 % |
| Markowitz | 6,0 % | **0,83** | **-8,4 %** | **0,84** | 26,7 % |
| Ledoit-Wolf | **6,4 %** | 0,75 | -10,9 % | 0,77 | 31,5 % |
| Mínima varianza | 2,5 % | 0,41 | -10,8 % | 0,41 | 11,7 % |
| Paridad de riesgo | 3,5 % | 0,50 | -13,1 % | 0,52 | 7,4 % |
| HRP | 2,1 % | 0,31 | -13,0 % | 0,31 | 11,9 % |
| Momentum | 4,3 % | 0,46 | -16,5 % | 0,48 | 43,2 % |

**Universo `largo`: 12 fondos índice en euros, 2007-02 a 2026-12 (incluye 2008)**

| Estrategia | Rentab. neta | Sharpe | Caída máx. | DSR | Rotación |
|---|---|---|---|---|---|
| Reparto igual | 5,6 % | 0,61 | -22,9 % | 0,92 | 4,3 % |
| 60/40 | 6,0 % | **0,65** | -27,5 % | 0,94 | 4,1 % |
| Markowitz | 5,6 % | 0,52 | -29,2 % | 0,84 | 43,8 % |
| Ledoit-Wolf | 5,7 % | 0,52 | -30,2 % | 0,84 | 37,9 % |
| Mínima varianza | 5,1 % | 0,63 | **-10,7 %** | 0,93 | 19,3 % |
| Paridad de riesgo | 5,5 % | **0,65** | -12,6 % | **0,94** | 6,9 % |
| HRP | 5,2 % | 0,60 | -13,9 % | 0,91 | 19,6 % |
| Momentum | **6,7 %** | 0,61 | -17,0 % | 0,92 | 50,3 % |

**Universo `amplio`: 53 ETFs UCITS, 2011-02 a 2026-12**

| Estrategia | Rentab. neta | Sharpe | Caída máx. | DSR | Rotación |
|---|---|---|---|---|---|
| Reparto igual | 6,0 % | 0,60 | -19,1 % | 0,74 | 5,4 % |
| 60/40 | 5,7 % | 0,68 | -18,8 % | 0,82 | 8,9 % |
| Markowitz | 4,8 % | **0,83** | -10,1 % | **0,94** | 37,7 % |
| Ledoit-Wolf | **7,4 %** | 0,82 | -12,3 % | 0,93 | 45,5 % |
| Mínima varianza | 1,2 % | 0,29 | **-6,6 %** | 0,29 | 13,2 % |
| Paridad de riesgo | 3,9 % | 0,62 | -11,3 % | 0,76 | 8,5 % |
| HRP | 2,3 % | 0,46 | -10,9 % | 0,54 | 14,2 % |
| Momentum | 6,8 % | 0,52 | -26,4 % | 0,63 | 90,7 % |

**Sharpe por mitades del periodo** (la ventaja de Markowitz se concentra en los últimos años en euros)

| Estrategia | `clases` 1.ª mitad | `clases` 2.ª mitad | `largo` 2007-2016 | `largo` 2017-2026 |
|---|---|---|---|---|
| Reparto igual | 0,84 | 0,21 | 0,65 | 0,57 |
| 60/40 | 0,99 | 0,38 | 0,63 | 0,68 |
| Markowitz | 0,77 | 0,92 | 0,41 | 0,69 |
| Paridad de riesgo | 0,85 | 0,27 | 0,72 | 0,57 |

**Evolución de las carteras** (tras costes e impuestos pagados)

| `clases` (2017-2026) | `largo` (2007-2026) | `amplio` (2011-2026) |
|---|---|---|
| ![clases](curvas_clases.png) | ![largo](curvas_largo.png) | ![amplio](curvas_amplio.png) |

Los informes completos, con contrastes, robustez y sensibilidad, están en `informe_clases.html`, `informe_largo.html` e `informe_amplio.html` (descárgalos y ábrelos en el navegador).

## Diseño del estudio

### Universos

| Universo | Activos | Historia | Para qué sirve |
|---|---|---|---|
| `clases` | 8 ETFs UCITS: RV mundo, emergentes y Europa; deuda pública corta y larga; bonos euro; oro; inmobiliario | desde 2014 | Caso principal: un inversor real |
| `amplio` | 53 ETFs UCITS: regiones, factores, 17 sectores europeos, temáticos, renta fija, materias primas | desde 2008 (universo dinámico) | ¿Falla la optimización con muchos activos parecidos? |
| `largo` | 12 fondos indexados de Vanguard y oro, convertidos a euros con el cambio del BCE | desde 1999 | Más historia: crisis de 2000-2002 y 2008 |

Cada activo entra en el universo cuando tiene suficiente historia para estimar (universo dinámico).

### Estrategias

| Estrategia | Descripción |
|---|---|
| Reparto igual | 1/N entre los activos disponibles |
| 60/40 | 60 % renta variable mundial, 40 % bonos (referencia clásica) |
| Markowitz | Máximo Sharpe con covarianza muestral |
| Ledoit-Wolf | Máximo Sharpe con covarianza contraída |
| Mínima varianza | Mínimo riesgo, sin usar rentabilidades esperadas |
| Paridad de riesgo | Cada activo aporta el mismo riesgo (Spinu, 2013) |
| HRP | Hierarchical Risk Parity (López de Prado, 2016) |
| Momentum | Los 5 activos que más han subido en 12 meses |

Todas las optimizaciones se plantean en **forma convexa**, por lo que el óptimo es el global (comprobado en los tests frente a 200.000 carteras aleatorias). Peso máximo del 40 % por activo, sin posiciones cortas.

### Backtest

- **Walk-forward:** en cada rebalanceo solo se usan los 36 meses anteriores. Rebalanceo trimestral; no se ajustan posiciones por menos del 0,5 % de la cartera.
- **Participaciones y caja reales:** se compran participaciones al precio de cierre más media horquilla y se cobran los dividendos en efectivo.
- **Costes:** comisión de MyInvestor (0,12 %, mínimo 1 €) y horquilla del 0,10 %.

### Fiscalidad (IRPF 2026, territorio común)

- **FIFO** (art. 37.2 LIRPF): se venden primero las participaciones compradas primero. El coste incluye comisiones y horquilla.
- **Regla de los dos meses** (art. 33.5.f LIRPF): una pérdida no se computa si se compran valores homogéneos en los dos meses anteriores o posteriores, y se imputa al vender esos valores.
- **Dividendos e intereses** como rendimientos del capital mobiliario, con retención del 19 %.
- **Compensación** entre ganancias y rendimientos con el límite del 25 % y arrastre de saldos negativos durante 4 años (art. 49 LIRPF).
- **Escala del ahorro:** 19 %, 21 %, 23 %, 27 % y 30 %. El IRPF se liquida en febrero (cuando ya ha pasado la ventana de los dos meses) y se paga en junio.
- **Valor neto final** tras vender todo y pagar los impuestos pendientes, para no favorecer a las estrategias que difieren impuestos.

### Validación estadística

- **Contraste de Sharpe por bootstrap circular por bloques** (6 meses, 5.000 remuestreos): no supone meses independientes ni normalidad.
- **Corrección de Holm** por comparaciones múltiples.
- **Deflated Sharpe Ratio** (Bailey y López de Prado, 2014): probabilidad de que el Sharpe sea real teniendo en cuenta las 72 configuraciones probadas.
- **Robustez:** 9 combinaciones de ventana (24, 36 y 60 meses) y rebalanceo (mensual, trimestral y anual).
- **Estabilidad temporal:** Sharpe en cada mitad del periodo.
- **Sensibilidad:** broker, capital (10.000, 50.000 y 250.000 €), tope por activo e impuestos.

### Datos

- Precios de Yahoo Finance con y sin ajuste por dividendos; el dividendo mensual se deduce de la diferencia.
- **Validación automática:** se corrigen picos aislados y se avisa de saltos grandes o precios congelados.
- Tipo sin riesgo: facilidad de depósito del BCE. Tipo de cambio: serie oficial del BCE.
- **Caché local** (`datos_cache/`): las ejecuciones posteriores usan exactamente los mismos datos.

## Cómo ejecutarlo

```bash
pip install -r requirements.txt
python -m pytest                 # 29 tests
python main.py                   # universo de 8 clases de activo
python main.py amplio            # 53 ETFs
python main.py largo             # desde 1999
python main.py --rapido          # sin robustez, DSR ni sensibilidad
python main.py --refrescar       # vuelve a descargar los datos
python main.py --ejemplo         # datos inventados, sin conexión
streamlit run app.py             # interfaz web
```

## Estructura

```
config.py        parámetros, universos y supuestos
datos.py         descarga, conversión a euros, validación, caché y datos de ejemplo
fiscal.py        motor del IRPF: lotes FIFO, regla de los dos meses, compensaciones
estrategias.py   las 8 estrategias (optimización convexa)
backtest.py      motor walk-forward con participaciones, caja y calendario fiscal
estadistica.py   métricas, bootstrap, Holm y Deflated Sharpe Ratio
analisis.py      escenario base, robustez, sensibilidad (en paralelo)
informes.py      salida por consola, gráficos e informe HTML
app.py           interfaz web (Streamlit)
main.py          línea de comandos
tests/           tests de fiscalidad, estrategias, estadística, datos, backtest e interfaz
```

## Limitaciones

- **Sesgo de supervivencia:** solo se usan ETFs y fondos que existen hoy.
- **Universo `largo`:** los fondos de Vanguard no se pueden comprar desde España y sus bonos están en dólares sin cubrir; el oro se aproxima con el futuro continuo. Sirve para estudiar los índices, no como cartera ejecutable.
- **Calidad de los datos de Yahoo:** la validación detectó saltos de más del 20 % sin revertir en varios ETFs de factores de Xetra (IS3Q, IS3R, IS3S, XDEB), probablemente en sus primeros años de poca liquidez. Afectan sobre todo al universo `amplio`. Los dividendos también dependen de los precios ajustados de Yahoo.
- **Fiscalidad simplificada en algunos puntos:** la regla de los dos meses se aplica por meses naturales y no se modelan las retenciones en origen dentro de los fondos (ya están en sus precios).

## Tecnologías

Python · pandas · NumPy · SciPy · scikit-learn · joblib · matplotlib · Streamlit · pytest · yfinance

---

*Desarrollado con ayuda de IA (Claude). Proyecto educativo. No es una recomendación de inversión.*
