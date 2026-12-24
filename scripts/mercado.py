"""Calendario de la NYSE (festivos y cierres anticipados) desde config.json."""
import json, os, datetime as dt

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(RAIZ, "config.json")))["mercado"]


def abierto(fecha):
    d = dt.date.fromisoformat(fecha)
    return d.weekday() < 5 and fecha not in M["festivos_nyse"]


def horas(fecha):
    """(limite_entrada, plano) de la sesión. En cierre anticipado (13:00) se acorta la ventana."""
    if fecha in M["cierre_anticipado_13h"]:
        return "11:30", "12:45"  # «cerrar antes de las 12:45» (27-nov y 24-dic-2026)
    return "11:30", "15:55"


def fin_sesion(fecha):
    """Minuto en que cierra la sesión regular: 16:00, o 13:00 con cierre anticipado."""
    return 780 if fecha in M["cierre_anticipado_13h"] else 960


def dia_habil_anterior(fecha):
    d = dt.date.fromisoformat(fecha) - dt.timedelta(days=1)
    while not abierto(d.isoformat()):
        d -= dt.timedelta(days=1)
    return d.isoformat()


AGENDA = os.path.join(RAIZ, "data/prueba/agenda_semana.json"); _fallo = [0.]


def agenda_semana(fecha, ahora=None):
    """Datos económicos de la semana de `fecha`. La fuente gratuita limita las consultas (error 429) y solo trae una semana (domingo a sábado):
    se guarda una copia y se renueva cada 6 h; si no responde, vale la copia de esa misma semana. Sin la semana correcta falla, y sin agenda no se opera."""
    import time, urllib.request
    s = lambda x: (dt.date.fromisoformat(x[:10]) + dt.timedelta(days=1)).isocalendar()[:2]
    sirve = lambda E: any(s(e["date"]) == s(fecha) for e in E); t = ahora or time.time(); c = {}
    if os.path.exists(AGENDA):
        try: c = json.load(open(AGENDA))
        except ValueError: c = {}
    copia = c.get("eventos") if sirve(c.get("eventos") or []) else None
    if copia and t - c["leido"] < 6 * 3600: return copia
    try:
        if t - _fallo[0] < 150: raise RuntimeError("agenda: se espera antes de volver a pedirla")
        r = urllib.request.Request("https://nfs.faireconomy.media/ff_calendar_thisweek.json", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(r, timeout=20) as f: E = json.load(f)
        if not sirve(E): raise ValueError(f"la agenda económica no trae la semana del {fecha}")
    except Exception:
        if t - _fallo[0] >= 150: _fallo[0] = t
        if copia: return copia
        raise
    E = [{k: e.get(k) for k in ("date", "country", "impact", "title")} for e in E]
    os.makedirs(os.path.dirname(AGENDA), exist_ok=True); json.dump({"leido": t, "eventos": E}, open(AGENDA, "w"), ensure_ascii=False)
    return E


def pausa_btc(t_utc):
    """Bitcoin: fuera del mercado desde el cierre del viernes (16:00 NY) hasta el domingo a las 18:00 NY (Postal 003 y volumen del 18-oct-2026).
    Solo impide entrar; una posición ya abierta sigue con su stop y sus objetivos."""
    from zoneinfo import ZoneInfo
    t = t_utc.replace(tzinfo=dt.timezone.utc).astimezone(ZoneInfo("America/New_York")); d, m = t.weekday(), t.hour * 60 + t.minute
    return d == 5 or (d == 4 and m >= 960) or (d == 6 and m < 1080)
