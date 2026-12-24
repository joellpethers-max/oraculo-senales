# Prueba de 5 años con noticias (dic-2021 a dic-2026)

Hecha el 24-dic-2026 con el código del bot. Solo simulación.

| Activo | Operaciones | Acierto | Media | Margen de error | Total | Media con doble costo |
|---|---|---|---|---|---|---|
| NVDA | 559 | 56 % | −0,014 R | −0,09 a +0,06 | −8,0 R | −0,051 R |
| Bitcoin | 275 | 48 % | −0,025 R | −0,11 a +0,05 | −7,0 R | −0,097 R |
| Oro | 151 | 54 % | +0,064 R | −0,12 a +0,24 | +9,7 R | −0,012 R |
| EURUSD | 128 | 41 % | −0,067 R | −0,23 a +0,11 | −8,5 R | −0,166 R |
| USDJPY | 144 | 44 % | −0,083 R | −0,25 a +0,09 | −11,9 R | −0,180 R |
| **Los cinco** | **1.257** | **51 %** | **−0,020 R** | −0,07 a +0,03 | −25,8 R | — |

Sin agenda ni titulares: 1.338 operaciones, −0,020 R. **Las noticias no cambian el resultado y no hay ventaja demostrada.**

- **Efecto de los titulares:** NVDA, 22 días cambiados, +0,3 R (barajando las mismas noticias, el azar lo iguala o mejora el 48 % de las veces). Bitcoin, 15 días, +4,4 R (25 %). Oro y euro, ninguno. Yen, un día, +1,2 R (6 %).
- **Tras la apertura, el precio no sigue la noticia:** NVDA 49 % de 700 días; Hércules 46 % de 110; oro 50 %, euro 44 %, yen 48 %.

## Datos
- Precios de 1 min: NVDA (Alpaca), oro y divisas (OANDA, hasta el 11-dic-2026). Bitcoin: Binance, velas de 15 min y 1 h.
- Titulares: Google News y archivo de Yahoo para Bitcoin; unos 53.000 de NVIDIA, bolsa y Bitcoin, y 15.000 de oro y divisas.
- Agenda y sorpresa del dato de las 8:30: calendario de Investing hasta jun-2026; después, organismos oficiales y regla fija para ISM y confianza. Resultados de NVIDIA: SEC.
- Costos de ida y vuelta: NVDA 0,02 %, Bitcoin 0,1 %, oro 0,015 %, divisas 0,01 %.

## Límites
- Google no da la hora: solo se usan titulares hasta el día anterior, más el dato de las 8:30 y el movimiento de apertura. En vivo el bot sí lee la madrugada. Con hora exacta solo hay NVDA desde abr-2026: 115 días, 43 % a favor tras abrir.
- Leyó los titulares FinBERT (2019) o palabras de dirección, no Claude ni la IA del bot: un modelo actual ya sabe qué pasó. Una lectura mejor podría dar otro resultado; no se puede comprobar hacia atrás.
- El bot vivo no usa noticias en Bitcoin; aquí se probó qué pasaría.
- Umbrales de lectura **[fijado]** antes de ver los resultados.
- El autor no publica planes de oro, euro ni yen en 2026: se les aplica su método de NVDA.
