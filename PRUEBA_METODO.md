# Versión en prueba, al pie de la letra (NVDA)

Corre sola en GitHub (`prueba.yml`), sin Claude y al lado de la señal oficial, que **no cambia**. Solo simula: nunca envía órdenes. Resultado diario en `PRUEBA.md`.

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
