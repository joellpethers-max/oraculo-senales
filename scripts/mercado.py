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
        return "11:30", "12:55"
    return "11:30", "15:55"


def dia_habil_anterior(fecha):
    d = dt.date.fromisoformat(fecha) - dt.timedelta(days=1)
    while not abierto(d.isoformat()):
        d -= dt.timedelta(days=1)
    return d.isoformat()


def pausa_btc(t_utc):
    """Bitcoin: fuera del mercado desde el cierre del viernes (16:00 NY) hasta el domingo a las 18:00 NY (Postal 003 y volumen del 18-oct-2026).
    Solo impide entrar; una posición ya abierta sigue con su stop y sus objetivos."""
    from zoneinfo import ZoneInfo
    t = t_utc.replace(tzinfo=dt.timezone.utc).astimezone(ZoneInfo("America/New_York")); d, m = t.weekday(), t.hour * 60 + t.minute
    return d == 5 or (d == 4 and m >= 960) or (d == 6 and m < 1080)
