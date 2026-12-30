# Procedimiento diario (lo ejecuta Claude en la tarea programada)

Repositorios: `joellpethers-max/oraculo-senales` (público, en `/home/user/oraculo-senales`) y `joellpethers-max/oraculo-blog` (privado, solo para el archivo completo del blog, en `/home/user/oraculo-blog`). Si no existe, se conecta con `add_repo` y se clona. Antes de empezar, `git pull`.
Las horas son de Nueva York. **Al usuario se le dan las horas en SU hora: UTC−3** (NY + 2 h en invierno de EE. UU., NY + 1 h en verano de EE. UU.). `FECHA` = hoy (AAAA-MM-DD).
Twelve Data admite como máximo **8 consultas por minuto**. Si salta el límite, se espera al minuto siguiente con Monitor; nunca se repite en bucle.

## A. Señal de las 9:20 (lunes a viernes)

0. **Si ya existe `data/diario/FECHA/senal.json` con `"origen": "respaldo automático..."`** (Claude llegó después de las 9:27 NY), **no se regenera la señal**: el vigilante ya la está aplicando. Solo se añade el "Contexto" (blog y noticias) a `senales/FECHA.md`. Si el triaje encuentra un Hércules en contra, se avisa por ntfy con el título "Aviso de Claude", sin cambiar el plan.
0a. **Señal principal de NVDA desde el 28-dic-2026: el Oráculo (`ORACULO.md`)**, que sale solo a las 9:31 desde `prueba.yml`. A las 9:20 Claude prepara lo que ese proceso lee y lo sube **antes de las 9:30**: `noticias.json` (con `bloques`) y `nocturna.json`. Comprobar `config.json` → `oraculo.resultados_nvda` con FMP (`earnings-company`, NVDA) y corregir la fecha si cambió. Comprobar que `prueba.yml` está corriendo; si no, `gh workflow run prueba.yml -R joellpethers-max/oraculo-senales --ref main`. La señal de `senal.py` para NVDA se sigue generando solo como comparación: al usuario se le da la del Oráculo.
0a-bis. **Guardia 24/7** (`btc.yml`, `scripts/guardia.py`): Bitcoin, blog y arranque de los vigilantes. Comprobar que hay una ejecución en marcha; si no, `gh workflow run btc.yml -R joellpethers-max/oraculo-senales --ref main`.
0b. **Vigilante en marcha:** `gh run list -R joellpethers-max/oraculo-senales --workflow vivo.yml --status in_progress` y `--status queued`. Si no hay ninguno, lanzarlo con `gh workflow run vivo.yml -R joellpethers-max/oraculo-senales --ref main` (los crons de GitHub pueden no llegar; cada turno lanza el siguiente él mismo).
1. **¿Hay mercado hoy?** Si es festivo de la NYSE, solo se hacen los pasos de Bitcoin y del blog, y se avisa de que no hay sesión.
2. **Blog:** `python3 scripts/blog.py`, luego leer `data/blog/nuevas.md`.
   - Resumir en 3 a 6 viñetas lo que aporta cada entrada nueva: reglas, niveles, cambios en el método.
   - Si una entrada **cambia o añade una regla** (el usuario pidió el 24-dic-2026 que el bot se actualice con lo nuevo del blog): si la regla es literal y tiene números suficientes, programarla, probarla con el historial, anotarla en `ORACULO.md` con fecha y enlace, y avisar al usuario de qué cambió. Si es ambigua o le falta un número, **no inventarlo**: preguntarle. Nunca se tocan el riesgo del 1 %, el techo de capital ni "solo señal" sin su aprobación expresa.
3. **Datos de NVDA:** Twelve Data `get_time_series` con NVDA, 1day y outputsize 5. Guardar con
   `python3 scripts/datos.py guardar data/mercado/NVDA_1day.csv` (pasando el texto por stdin con un heredoc).
4. **Pre-mercado:** `python3 scripts/yahoo.py premercado FECHA`. Guarda las velas de 5 minutos desde las 4:00, la Lechuga (máximo), el Barrido (mínimo) y el precio de la última vela cerrada en `premercado.json`. Si Yahoo falla, usar como respaldo FMP `aftermarket-quote` (media de bid y ask), que solo da el precio.
5. **Noticias (Unidad 2):** Twelve Data `get_company_news` de NVDA, más la agenda macro de la semana (`https://nfs.faireconomy.media/ff_calendar_thisweek.json`, solo eventos USD de impacto alto).
   - Clasificar cada titular de Mundo 1 (ayer 14:00–23:59) y Mundo 2 (hoy 00:01–09:20) como **propio**, **común** o **ruido**.
   - Escribir `data/diario/FECHA/noticias.json`:
     `{"hercules": "SI"|"NO", "direccion": "alcista"|"bajista"|null, "propio": [...], "comun": [...], "ruido": [...], "macro_hoy": [...], "bloques": {"propio": 1|0|-1, "comun": 1|0|-1, "ruido": 1|0|-1}}`
     `bloques` = sentido de cada grupo (1 alcista, −1 bajista, 0 neutro o dudoso). Hércules = SI o los tres iguales **fijan la dirección** del ticket principal.
   - `ruido` incluye el sentimiento general, no solo artículos de opinión: el 28-dic-2026 el autor puso el No Fundamento en negativo con el VIX en +15 %, y Claude lo dejó en 0.
   - **Hércules = SI** solo con un fundamento propio que separe a NVDA de su sector. En la duda, **NO**.
5a. **Noticias de oro** (pedido por el usuario el 24-dic-2026): leer las noticias de las últimas 20 h y escribir, **antes de las 9:30**, `data/diario/FECHA/noticias_multi.json`:
     `{"XAUUSD": {"dir": "alcista|bajista|neutral", "fuerte": true|false, "motivo": "..."}}`
     `dir` = efecto sobre el precio del oro. `fuerte` solo con un hecho nuevo y confirmado que mueva el precio por sí solo (banco central, dato, guerra); opinión, análisis técnico o hecho ya descontado = `false`. En la duda, `neutral` y `false`. Una fuerte en contra anula la señal.
   - **Contado del oro:** después de escribir ese archivo, pedir a Twelve Data `get_time_series` XAU/USD, 15min, outputsize 24, y pasarlo a `python3 scripts/ajuste_oro.py FECHA`. Añade `"ajuste"` y el bot lo usa. Si no se hace, queda la fórmula (el 30-dic-2026 se desvió unos 8 USD).
6. **Señal:** `python3 scripts/senal.py FECHA`. Genera `senales/FECHA.md` y `data/diario/FECHA/senal.json`.
7. **Añadir a `senales/FECHA.md`** una sección **"Contexto"** con:
   - las viñetas del blog;
   - los datos macro del día, con la regla: **no entrar desde 5 minutos antes hasta 15 minutos después de un dato de impacto alto**.
8. `git add -A && git commit -m "Señal FECHA" && git push`. **Tiene que estar subido antes de las 9:35 NY**: el vigilante de GitHub Actions lee `senal.json` desde el repositorio.
   Después, `python3 scripts/ntfy.py senal FECHA` envía la señal al móvil (tema de ntfy en el secreto `NTFY_TEMA` / `config_privado.json`, nunca en el repositorio).
9. **Responder al usuario** en español, en pocas líneas:
   - la decisión de NVDA (COMPRAR / VENDER EN CORTO / NO OPERAR), con gatillo, stop, objetivos y acciones;
   - la decisión de BTC;
   - los triángulos nuevos;
   - lo nuevo del blog;
   - un recordatorio: es una interpretación mecánica, en estudio, y no es asesoramiento.

### Contexto de mercado (añadido el 23-dic-2026; solo informa, no cambia la señal)
Antes de escribir `noticias.json`, ejecutar `python3 scripts/contexto.py FECHA`: sector (SOXX, XSD), bonos, petróleo, futuros, dólar, sesión posterior al cierre (16:00–20:00) y titulares generales. Los titulares deciden qué buscar; Hércules se decide leyendo la noticia, no el titular. Después de `yahoo.py premercado`, ejecutar `python3 scripts/nocturna.py FECHA`: máximo y mínimo de 21:00 a 04:00 NY y distancia a los récords del pre-mercado. Se usa `sip` (Nasdaq y NYSE Arca); `boats` es solo contraste.
- Validación del 23-dic-2026 contra 18 valores publicados por el blog en 11 noches: 8 iguales al centavo y 12 a 5 centavos o menos. **El minuto de las 21:00 se cuenta** (corregido el 28-dic-2026: así lo mide el autor); no quitar picos a mano.
- Clave de datos en los secretos de red del entorno. Solo `data.alpaca.markets`; **nunca** los servidores de órdenes de Alpaca.

## B. Evaluación de las 16:35 (lunes a viernes)

1. `git pull`: trae `vivo.json` y `vivo_1m.csv` del vigilante. Si falta `vivo_1m.csv`, usar Twelve Data `get_time_series` con NVDA, 5min, de 09:30 a 16:00, y guardarlo en `data/diario/FECHA/nvda_5min.csv`. Comprobar que el resultado de `evaluar.py` coincide con los eventos de `vivo.json`: salen del mismo motor.
2. Twelve Data con NVDA, 1day y outputsize 1. Guardar en `data/mercado/NVDA_1day.csv`.
2b. **Oro:** si en `data/prueba/FECHA_multi.json` hay entrada y la salida está vacía, o existe el aviso "sin precio", faltó el precio: recalcular con `zonas.gestion` y las velas completas, corregir la bitácora y decírselo al usuario.
3. `python3 scripts/evaluar.py FECHA` para NVDA de hoy. Después, `python3 scripts/evaluar.py DIA_HABIL_ANTERIOR` para el BTC de ayer, que ya tiene 24 h.
4. **Comparación con el blog:** si ya salió el Oráculo de hoy (última línea de `data/blog/oraculos.jsonl`, tras ejecutar `scripts/blog.py`), añadir a `senales/FECHA.md` una sección **"Resultado"** con:
   - qué hizo nuestra señal;
   - qué decía el Plan #1 del blog;
   - qué pasó en el mercado.
5. Triángulos: Twelve Data 1week con outputsize 1 para AMD, AVGO, MU, TSM, AAPL, MSFT y TSLA (7 consultas; esperar 1 minuto si hace falta). Guardar cada uno en `data/mercado/<SIM>_1week.csv`.
5b. **Comparar el Oráculo propio con el publicado:** `data/oraculo/FECHA.json` (tabla, dirección y tickets) frente a la entrada del día. Anotar en `ORACULO.md` si coincidió la dirección, y revisar la fórmula si la tabla se separa más de 0,10 USD.
6. `git add -A && git commit -m "Evaluación FECHA" && git push`. Si `vivo.json` ya contiene `"bitacora"`, el vigilante ya anotó el día y envió el resumen: **no se reenvía**. En ese caso solo se añade la comparación con el blog. Si no lo contiene, `python3 scripts/ntfy.py resumen FECHA`.
7. **Responder al usuario** con:
   - el resultado del día en R y en USD (NVDA: `data/oraculo/bitacora.csv`);
   - el acumulado de `BITACORA.md`: acierto frente al 65 % exigido y R total;
   - el aviso: con menos de 30 operaciones, la muestra no demuestra nada.

## D. Aprendizaje continuo (pedido por el usuario el 24-dic-2026)
Se hace con cada entrada nueva del blog (A.2) y se repasa **los viernes en la sección B** (si es festivo, la sesión siguiente).
1. **Buscar** reglas nuevas o cambiadas en las entradas y vídeos de la semana. Comparar con las tablas de `ORACULO.md` para no repetir pruebas.
2. **Escribir la regla antes de probarla**, con enlace y con sus números. Lo que el blog no dé se marca **[fijado]** y no se ajusta después de ver el resultado.
3. **Probarla** con costos, separando 2021-24 de 2025-26 (`oraculo-blog/data/blog/prueba_estrategia/noticias5/LEEME.md`).
4. **Decidir:** regla literal y completa → se programa aunque no mejore, y se dice cuánto cambia el resultado. Ambigua o que solo es una interpretación nuestra → no se programa salvo que mejore en los dos periodos; si hay duda, se pregunta.
5. **Anotar siempre** en `ORACULO.md`, también lo rechazado, y contar al usuario qué cambió.
6. **Alerta 95 %:** contar los días nuevos de `alerta95` en `data/oraculo/bitacora.csv`. Con 60 días nuevos con alerta calculada se decide; antes, no.

No se buscan combinaciones hasta que el pasado salga en positivo: eso no predice el futuro. Nunca se promete beneficio. El dinero real no se plantea sin el 65 % de acierto en 900 operaciones que pide el autor.
**EURUSD y USDJPY:** retirados del bot el 25-dic-2026 a petición del usuario.

## C. En vivo (GitHub Actions, sin Claude)
| Flujo | Cuándo | Qué hace |
|---|---|---|
| `vivo.yml` → `scripts/bucle.py` | Dos turnos: 8:40–12:35 y 12:30–16:05 NY | Revisa cada **20 s** NVDA (Yahoo, 1 min, solo velas cerradas) y BTC (Binance, cada 60 s). Notifica cada evento al instante y guarda en git las velas usadas en cada decisión. |
| `vigilante.yml` | Cada 5–10 min en horario de mercado | **Respaldo**: solo actúa si el continuo no está corriendo. |
| `btc.yml` | Cada 15 min, 24/7 | Plan de BTC fuera del horario del continuo. |

Automatismos sin Claude:
- **Festivos y cierres anticipados** de la NYSE (`config.json` → `mercado`): no se opera; si la sesión cierra a las 13:00, se queda plano a las 12:45.
- **Señal de respaldo**: si a las **9:27 NY** no hay señal, el vigilante la genera con la misma regla (Hércules = NO) y la notifica con el prefijo "[Respaldo automático]".
- **Bitácora y resumen automáticos** al final de la sesión (`evaluar.py` + `ntfy.py resumen`), incluido el BTC del día anterior.
- **Oráculo del blog**: aviso en cuanto se publica.

## Reglas permanentes
- **Nunca** enviar órdenes ni conectar un bróker. Solo señal y bitácora.
- No inventar datos. Si falta un dato, la señal lo dice; con datos insuficientes, la decisión es NO OPERAR.
- Cambios de reglas: solo los que publique el blog, según el paso A.2. Cualquier otro parámetro, con aprobación del usuario.
