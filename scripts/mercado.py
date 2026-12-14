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
