# Manual destilado: *Invertir en América*

> Resumen actualizado de lo que hace el bot hoy: [GUIA.md](GUIA.md).

> **Desde el 28-dic-2026 la señal de NVDA sigue `ORACULO.md`**, pedida por el usuario el 24-dic-2026. La sección B de este manual (medias diarias y puerta a las 9:20) queda como regla antigua, solo para comparar.

Resume las reglas del blog invertirenamerica.blogspot.com (3.851 entradas, de nov-2011 a dic-2026, guardadas en `data/blog/posts.jsonl.gz`) y explica cómo las aplica el código. Lo que el blog deja a criterio del autor se ha fijado con un número concreto, marcado con **[fijado]**, para que la señal sea reproducible. Cada número fijado se puede cambiar en `config.json`.

## A. Reglamento central (Unidades 1 a 5, "Handbook & Canvas Operativo", 29-oct-2026)

| Unidad | Regla del blog | Cómo la aplica el código |
|---|---|---|
| U1 | Escala logarítmica. Ventana de 15 a 22 velas. EMAs 3, 9, 20, 50 y 200. Bollinger, SAR, MACD y volumen | `indicadores.py` calcula EMA 3/9/20/50/200, Bollinger (20, 2), SAR (0,02/0,2) y MACD (12/26/9) |
| U2.1 | **Dos Mundos.** Mundo 1 = día previo de 14:00 a 23:59 ET (resultados, ajustes). Mundo 2 = 00:01 a 09:31 ET (catalizadores de madrugada, datos macro de las 8:30) | Claude lee las noticias de ambos tramos antes de cada señal |
| U2.2 | **Triaje de noticias.** 1) Fundamento propio (balance, contratos, ingresos). 2) Fundamento común (FED, IPC, empleo, sector). 3) No fundamento (ruido o trampa) | Se guarda en `noticias.json`. **Hércules = SÍ** solo si hay un fundamento propio que separa a NVDA de su sector (SOXX/XSD) |
| U2.3 | **Oráculo a las 9:31.** Diferencia entre el cierre oficial y el pre-mercado, y posición frente a EMA 20/50/200, Bollinger y SAR | Tabla de las 9:20 con el precio de pre-mercado (FMP) frente al cierre del día anterior |
| U3.1 | **Ecosistema.** SAR bajo el precio y EMA 20 constructiva → largos. SAR sobre el precio y precio bajo EMA 20 → cortos. EMAs 20/50/200 entrelazadas → **Sidelines obligatorio** | Positivo / negativo / transición en velas diarias. Entrelazadas = spread menor del 2 % **[fijado]** |
| U3.2 | **Gatillos en "T".** Doji Libélula (largo) y Doji Lápida (corto) | `doji_t()` sobre la vela del día anterior, como información |
| U3.3 | **Regla de las 3 velas y empalme.** Se asegura beneficio al cierre de la 3.ª vela | Gestión: mitad en Objetivo 1 y stop a la entrada |
| U4.1 | **Techo de capital de 5.000 USD.** Prohibido gastarlo todo en un solo disparo | El tamaño de la posición se limita a 5.000 USD |
| U4.3 | **Ley del 1 %.** Ninguna pérdida llega al 1 % del capital (Unidad 27: 1R = 50 USD sobre 5.000). **Cortafuegos:** una pérdida acumulada mayor del 33 % descalifica | Riesgo por operación = 1 % del capital |
| U4.4 | **Trailing stop.** Fase 1: stop en el extremo de la mecha. Fase 2: break-even. Fase 3: detrás de la EMA 9/20 o del SAR | Stop inicial → break-even en Objetivo 1 → el resto sigue detrás de la EMA 9 |
| U5 | 900 operaciones en simulador con **≥ 65 % de acierto** antes de operar con dinero real. Contabilidad cuadrada al centavo | `BITACORA.md` mide el acierto frente a ese 65 % |

## B. Oráculo Táctico NVDA ("Nuevo Frankenstein 23/5")

Vocabulario del blog:
- **Bloques horarios:** sesión regular anterior, corte de las 20:00, sesión nocturna (21:00–4:00), pre-mercado (4:00–9:30) y campana de las 9:31.
- **Lechuga:** el máximo del pre-mercado, inflado para atrapar compradores.
- **Barrido:** el mínimo del pre-mercado, con el que se cazan stops.
- **Regla del 33 % (del tercio):** se suma y resta a la apertura un tercio del rango. Da escalones de ±33 %, ±66 % y ±100 %. La **zona superior** es máximo − 1/3 y la **zona inferior**, mínimo + 1/3.
- **Alerta 95 %:** la apertura nace a pocos céntimos de un nivel clave. Si queda encima, sesgo alcista; si queda debajo, bajista.
- **Radar 1, Mandinga:** un barrido de un piso por **≤ 0,10 USD** que luego se absorbe.
- **Imanes / Mega-Nudo:** varias medias juntas que atraen al precio.
- **Magia Negra / Giro extremo:** los niveles de ±100 %, donde se busca el giro.
- **Viejo Patrón:** máximos y mínimos históricos de referencia.
- **Plan #1** es la operación principal y **Plan #2**, la contingencia en sentido contrario. Cada uno lleva su límite de protección.

**Cómo lo aplica el código (`senal.py`):**
1. **Datos.** Twelve Data (tu plan) no incluye sesión nocturna ni pre-mercado. Por eso la Regla del 33 % se aplica al **rango del día anterior** y la "campana" se aproxima con el precio de pre-mercado de las 9:20. El Oráculo original del blog sale entre las 11:00 y las 15:00, así que no está disponible a la hora de la señal. Sus planes se guardan en `data/blog/oraculos.jsonl` para compararlos.
2. **Dirección.** Plan #1 sigue al ecosistema U3.1. Si el ecosistema está en transición, o Hércules está encendido en contra, la señal es **NO OPERAR**.
3. **Puerta.** Largo: max(pre-mercado, cierre anterior). Corto: min(pre-mercado, cierre anterior). **Gatillo:** cierre de una vela de 5 minutos más allá de la puerta, entre 9:35 y 11:30 **[fijado]**.
4. **Stop:** puerta ∓ max(0,3 % del precio, 10 % del rango anterior) **[fijado]**.
5. **Objetivos:** el primer nivel de la escalera a ≥ 1R (Objetivo 1) y el siguiente a ≥ 2R (Objetivo 2).
6. **Tamaño:** acciones = 1 % del capital / riesgo por acción, con el techo de 5.000 USD. Plano a las 15:55.

## C. Call de Bitcoin (Unidad 27 y clases de BTC)

Reglas del blog:
- Mirar primero la estructura de **1H y 3D**. Si la EMA 200 queda fuera del rango, usar la **EMA 50**.
- **Canal fractal:** de 1 minuto a vela mensual.
- **Retroceso de un tercio** de la vela mensual: si una vela bajista no retrocede 1/3, el camino sigue abierto hacia el objetivo.
- **Trailing stop** con callback de un tercio del rango (Unidad 27).

Cómo lo aplica el código:
- Largo si 1H y 3D son positivos (SAR bajo el precio y precio sobre la EMA 50). Corto si ambos son negativos. En cualquier otro caso, no operar.
- **Alineación total en 1 h (clase del 2-dic-2026, añadida el 24-dic-2026):** además, precio > EMA 20 > EMA 50 > EMA 200 para comprar, o al revés para vender. Si no, no operar.
- Puerta en la zona del tercio del rango de 24 h. Stop y objetivos a 1 tercio. Validez de 24 h. Datos de Binance.

## D. Triángulos (2012–2013, unas 1.000 entradas)

Reglas del blog:
- Alertas *Trade Triangles* de MarketClub. Un **triángulo verde** aparece cuando el precio hace un máximo nuevo; uno **rojo**, cuando hace un mínimo nuevo. Hay versiones semanal y mensual.
- El autor operaba **a contracorriente**:
  - **Triángulo rojo semanal → abrir compra.**
  - **Triángulo verde semanal → abrir venta en corto.**
  - Se cierra cuando aparece el triángulo contrario, que a la vez abre la operación inversa.
- Usaba como filtro la SMA 10 frente a la SMA 20.
- Escalaba la posición y no ponía stop. **Esto choca con la Ley del 1 % de 2026, que manda sobre ella.**

Cómo lo aplica el código:
- La fórmula de MarketClub no es pública, así que se aproxima: verde = máximo por encima de las 3 semanas (o 3 meses) anteriores; rojo = mínimo por debajo. Comprobado el 24-dic-2026: de 96 aperturas del autor con precios disponibles, el 92 % marca un extremo de 15 sesiones (un día cualquiera, el 24 %).
- Filtros escritos por el autor: no abrir antes del décimo día del MACD (26-feb-2014) y no comprar con el estocástico sobre 80 (14-may-2014). La tabla dice "ESPERAR" si no se cumplen.
- **Prueba 2012–2026 en los 8 valores de la lista**, cerrando con el triángulo contrario: comprar en rojo, 542 operaciones y +2,8 % de media (+3,6 % desde el día 10 del MACD; comprar cualquier semana, +2,1 %). Vender en verde, 545 operaciones y −6,4 %. Son valores que hoy sabemos que subieron, así que las compras salen favorecidas.
- Su "autocorrección" es el punto medio entre resistencia y soporte. Esos dos niveles los elegía a mano; ninguna fórmula probada los reproduce y no se calculan.
- De 309 cierres que publicó, solo uno es pérdida, y 99 aperturas quedaron sin cierre publicado: su porcentaje de acierto no se puede comprobar.
- Se aplica a la watchlist de `config.json` y solo se informa. Aún no tiene plan de stop ni bitácora.

## E. Lo que no se ha codificado
- La "Ley Quero" (proyección entre medias 10→20→30), las notas de "Milton" y las lecturas fractales de cada clase cambian de una sesión a otra.
- Claude las lee en `data/blog/nuevas.md` y las comenta en la señal, pero **no cambian los números** sin una revisión explícita del manual. Así la bitácora mide siempre la misma regla.

## Reglas de ejecución y de capital aprobadas por el usuario (14-dic-2026)

Tras la auditoría (backtest de 59 días y comparación con el blog), el usuario aprobó acercar la ejecución al manual. Se aplican a todas las señales de NVDA desde el 15-dic-2026 (`config.json` → `nvda.ejecucion`, `fraccion_por_disparo`, `cortafuegos_pct`):

1. **No perseguir el precio.** Si la vela de 5 min del gatillo cierra más allá del Objetivo 1, o a más de 1R de la puerta, no se entra. Se espera a que una vela posterior cierre entre la puerta y 1R antes de las 11:30 NY.
2. **Tamaño con el riesgo real.** Las acciones se recalculan en la entrada con la distancia real entre la entrada y el stop, para que la pérdida al stop quede estrictamente por debajo del 1 % del capital (Ley del 1 %, Postales).
3. **Fraccionar.** Cada disparo usa como mucho el 50 % del techo (2.500 USD): "prohibido agotar el poder de compra en un solo disparo".
4. **Stop por cierre de vela de 5 min.** El stop salta cuando una vela de 5 min cierra al otro lado, no con una mecha, como en el "Límite de Protección" del blog. La salida es al cierre de esa vela, así que la pérdida puede superar 1R.
5. **Trailing tras el Objetivo 1 (U4.4).** Se cobra la mitad en O1 y el stop pasa a la entrada. El resto sale en O2 o cuando una vela de 5 min cierra al otro lado de la EMA 9 de 5 min.
6. **Cortafuegos del 33 %.** Si la pérdida acumulada de un activo en la bitácora llega a −33 % de su capital, la señal pasa a NO OPERAR (portafolio descalificado).
7. **Eficiencia mínima +1 % mensual.** `BITACORA.md` muestra cada mes el resultado en USD y en % del capital, y si llega al +1 %.

Las señales anteriores (sin el campo `ejecucion`) se siguen evaluando con la regla antigua: toque del stop, break-even y O2.
