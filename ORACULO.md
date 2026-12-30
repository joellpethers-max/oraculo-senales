# Señal principal de NVDA: el Oráculo calculado con las fórmulas del autor

Activa desde el **28-dic-2026**. Código: `scripts/oraculo.py` (fórmulas) y `scripts/oraculo_vivo.py` (proceso y avisos). **Solo señal y bitácora: nunca envía órdenes.**

## Qué se descubrió
- Sus medias 20/50/200 son **EMA de velas de 1 minuto**, no diarias. Con 12 tablas publicadas, la diferencia típica es de 0,002 a 0,02 USD.
- Tras un cierre anticipado, sus medias "de las 16:00" acaban a las 13:00: con ese corte salen 149,47 / 149,19 / 148,46 y él publicó 149,45 / 149,19 / 148,45 (30-nov-2026).
- Su "campana 9:31" es la **subasta de apertura**. Él publica el plan entre las 11:30 y las 14:30; aquí se calcula a las 9:31.
- La dirección del plan principal coincide en **13 de 16** días de diciembre. En 2 de los otros 3 esta versión se abstiene. Ojo: la regla se dedujo mirando esos mismos días, así que solo los días nuevos dirán si acierta.

## Reglas programadas
| Regla | Fuente | Cómo se aplica |
|---|---|---|
| Tabla y escalera: tercios del 33 % (pre-mercado, oficial, extendido), tercios del gap, medias, imanes, bandas, SAR, Lechuga, Barrido, corte de las 20:00, giros extremos | Oráculos, dic-2026 | Unos 48 niveles exactos |
| Sincronía de los dos ecosistemas (16:00 y pre-mercado) | Observación #1 | Fija el ticket #1 |
| Exceso fuera de banda (%B > 100) sin sincronía | 18 y 21-dic-2026 | Ticket #1 corto |
| Radar 3: posición en el rango extendido | Módulo 5 | ≤ 34 % corto, ≥ 66 % largo |
| Mitad del rango: no operar | Postal 1467 | NO OPERAR |
| Hércules SÍ | U2.2; 6 y 18-nov-2026 | Fija la dirección y anula el ticket contrario |
| Tres bloques de noticias alineados (3/3) | Módulo 6; 10-nov-2026 | Igual que Hércules. Si solo las leyó la IA gratuita, NVDA debe abrir además con un 1 % de movimiento en ese sentido **[fijado]** |
| Sentimiento: sector (SOXX) y chips de Asia | Postal 1466 | Cuenta en el bloque común **[fijado]**: SOXX ±0,5 %, KOSPI ±1 % |
| Dos tickets, principal y contingencia; ruptura confirmada de la parada | Módulo 7 | Cierre de 5 min más allá del máximo o mínimo del pre-mercado. El primero anula al otro (OCO) |
| Stop detrás del siguiente nivel, por cierre de 5 min | Módulo 7 | Entre 0,25 % y 1,2 % **[fijado]** |
| Cobrar la mitad en el objetivo 1 y stop a la entrada | Módulo 7, U4.4 | Sí |
| Tercera vela | U3.3; 7-jul-2026 («mecánica e inquebrantable») | Al cierre de la 3.ª vela se cierra todo, gane o pierda |
| Vela contraria | 19-jun y 7-jul-2026 | Lápida en un largo (o libélula en un corto): se cierra ya, aunque sea con una pérdida pequeña. También en oro, euro y yen |
| Bitcoin, fin de semana | 11-jun y 18-oct-2026 | Sin entradas desde el viernes a las 16:00 hasta el domingo a las 18:00 NY. Desde 2021: de −0,045 a −0,030 R por operación |
| Nada en el ruido 9:30–9:45; volumen bajo tras las 11:30 | U27; 23-dic-2026 | Entradas de 9:45 a 11:30 |
| Resultados de NVIDIA o decisión de la Fed | U27 | Día de resultados: no se opera. Fed: plano a las 13:55 |
| Datos económicos fuertes | U2 | Sin entradas de 5 min antes a 15 después |
| Coincidencia de récords | 22-dic-2026 | Si contradice al plan, no se opera. **Desde el 30-dic-2026 ya no da dirección por sí solo:** el autor lo ha leído en los dos sentidos (22 y 29-dic). Tolerancia de 0,10 USD (9 y 14-dic-2026). Prueba: sección del 29-dic |
| Ley de los 3 Términos de la Vela | 21, 22 y 23-dic-2026 | Extremo del pre-mercado antes de las 5:50 (primer tercio) y apertura al otro lado del precio de las 4:00: se anula el ticket contrario a la reversión |
| Hitos del pre-mercado: 4:00, 7:00 y extremos de 7:00 a 9:30 | Postal 1467 | Niveles de la escalera |
| 1 % de riesgo, 5.000 USD de techo, no gastar todo en un disparo, cortafuegos del 33 % | U4 | Sí |

## Prueba con precios pasados (feb-2021 a dic-2026, costo del 0,02 %)
| Versión | Operaciones | Acierto | Media por operación | Margen de error |
|---|---|---|---|---|
| Regla antigua | 617 | 54 % | −0,10 R | −0,19 a −0,00 |
| Oráculo, solo ticket #1 | 525 | 66 % | +0,00 R | −0,08 a +0,09 |
| Oráculo, los dos tickets | 808 | 65 % | −0,00 R | −0,07 a +0,07 |
| Igual, con la Ley de los 3 Términos | 710 | 65 % | +0,01 R | −0,06 a +0,09 |
| **Igual, con 3.ª vela obligatoria y vela contraria (la activa)** | 710 | 58 % | +0,02 R | −0,05 a +0,09 |
| La activa, con el doble de costo | 710 | 55 % | −0,02 R | −0,08 a +0,05 |

**Lectura: no demuestra que gane dinero.** Es más fiel y pierde menos que la regla antigua, pero el resultado es casi cero. La prueba no incluye noticias, resultados, Fed ni récords, porque no hay archivo fiable de todo ello.

## Reglas de los videos probadas el 24-dic-2026 y no añadidas
Sobre la versión de dos tickets (811 operaciones, −0,01 R). Con tantas pruebas, alguna sale mejor por azar.

| Regla | Operaciones | Media |
|---|---|---|
| Volumen de la vela de entrada mayor que la media de 20 | 573 | +0,04 R (−0,04 a +0,12) |
| Salir en la "vela de salida" | 811 | +0,01 R |
| No entrar fuera de las bandas de Bollinger | 517 | +0,00 R |
| Mitad del rango ("autocorrección") como nivel | 811 | −0,01 R |
| Confirmar con vela de 15 minutos | 730 | −0,01 R |
| Nasdaq a favor (EMA 20) | 606 | −0,02 R |
| Cruce de EMA 3 y 9 a favor | 713 | −0,02 R |
| MACD a favor | 698 | −0,04 R |

El volumen es la única que mejora en los dos periodos con cierta distancia; se anota en la bitácora (`volumen_rel`) para decidir con datos nuevos.

Segunda tanda, sobre 710 operaciones y +0,015 R de partida:

| Regla | Operaciones | Media |
|---|---|---|
| Entrar solo hasta las 10:30 | 583 | +0,02 R |
| Salir si el precio vuelve a la entrada | 710 | +0,02 R |
| Esperar el retroceso a la puerta | 596 | +0,02 R |
| EMA 200 de 5 min a favor | 558 | +0,02 R |
| Invertir la posición tras el stop | 710 | +0,02 R |
| Manda la vela de 15 min | 641 | +0,02 R |
| "Zona zombie" (entre EMA 20 y 50): no entrar | 689 | +0,01 R |
| Salir si la 1.ª vela no gana | 710 | +0,01 R |
| EMA 50 de 5 min a favor | 649 | +0,00 R |
| Vela del color de la operación | 626 | −0,02 R |
| "Vela de entrada" (mínimo mayor que el anterior) | 619 | −0,04 R |
| Entrar en la segunda vela | 496 | −0,05 R |

Tercera tanda, con el calendario económico real (dic-2021 a dic-2026, 583 operaciones, −0,013 R de partida):

| Regla | Operaciones | Media |
|---|---|---|
| Vía B: rebote en el imán del pre-mercado, además de la ruptura **[fijado]** | 679 | −0,05 R |
| Solo la vía B | 367 | −0,06 R |
| Objetivo 1 en el primer escalón, como sus TP1 | 583 | −0,01 R |
| Cobrar el 75 % en el objetivo 1 (8-nov-2026) | 583 | −0,02 R |
| Alerta 95 % donde no hay dirección | 586 | −0,01 R |

**Alerta 95 % (Radar 4):** desde el 24-dic-2026 sale en el aviso y en la bitácora (`alerta95`), sin cambiar el plan. Corregida ese mismo día con su Oráculo: a 0,29 USD dijo "sin alerta". Tiene dos casos:
- **Individual:** la apertura casi toca un extremo (0,12 y 0,14 sí; 0,28 y 0,29 no). **[fijado]** 0,15 %.
- **Doble ("par"):** los dos máximos o los dos mínimos cerca, con el Radar 3 en esa zona. **[fijado]** 1 %.

Reproduce los 13 días publicados del 8 al 24-dic, pero los umbrales se dedujeron mirando esos mismos días. En 5 años: 280 días, 57 % acierta el sentido del resto del día, +0,30 % de media (±0,26); 2024 fue negativo (−0,09 %). Barajando los días se iguala el 3 % de las veces. Puede ser suerte: se decide con días nuevos.

Cuarta tanda (24-dic-2026), separando 2021-24 de 2025-26:

| Regla | 2021-24 | 2025-26 | Todo |
|---|---|---|---|
| Sin filtro (partida) | −0,01 R | −0,02 R | −0,01 R (583) |
| Solo con Candado en la puerta (extremo a 0,08 % o menos del SAR o de la banda **[fijado]**) | −0,11 R | −0,08 R | −0,10 R (162) |
| Solo con bandas comprimidas (la mitad de ayer o menos **[fijado]**) | −0,01 R | −0,02 R | −0,01 R (94) |

- **3 Términos en la vela del mes** (interpretación **[fijado]**: extremo en el primer tercio y precio al otro lado de la apertura al acabar el segundo): NVDA, Bitcoin, oro, AAPL, MSFT y AMD, sin ventaja en ninguno.
- **Bitcoin, vela mensual bajista sin retroceder 1/3 el día 10 [fijado]:** vender el día 11 pierde 2,4 % de media (50 meses, ±4,5).

Ninguna se añade. Todas las diferencias caben en el azar.

**Régimen entre sesiones (añadido el 24-dic-2026).** Su ticket principal de ese día se basa en la "Expansión Tendencial", definida en sus tablas del 7 al 24-dic: los niveles de la sesión de ayer (Bloque 1) y los de la madrugada (Bloque 2) cambian de media en el mismo sentido. Solo se usa cuando nada más marca dirección. Él no publica qué niveles promedia **[fijado]**: máximo, mínimo, cierre y corte de las 20:00 en el Bloque 1; máximos y mínimos de la noche y del pre-mercado y apertura en el Bloque 2. Los signos coinciden con todos los publicados.

| Días sin otra dirección | 2021-24 | 2025-26 | Todo |
|---|---|---|---|
| Expansión (añadida) | 0,00 R (90) | +0,12 R (52) | +0,04 R (142), margen −0,10 a +0,18 |
| Neutralización, a favor del Bloque 2 (no añadida: no la da como motivo) | −0,12 R (25) | −0,25 R (17) | −0,17 R (42) |

El bot completo pasa de −0,013 R (583) a −0,002 R (725). La mejora cabe en el azar.

Frente al autor no mejora: coincide en 15 de 19 días antes y después (23-nov al 23-dic). El 24-nov, antes de que publicara esta definición, y el 11-dic habría ido en contra. El 11-dic él siguió la Alerta 95 %; por eso, si la alerta y la Expansión se contradicen, no se opera. Se revisa con días nuevos.

**Noticias de oro (24-dic-2026):** una noticia leída por la IA gratuita solo cuenta como fuerte si otra IA lee el mismo sentido **[fijado]**.

## Otros activos: quinta tanda (24-dic-2026)
Reglas escritas antes de ver el resultado. R neta de costos.

**Bitcoin, clase del 2-dic-2026** (feb-2021 a dic-2026):

| Regla | 2021-24 | 2025-26 | Todo |
|---|---|---|---|
| Señal anterior (1 h y 3 días) | −0,02 R (242) | −0,05 R (109) | −0,03 R (351) |
| **Señal anterior y alineación total en 1 h (programada)** | +0,01 R (160) | −0,03 R (71) | 0,00 R (231), margen −0,09 a +0,09 |
| Solo alineación total en 1 h | +0,02 R (408) | −0,13 R (217) | −0,03 R (625) |
| Túnel de 15 min, 1 h y 4 h | +0,03 R (208) | −0,10 R (99) | −0,01 R (307) |
| Alineación y rebote en la EMA 20 | −0,06 R (456) | −0,15 R (228) | −0,09 R (684) |

"Alineación total" = precio, EMA 20, EMA 50 y EMA 200 en orden. Quitar 120 operaciones al azar iguala la mejora el 10 % de las veces: no está demostrada. Se programa porque la regla es literal y completa y no empeora ningún periodo.

**Oro, euro y yen** (dic-2021 a dic-2026). Siguen con el método de zonas; nada de lo probado se añade:

| Regla | Oro | EURUSD | USDJPY |
|---|---|---|---|
| Actual (zonas) | +0,06 R (151) | −0,07 R (128) | −0,09 R (145) |
| Oráculo, como NVDA | −0,11 R (557) | −0,14 R (577) | −0,06 R (521) |
| Oráculo con Expansión | −0,10 R (679) | −0,13 R (669) | −0,07 R (604) |
| Actual y alineación total en 1 h | +0,04 R (75) | −0,21 R (61) | −0,09 R (73) |

## Ventana de noticias (25-dic-2026)
- **Regla del autor:** Mundo 1 empieza a las 14:00 del día previo (Unidad 2, 29-oct-2026) y los lunes mandan las noticias acumuladas en el fin de semana (Postal del 17-jun-2026). El lunes 14-dic partió de lo ocurrido el viernes.
- **Fallo corregido:** la lectura automática miraba 20 horas atrás, y Yahoo solo entrega lo último de cada búsqueda (el 25-dic, unas 3 horas). Ahora la ventana empieza a las 14:00 de la **sesión anterior** y se añade Google Noticias: hasta 40 titulares, al menos la mitad de cada fuente cuando hay bastantes **[fijado]**. Vale también para oro, euro y yen.
- No está medido si mejora el resultado: no hay titulares históricos de esas fuentes con esta misma selección.

## Huecos en los datos del oro (25-dic-2026)
Yahoo perdió el oro del 24-dic de 0:00 a 9:30, y el máximo del día quedaba en 3.663 en vez de unos 3.676. Los huecos de los últimos 7 días se rellenan con PAXG escalado. Comprobado borrando 6 horas de tres días completos: error medio de 0,04 a 0,14 %. Para el aviso de entrada sigue mandando el precio de Yahoo.

## Prueba realista (25-dic-2026)
Mismo código que en vivo, con costos. Las divisiones de periodos se fijaron antes de ver los resultados. R media por operación; entre corchetes, margen del 95 %.

**NVDA con la noche completa** (570 sesiones, sep-2024 a dic-2026; velas nocturnas de Blue Ocean vía Alpaca). La prueba de 5 años solo tenía noche en 13 de 1.482 días.

| | Operaciones | Aciertos | R media |
|---|---|---|---|
| Sin noche | 304 | | −0,03 [−0,13, +0,06] |
| **Con noche (como en vivo)** | 204 | 58 % | +0,01 [−0,11, +0,13] |

La noche cambia la decisión 192 días. Entrar con el primer ticket que salte: +0,02 R los días que el bot elige (256) y −0,18 R [−0,33, −0,03] los que descarta (122). Lo que mejor hace es decir cuándo no operar; el sentido elegido no supera al contrario.

**Retraso entre el aviso y la operación**

| | A tiempo | 1 min | 2 min | 5 min | 10 min |
|---|---|---|---|---|---|
| NVDA (204; diferencia real de compra y venta: 0,015 USD de mediana) | +0,03 | +0,02 | 0,00 | −0,04 | |
| Oro (151) | +0,06 | +0,04 | +0,04 | +0,15 | +0,09 |

Bitcoin (231): 0,00 a tiempo, −0,03 a los 15 min, −0,04 a los 30. En el oro, las diferencias entre retrasos son ruido.

**Noticias con hora exacta** (Alpaca, 331.200 titulares, 30-abr a 23-dic-2026; misma pregunta que el bot, leída por Gemini gratuito). Alpaca no da noticias anteriores a abr-2026, así que no hay 5 años.
- NVDA, 165 sesiones: sin noticias 0,00 R (54); con noticias −0,01 R (50). Cambian la decisión 13 días. Solo 7 operaciones las decidieron las noticias: −0,70 R. Muestra muy corta.
- La IA gratuita marca las noticias propias de NVIDIA como positivas 143 de 153 días; el precio acabó a favor el 39 %.
- Hércules (noticia propia y NVDA separada 1 punto del sector) coincide con el autor en 24 de 32 días. Una pregunta más estricta coincidió en 20 o 21: **rechazada**.
- La regla de noticias sigue porque es literal del autor, no porque mejore el resultado. Por eso la lectura de las 9:20 manda sobre la IA gratuita.
- Oro: 19 entradas con titulares; muy pocas para concluir.

**Oro, tamaño de las pérdidas.** El stop es por cierre de vela y a menudo está a solo un 0,1 % del precio: 16 de 151 operaciones perdieron más de 1,3 veces lo previsto (la peor, 5,4). Sin apalancamiento, la peor fue de 31 USD con cuenta de 5.000 y ninguna superó los 50 del límite. **Con apalancamiento, el límite del 1 % no se cumpliría.** Resultado de 5 años: +134 USD; caída máxima, 60 USD.

**Precio del oro en vivo:** el respaldo (PAXG escalado) se desvía un 0,02 % de mediana del oro al contado.

## Resultado regla por regla (25-dic-2026)
La pista salió de sep-2024 a dic-2026 (con noche) y se comprobó en feb-2021 a ago-2024 (sin noche), años que no se usaron para encontrarla.

| Qué decidió la dirección | Comprobación | Con noche |
|---|---|---|
| **Sincronía de medias, sin 3 Términos en contra** | +0,05 R (94) | +0,27 R (34) |
| Sincronía con la Ley de los 3 Términos en contra | +0,10 R (29) | −0,24 R (18) |
| Radar 3 | −0,02 R (276) | −0,04 R (89) |
| Exceso fuera de banda | +0,08 R (34) | −0,08 R (19) |
| Expansión Tendencial | 0,00 R (107) | +0,13 R (27) |

- **Junto (744 operaciones):** sincronía limpia +0,10 R [−0,04, +0,25] en 128; el resto −0,01 R [−0,08, +0,06] en 616. Elegir 128 operaciones al azar iguala esa media el 9 % de las veces: **no está demostrado**.
- **Qué cambia:** el aviso del plan dice si hay sincronía. Las operaciones son las mismas: el autor también publica planes sin sincronía.
- **Cuándo se revisa:** con 30 operaciones nuevas en vivo con sincronía limpia. Antes, no.
- **Medias sesiones:** el banco usa las 16:00 como cierre también esos días (en vivo, las 13:00). Sin ellos ni el día siguiente, el resultado con noche es 0,00 R (198) en vez de +0,01 (204): no cambia la conclusión.

## Lo que NO está programado
- **Mapa de opciones (Max Pain, Put Wall, Call Wall, GEX):** el autor lo llama "nota pasiva" y no hay historial gratuito.
- **Entrada por rechazo o rebote en un imán** (la vía B de sus tickets) y el objetivo 3: decide a ojo qué rechazo vale.
- **Objetivos 5 y 6:** son la apertura ± la mitad y ± el total de su "Promedio Extendido" (24-dic-2026: ±2,78 y ±5,56). No publica cómo calcula ese promedio. Con 10 días publicados, la mejor media de sus variaciones diarias falla hasta 0,27 USD, así que no se programa. No afecta a las señales: se cobra todo en la 3.ª vela.
- **Notas de Milton, Ley Quero, efemérides y Coliseo (porcentaje de alcistas):** él mismo llama al Coliseo "solo psicológico"; las demás no tienen fórmula pública.
- **Trailing por ATR y spread menor del 10 % del stop (U27):** el primero choca con la 3.ª vela; para el segundo no hay fuente gratuita de compra y venta.
- **Empalme en rally (U3.3), probado el 25-dic-2026:** la 3.ª vela cierra un trío y abre otro. El autor no define "rally": aquí, 3.ª vela con ganancia y cierre más lejos que la 2.ª **[fijado]**; otras 2 velas, stop en la entrada. En 725 operaciones de 5 años el total pasa de −0,005 a −0,014 R (−0,017 encadenando tríos); mejora 0,006 en 2021-24 y empeora 0,032 en 2025-26. No se añade.
- **Libélula y lápida (U3.2) como entrada de NVDA:** solo está en la versión anterior de zonas, que se anota sin avisar.
- **"Medias entrelazadas = no operar" (U3.1):** el blog no da la distancia, y el propio autor publica planes sin sincronía. Aquí, sin sincronía, decide el Radar 3.
- **Giro del MACD con conteo de velas y Fibonacci (Postal 1480):** no dice sobre qué tramo ni cuántas velas.
- **Escalar o promediar la posición:** choca con la Ley del 1 %.

## Comparación diaria con el autor
| Fecha | Dirección propia | Dirección del autor | Diferencia máxima en medias |
|---|---|---|---|
| 2026-12-24 (cálculo posterior, aún sin operar) | Largo (récord repetido; también por Expansión) | Largo | 0,04 USD |
| 2026-12-28 | NO OPERAR (mitad del rango, 38 %) | Corto como ticket principal (3 bloques negativos y Radar 3 en 33,4 %); largo de contingencia sobre 139,45 | 0,49 USD en las del pre-mercado; 0,00 en las de cierre |
| 2026-12-29 | NO OPERAR (mitad del rango, 41 %) | Corto como ticket principal (récord repetido visto como techo, bono en 5,09 %); largo de contingencia sobre 142,15–142,29. Radar 3 en 41,8 %, igual que el bot | 0,03 USD |
| 2026-12-30 | Largo de contingencia sobre 141,29 (expansión bajista, corto anulado por los 3 Términos); no saltó | Largo sobre 140,42–140,49 o 141,34; corto de contingencia bajo 140,10 | 0,35 USD en las del pre-mercado; 0,00 en las de cierre |

**24-dic-2026:** medias de cierre iguales al centavo; medias del pre-mercado a 0,04 o menos. Difieren la apertura (140,03 frente a 140,19) y el máximo de la noche (141,00 frente a 140,48). Media sesión: desde hoy se cierra a las 12:45, como piden sus planes del 27-nov y del 24-dic (antes, 12:55).

**28-dic-2026, primer día en vivo. Dos fallos de datos encontrados y corregidos:**
- **Apertura:** la vela de 1 minuto de Yahoo dio 137,88; la oficial fue 138,66 y el autor publicó 138,50. En 19 días comparados, la vela de 5 min de Yahoo se aparta del autor 0,30 USD de mediana (hasta 1,44); la apertura diaria de Yahoo, 0,06. Ahora se usa la diaria, repetida en dos consultas. Si no llega antes de las 10:00, NO OPERAR.
- **Noche:** el bot quitaba el minuto de las 21:00 por parecer precios sueltos. El autor lo cuenta («a las 9:01 PM abrió en su máximo exacto, 142,51»), y en 8 de las 10 noches en que importa sus números encajan mejor con él. Ahora se incluye. En el test de 2 años cambia 2 decisiones de 570 (+0,005 R frente a +0,007).
- A las 9:20 se aplicó un filtro que cambiaba el máximo nocturno de 142,10 a 140,12: iba contra el método del autor y se retiró el mismo día.
- **Con los datos correctos la decisión es la misma, NO OPERAR** (37,8 %). El autor abre en 33,4 % porque sus precios son algo distintos (138,50 y 142,51). Con los tres bloques en negativo, como los puso él, también: el corto lo anula la Ley de los 3 Términos, que avisaba reversión al alza. NVDA cerró en 141,87.
- **Medias del pre-mercado, por vigilar:** el 28-dic las del autor (138,90 y 138,58 en 20 y 50) salen exactas con velas de 5 minutos y la noche incluida, no con las de 1 minuto que encajaban hasta el 24-dic. La de 200 (138,61) no encaja con ninguna. No se cambia por un solo día; si se repite, se prueba. Hoy no altera la decisión: tampoco hay sincronía.
- **Los tickets del autor:** el corto pedía perder 138,40–138,19; el largo, un cierre de 5 min sobre 139,45, que llegó hacia las 10:05.

**29-dic-2026:**
- **Tabla casi igual a la del autor:** apertura 141,85 frente a 141,86, noche 143,01 frente a 142,99 y medias a 0,03 o menos **con velas de 1 minuto**. La sospecha de ayer (velas de 5 minutos) no se repite: no se cambia.
- **Mínimo de ayer corregido:** Yahoo dio 137,83; el oficial y el del autor es 137,71. En 21 sesiones, el máximo o el mínimo fallaba más de 0,02 en 5 (hasta 1,22 USD). Para sesiones cerradas se añaden los extremos del gráfico diario. La decisión de hoy no cambia.
- **Máximo del pre-mercado:** el autor da 142,98 a las 4:01; Yahoo y Alpaca, 142,88. Con 142,88 la distancia a la noche es 0,13, más que la tolerancia de 0,10, y el bot no ve récord repetido; el autor sí (0,01).
- **Contradicción del autor en el récord repetido:** el 22-dic, «máximo repetido = dirección al máximo», y el 14-dic lo usó como imán alcista. El 29-dic lo lee al revés: «sesgo bajista fuerte». Con el dato del autor, el bot habría dado largo y él corto.
- **Prueba de las dos lecturas** (225 días con un solo récord repetido, sep-2024 a dic-2026, sin noticias): de apertura a cierre, el precio va hacia el récord el 53 % de los días, media −0,03 % [−0,36, +0,28]. Ticket hacia el récord: −0,16 R en 66 operaciones [−0,38, +0,04]. Ticket contra el récord: −0,02 R en 103 [−0,19, +0,15]. Ninguna gana. **Regla ambigua.**
- **Cambio aprobado por el usuario (30-dic-2026):** el récord repetido solo ya no da dirección; decide la Expansión Tendencial o NO OPERAR. En 570 días con noche (sep-2024 a dic-2026) cambian 23 decisiones y se quitan 9 operaciones, que daban −0,21 R de media [−0,89, +0,35]. El total pasa de +0,005 R en 204 operaciones a +0,015 R en 195 [−0,10, +0,13]: sigue siendo casi cero. Se cambia por la contradicción, no por la mejora.
- **El freno se mantiene:** sin él habría 105 operaciones más o distintas, con −0,12 R de media [−0,29, +0,04].

**30-dic-2026:**
- NVDA cayó hasta 135,24 y cerró en 136,58 (−2,5 %). El largo, propio y del autor, no saltó. El corto del autor (cierre de 5 min bajo 140,10) saltó a las 9:35 en 138,81. El corto que aquí anuló la Ley de los 3 Términos tampoco habría entrado: a las 9:45 el precio ya estaba demasiado lejos y no se persigue.
- **Medias del pre-mercado, probado:** en 14 días publicados del 8 al 30-dic, las de 1 minuto encajan mejor en 9 y las de 5 minutos con la noche en 5 (15, 21, 24, 28 y 30-dic). El autor mezcla las dos. En 569 días cambian 31 decisiones: 195 operaciones a +0,015 R con 1 minuto y 198 a +0,032 R con 5; mejora hasta oct-2025 y empeora después, dentro del azar. **No se cambia.**
- **Fallo del oro:** a las 11:19 Yahoo dejó vacíos los periodos cortos de los futuros. La venta de las 11:00 quedó sin aviso de salida. Con los precios completos: salida a las 11:45, +0,78 R. Arreglado: se pide un periodo más largo y, si aun así falta el precio, se avisa de cerrar 15 minutos después de la 3.ª vela (también en NVDA).
- **Oro al contado:** la fórmula restaba 18,4 USD y la diferencia real era 10,7. Las distancias al stop y al objetivo eran correctas; el precio mostrado salía unos 8 USD bajo. Desde ahora se mide cada mañana con Twelve Data.

## Entrada y avisos en el momento justo (30-dic-2026, pedido por el usuario)
**Entrada: no se cambia.** NVDA, 195 operaciones con noche (sep-2024 a dic-2026), con costos, en dos mitades:

| Forma de entrar | Operaciones | Total | 1.ª mitad | 2.ª mitad |
|---|---|---|---|---|
| **Actual: cierre de 5 min desde las 9:45** | 195 | +0,015 R | −0,003 | +0,033 |
| Desde las 9:40 | 206 | +0,031 | +0,019 | +0,043 |
| Desde las 9:35 | 217 | +0,027 | −0,013 | +0,066 |
| Desde las 10:00 | 161 | +0,039 | +0,013 | +0,064 |
| Cierre de 1 min desde las 9:45 / 9:35 | 216 / 248 | +0,008 / +0,019 | +0,048 / +0,042 | −0,031 / −0,004 |
| Cierre de 15 min | 168 | +0,047 | +0,054 | +0,041 |
| No perseguir más de 0,5 R | 165 | −0,016 | −0,013 | −0,019 |
| Exigir cruce 3/9 | 183 | +0,034 | +0,012 | +0,056 |
| Al tocar la puerta, sin esperar cierre | 230 | −0,045 | +0,014 | −0,103 |
| Orden limitada al volver a la puerta | 141 | +0,051 | +0,053 | +0,050 |

Las diferencias son mucho menores que el margen de error (±0,12 R) y entre diez variantes alguna sale mejor por azar. El blog pide no entrar de 9:30 a 9:45 y esperar el cierre. En oro (151 operaciones, +0,064 R), esperar un precio 0,15, 0,30 o 0,50 R mejor da −0,07, −0,09 y −0,07 R: se escapan las buenas.

**Avisos: sí se mejoran.**
- **Oro en tiempo real:** Yahoo lo da con 10 min de atraso. El hueco se tapa ahora con GLD (error mediano 0,21 USD, máximo 1,37) y no con PAXG (0,63 y 3,29), que queda de reserva. Repitiendo los días en vivo minuto a minuto, con PAXG la entrada del 30-dic salía 6 minutos tarde y la del 28 no salía; con GLD, las dos en su minuto.
- **Vela de las 9:15 del oro:** se usaba a medias (hasta 3 USD de diferencia). Ahora se rehace con las de 1 minuto.
- **Plan del oro:** a las 9:32 y no a las 9:41; lo frenaba el Nasdaq, que solo se anota.
- **PREPÁRATE:** preaviso en los 2 últimos minutos de la vela en NVDA y en los 3 últimos en oro, 3 al día como mucho **[fijado]**. En 41 días de NVDA: 20 preavisos y 15 de las 18 entradas avisadas antes.
- **Ritmo:** se mira a los 6, 18, 32 y 46 s de cada minuto; el blog y su IA van aparte y git no hace esperar.
- **Avisos de entrada y salida con prioridad máxima** y hora límite para cerrar. «TARDE» desde 5 min en NVDA y 10 en oro **[fijado]**.
- **Guardia:** revisa cada 2 min (antes 5) de 9:25 a 11:45 y avisa si el oro lleva más de 8 min sin precio.

## Avisos tardíos (24-dic-2026)
Si el vigilante arranca o se retrasa, el aviso empieza por "TARDE (N min)" y, si es una entrada, dice que no se persiga. Umbral **[fijado]**: 5 min en NVDA, 10 en Bitcoin y oro (hasta el 30-dic-2026: 10, 10 y 20). La bitácora simulada sigue contando la entrada a su hora.
