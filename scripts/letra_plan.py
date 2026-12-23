"""Plan de la versión EN PRUEBA: las mismas fórmulas del manual, pero con el precio real de las 9:31 (U2.3). Funciones puras:
las usan igual el proceso en vivo (prueba.py) y la prueba con precios pasados (resultados en PRUEBA_METODO.md)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from indicadores import ema, sar, bollinger
from senal import ecosistema

# Reglas literales del blog que la señal oficial no aplica. Las marcadas [fijado] ponen número a algo que el blog no concreta.
REGLAS = {"inicio": "09:45",          # U27: no operar en el ruido 9:30-9:45
          "vela3": "todo",            # U3.3: asegurar el beneficio al cierre de la 3.a vela
          "no_perseguir_R": 1.0}      # aprobada el 14-dic-2026
UMBRAL_HERCULES = 1.0                 # [fijado] puntos % que NVDA debe separarse de SOXX para dar por propio un catalizador


def indicadores(diario):
    """diario: velas diarias (dict) ANTERIORES al día. Necesita 210 o más."""
    C = [v["close"] for v in diario]; H = [v["high"] for v in diario]; L = [v["low"] for v in diario]
    e = {n: ema(C, n) for n in (9, 20, 50, 200)}
    bu, bm, bl = bollinger(C)
    return {"ant": diario[-1], "e9": e[9][-1], "e20": e[20][-1], "e20p": e[20][-2], "e50": e[50][-1], "e200": e[200][-1],
            "sar": sar(H, L)[-1], "bu": bu[-1], "bm": bm[-1], "bl": bl[-1]}


def plan(i, p, hi, lo, stop_min_pct=0.3, stop_frac=0.1, entrelazado=2.0):
    """i: indicadores(); p: precio de las 9:31; hi/lo: máximo y mínimo del pre-mercado."""
    a = i["ant"]; H, L, C, O = a["high"], a["low"], a["close"], a["open"]
    eco, txt = ecosistema(C, i["sar"], i["e20"], i["e20p"], i["e50"], i["e200"], entrelazado)
    r = H - L; t = r / 3; rx = hi - lo if hi > lo else r; tx = rx / 3
    esc = [p + rx, p + 2 * tx, p + tx, p + t, p - t, H - t, H, i["bu"], i["bm"], i["bl"], i["e9"], i["e20"], i["e50"], i["e200"], i["sar"],
           C, O, L + t, L, p - tx, p - 2 * tx, p - rx, hi, lo]
    if eco == "transicion":
        return eco, txt, None
    s = 1 if eco == "positivo" else -1
    d = max(p * stop_min_pct / 100, r * stop_frac)
    pu = max(p, C) if s > 0 else min(p, C)
    nv = sorted([v for v in esc if s * (v - pu) > 0], key=lambda v: s * (v - pu))
    o1 = next((v for v in nv if s * (v - pu) >= d), pu + s * 1.5 * d)
    o2 = next((v for v in nv if s * (v - pu) >= 2 * d and s * (v - o1) >= .5 * d), max(pu + s * 3 * d, o1 + s * d, key=lambda z: s * z))
    return eco, txt, {"direccion": "largo" if s > 0 else "corto", "puerta": pu, "stop": pu - s * d, "objetivo1": o1, "objetivo2": o2}
