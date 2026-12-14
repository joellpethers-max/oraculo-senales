# Oráculo del blog: señales diarias

Este repositorio convierte las reglas del blog **Invertir en América** (invertirenamerica.blogspot.com, de Jesús Navarrete) en **una señal clara cada día de mercado a las 9:20 de Nueva York**. Después, a las 16:35, comprueba si esa señal habría ganado o perdido.

- `MANUAL.md`: las reglas del blog, destiladas, y cómo las aplica el código.
- `senales/AAAA-MM-DD.md`: la señal de cada día (NVDA, Bitcoin y Triángulos).
- `BITACORA.md` y `data/bitacora.csv`: el resultado de cada señal y la estadística acumulada.
- `PROCEDIMIENTO.md`: los pasos que sigue Claude cada día.
- El archivo completo del blog se guarda en un repositorio **privado** aparte; aquí solo quedan títulos y enlaces de los Oráculos.
- `scripts/`: `blog.py` (lectura del blog), `datos.py` (velas), `indicadores.py`, `senal.py` (señal) y `evaluar.py` (bitácora).
- `config.json`: capital, riesgo y parámetros fijados.

**Funcionamiento automático.**
- GitHub Actions vigila en continuo, cada 20 s, y notifica por ntfy.
- Si Claude no publica la señal, genera una de respaldo.
- Anota la bitácora al cierre.
- Respeta los festivos de la NYSE.

Claude añade lo que requiere criterio: leer el blog, clasificar las noticias (Hércules) y proponer cambios al manual.

**Importante.** Es una interpretación mecánica de un método que el autor aplica a criterio propio. No es asesoramiento financiero. No se envían órdenes. El propio reglamento del blog exige **≥ 65 % de acierto** en simulación antes de operar con dinero real, y la bitácora mide justo eso.

Ejemplo de prueba (11-dic-2026): `senales/ejemplo-2026-12-11.md`. Esa señal habría perdido 1R, mientras que el Plan #1 del blog, calculado con datos nocturnos, era comprar.
