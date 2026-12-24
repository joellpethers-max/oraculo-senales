# Versiones en prueba

Corre sola en GitHub (`prueba.yml`), sin Claude y al lado de la señal oficial, que **no cambia**. Solo simula: nunca envía órdenes. Resultado diario en `PRUEBA.md`.

## Versión ZONAS (la que avisa desde el 24-dic-2026)
Todo a la vez, y solo en un nivel exacto (`scripts/zonas.py`):
1. **Dirección:** ecosistema diario (U3.1). Sin dirección clara, no se opera. Noticias: Hércules en contra, no se opera. Récord repetido en contra (22-dic-2026), no se opera, si hay datos de la noche.
2. **Zona:** el precio toca un nivel (a 0,15 % o menos) en las 3 últimas velas de 15 min, lo respeta y la entrada queda a 0,5 % o menos **[fijado]**. Largos en soporte; cortos en resistencia. Niveles: máximo, mínimo, cierre y tercios de ayer; máximo, mínimo y 4:00 del pre-mercado; noche; EMA 20/50/200, bandas y SAR diarios; EMA 50 de 15 min.
3. **Confirmación:** cruce de la EMA 3 con la 9 en 15 min, o doji libélula/lápida, en esa zona.
4. **No entrar:** en zona zombie (entre las EMA 20 y 50 de 15 min, o pegado a la 20), fuera de Bollinger, con otro nivel pegado delante, antes de las 9:45, ni cerca de un dato fuerte.
5. **Salida:** stop en el extremo de la mecha; mitad en la siguiente zona y stop a la entrada; vela de salida o doji contrario con ganancia; como mucho 3 velas de 15 min.

**Bitcoin en zonas** (`scripts/btc_zonas.py`): misma entrada en niveles de 24 h, día anterior, mes y EMA 50/200 de 1 h. Stop detrás de la zona; el stop móvil de un tercio se activa solo al llegar a la siguiente zona. Se anota **sin avisos**.

| Prueba (R media por operación, con costos) | 2021–2024 | 2025–2026 |
|---|---|---|
| **NVDA, todo y solo en zonas** | 71 op. · 38 % · −0,19 R | 29 op. · 48 % · +0,09 R |
| NVDA, solo cruce 3/9 en cualquier sitio | 371 op. · 50 % · −0,03 R | 181 op. · 46 % · −0,06 R |
| NVDA, solo cruce 3/9 pegado a la zona | 158 op. · 50 % · −0,06 R | 118 op. · 52 % · +0,02 R |
| Bitcoin, regla oficial | 206 op. · 56 % · +0,02 R | 91 op. · 47 % · −0,05 R |
| **Bitcoin, todo y solo en zonas** | 176 op. · 30 % · −0,27 R | 84 op. · 24 % · −0,31 R |

**Lectura:** no demuestra ventaja. En NVDA, 100 operaciones en 6 años son pocas y el total es negativo (−10,5 R). En Bitcoin empeora la regla oficial en los dos periodos.

Límites: no hay archivo de titulares antiguos. Para las noticias se usó el Hércules del propio autor en los 36 días que lo publicó y, en el resto, que NVDA se separara 2 puntos de SOXX. Datos fuertes: solo los de calendario fijo (ISM, confianza del consumidor) y la Fed. Noche: desde sep-2024. No se programaron la Ley Quero, las notas de Milton ni las lecturas fractales, porque el autor las decide a ojo, ni promediar pérdidas, porque choca con la Ley del 1 %.

## Oro, EURUSD, USDJPY y Nasdaq (desde el 24-dic-2026)
`scripts/multi.py`: mismas reglas que NVDA, con aviso de entrada y de salida. El autor no publica planes de estos mercados: se les aplica su método de NVDA. **[fijado]** Las distancias se escalan con el rango diario de cada mercado, y el día va de 18:00 a 17:00 de Nueva York. Noticia fuerte en contra (IA gratuita sobre titulares de las últimas 20 h): no se opera, pero desde el 28-dic-2026 solo si el precio se ha movido en ese sentido al menos un 1 % escalado al mercado **[fijado]**; el 24-dic dos titulares flojos anularon oro y euro. Si Claude leyó las noticias a las 9:20 (`noticias_multi.json`), manda su lectura y no hace falta esa confirmación. Datos: futuros y divisas de Yahoo; el oro se pasa a contado (error de unos 3 USD). Si el futuro se atrasa más de 20 min, se usa PAXG (Binance) escalado, y el aviso lo dice. Desde el 24-dic-2026 el Nasdaq se anota pero no avisa: el usuario pidió oro, Bitcoin, NVIDIA, euro y yen.

| Prueba 2021–2026 con fondos equivalentes, solo en zonas (cuenta de 5.000 USD, sin titulares) | Operaciones | Acierto | Resultado |
|---|---|---|---|
| Oro (GLD) | 113 | 58 % | +64 USD |
| Nasdaq (QQQ) | 139 | 50 % | +58 USD |
| Euro (FXE, 436 días con datos) | 21 | 38 % | −24 USD |
| Yen (FXY, 790 días con datos) | 62 | 48 % | −19 USD |

Ninguno demuestra ventaja: los intervalos incluyen el cero.

---
# Versión anterior, sin exigir zona (se anota sin avisar)

## En qué se diferencia de la señal oficial
| Regla del blog | Señal oficial | Versión en prueba |
|---|---|---|
| U2.3, Oráculo a las 9:31 | Precio de las 9:20 | Precio real de las 9:31 |
| U27, no operar en el ruido 9:30–9:45 | Entra desde las 9:35 | Entra desde las 9:45 |
| U3.3, asegurar beneficio al cierre de la 3.ª vela | No | Cierra lo que quede en la 3.ª vela de 5 min si va ganando |
| Dato económico fuerte (5 min antes a 15 después) | Solo aviso | No entra |
| U27, no sostener ante la Fed | No | Cierra a las 13:55 los días de decisión |
| U2.2, noticias y Hércules | Claude; si no llega, sin revisar | IA gratuita, y además NVDA debe separarse 1 punto de SOXX **[fijado]** |

Ecosistema, puerta, stop, objetivos, tamaño (1 % y 2.500 USD por disparo) y seguimiento con la EMA 9 son iguales.

## Prueba con precios pasados
1.500 días, del 4-ene-2021 al 22-dic-2026, velas de 1 minuto. R = lo que se arriesga en cada operación. Costo supuesto: 0,02 % ida y vuelta. Se eligió con 2021–2024 y se confirmó con 2025–2026. No incluye noticias ni datos económicos.

| Versión | 2021–2024: operaciones · acierto · media | 2025–2026: operaciones · acierto · media |
|---|---|---|
| Oficial | 427 · 53 % · −0,12 R | 191 · 57 % · −0,05 R |
| **En prueba** | 375 · 65 % · +0,05 R | 179 · 60 % · −0,08 R |
| En prueba con velas de 15 min | 301 · 60 % · −0,03 R | 140 · 62 % · −0,02 R |
| Con cruce EMA 3/9, sin 3.ª vela | 314 · 62 % · +0,05 R | 149 · 56 % · −0,07 R |
| Entrar con doji de 5 min | 99 · 27 % · −0,39 R | 45 · 33 % · −0,16 R |

**Lectura:** la versión en prueba acierta más, pero **no demuestra que gane dinero**: en el periodo de confirmación pierde un poco y los márgenes de error incluyen el cero.

- **Dojis (U3.2):** no se usan para entrar, por el resultado de la tabla.
- **Coincidencia de récords (22-dic-2026):** en 569 noches coincidió 265 veces y acertó la dirección del día el 53 %, casi como una moneda. No se usa.
- **Bitcoin, trailing de un tercio (U27):** 297 operaciones, sin mejora clara frente a la regla actual. No se cambia.

## Clave de la IA gratuita
Las noticias y el blog los lee una IA gratuita si existe el secreto `GROQ_API_KEY` o `GEMINI_API_KEY` (Settings → Secrets and variables → Actions). Sin clave, todo lo demás funciona, los avisos dicen "Noticias: SIN revisar" y Hércules queda en NO.
