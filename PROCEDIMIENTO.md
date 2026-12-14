# Procedimiento diario (lo ejecuta Claude en la tarea programada)

Repositorios: `joellpethers-max/oraculo-senales` (público, en `/home/user/oraculo-senales`) y `joellpethers-max/oraculo-blog` (privado, solo para el archivo completo del blog, en `/home/user/oraculo-blog`). Si no existe, se conecta con `add_repo` y se clona. Antes de empezar, `git pull`.
Las horas son de Nueva York. **Al usuario se le dan las horas en SU hora: UTC−3** (NY + 2 h en invierno de EE. UU., NY + 1 h en verano de EE. UU.). `FECHA` = hoy (AAAA-MM-DD).
Twelve Data admite como máximo **8 consultas por minuto**. Si salta el límite, se espera al minuto siguiente con Monitor; nunca se repite en bucle.

## A. Señal de las 9:20 (lunes a viernes)

1. **¿Hay mercado hoy?** Si es festivo de la NYSE, solo se hacen los pasos de Bitcoin y del blog, y se avisa de que no hay sesión.
2. **Blog:** `python3 scripts/blog.py`, luego leer `data/blog/nuevas.md`.
   - Resumir en 3 a 6 viñetas lo que aporta cada entrada nueva: reglas, niveles, cambios en el método.
   - Si una entrada **cambia una regla** del MANUAL, proponer el cambio al usuario. **No se edita `MANUAL.md` ni `config.json` sin su aprobación**, para que la bitácora mida siempre la misma regla.
3. **Datos de NVDA:** Twelve Data `get_time_series` con NVDA, 1day y outputsize 5. Guardar con
   `python3 scripts/datos.py guardar data/mercado/NVDA_1day.csv` (pasando el texto por stdin con un heredoc).
4. **Pre-mercado:** `python3 scripts/yahoo.py premercado FECHA`. Guarda las velas de 5 minutos desde las 4:00, la Lechuga (máximo), el Barrido (mínimo) y el precio de la última vela cerrada en `premercado.json`. Si Yahoo falla, usar como respaldo FMP `aftermarket-quote` (media de bid y ask), que solo da el precio.
5. **Noticias (Unidad 2):** Twelve Data `get_company_news` de NVDA, más la agenda macro de la semana (`https://nfs.faireconomy.media/ff_calendar_thisweek.json`, solo eventos USD de impacto alto).
   - Clasificar cada titular de Mundo 1 (ayer 14:00–23:59) y Mundo 2 (hoy 00:01–09:20) como **propio**, **común** o **ruido**.
   - Escribir `data/diario/FECHA/noticias.json`:
     `{"hercules": "SI"|"NO", "direccion": "alcista"|"bajista"|null, "propio": [...], "comun": [...], "ruido": [...], "macro_hoy": [...]}`
   - **Hércules = SI** solo con un fundamento propio que separe a NVDA de su sector. En la duda, **NO**.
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

## B. Evaluación de las 16:35 (lunes a viernes)

1. `git pull`: trae `vivo.json` y `vivo_1m.csv` del vigilante. Si falta `vivo_1m.csv`, usar Twelve Data `get_time_series` con NVDA, 5min, de 09:30 a 16:00, y guardarlo en `data/diario/FECHA/nvda_5min.csv`. Comprobar que el resultado de `evaluar.py` coincide con los eventos de `vivo.json`: salen del mismo motor.
2. Twelve Data con NVDA, 1day y outputsize 1. Guardar en `data/mercado/NVDA_1day.csv`.
3. `python3 scripts/evaluar.py FECHA` para NVDA de hoy. Después, `python3 scripts/evaluar.py DIA_HABIL_ANTERIOR` para el BTC de ayer, que ya tiene 24 h.
4. **Comparación con el blog:** si ya salió el Oráculo de hoy (última línea de `data/blog/oraculos.jsonl`, tras ejecutar `scripts/blog.py`), añadir a `senales/FECHA.md` una sección **"Resultado"** con:
   - qué hizo nuestra señal;
   - qué decía el Plan #1 del blog;
   - qué pasó en el mercado.
5. Triángulos: Twelve Data 1week con outputsize 1 para AMD, AVGO, MU, TSM, AAPL, MSFT y TSLA (7 consultas; esperar 1 minuto si hace falta). Guardar cada uno en `data/mercado/<SIM>_1week.csv`.
6. `git add -A && git commit -m "Evaluación FECHA" && git push`, y luego `python3 scripts/ntfy.py resumen FECHA`.
7. **Responder al usuario** con:
   - el resultado del día en R y en USD;
   - el acumulado de `BITACORA.md`: acierto frente al 65 % exigido y R total;
   - el aviso: con menos de 30 operaciones, la muestra no demuestra nada.

## C. En vivo (GitHub Actions, sin Claude)
`.github/workflows/vigilante.yml` ejecuta `scripts/vigilante.py` cada 5 minutos de 9:35 a 11:30 NY y cada 10 minutos hasta las 15:55. Notifica por ntfy: entrada, objetivo 1, stop o break-even, objetivo 2, plano y "sin gatillo". También avisa cuando el blog publica su Oráculo. Usa `scripts/motor.py`, el mismo motor que la bitácora.

## Reglas permanentes
- **Nunca** enviar órdenes ni conectar un bróker. Solo señal y bitácora.
- No inventar datos. Si falta un dato, la señal lo dice; con datos insuficientes, la decisión es NO OPERAR.
- No cambiar parámetros sin aprobación del usuario.
