"""Sesión nocturna de NVDA (21:00-04:00 NY) desde el servidor de DATOS de Alpaca. Solo lectura: nunca envía órdenes. SOLO INFORMA.

    python3 scripts/nocturna.py AAAA-MM-DD   # la noche que termina a las 04:00 de esa fecha

Las claves NO están aquí: el proxy del entorno las pone en las peticiones a data.alpaca.markets.
"""
import datetime as dt, json, os, sys, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yahoo import NY, RAIZ

SERVIDOR = "https://data.alpaca.markets"          # nunca api.alpaca.markets (órdenes)
CABECERAS = {"APCA-API-KEY-ID": os.environ.get("ALPACA_ID", "PKDUMMY0000000000000"),
             "APCA-API-SECRET-KEY": os.environ.get("ALPACA_SECRETO", "x" * 40)}


def barras(ini, fin, feed, simbolo="NVDA"):
    out, pag = [], None
    while True:
        p = {"timeframe": "1Min", "start": ini.isoformat(), "end": fin.isoformat(), "feed": feed, "limit": 10000, "adjustment": "raw"}
        if pag: p["page_token"] = pag
        r = urllib.request.Request(f"{SERVIDOR}/v2/stocks/{simbolo}/bars?" + urllib.parse.urlencode(p), headers=CABECERAS)
        with urllib.request.urlopen(r, timeout=30) as f:
            d = json.load(f)
        out += d.get("bars") or []
        pag = d.get("next_page_token")
        if not pag: return out


def noche(fecha, feed):
    f = dt.date.fromisoformat(fecha)
    ini = dt.datetime.combine(f - dt.timedelta(days=1), dt.time(21, 0), NY)
    fin = dt.datetime.combine(f, dt.time(4, 0), NY) - dt.timedelta(seconds=1)
    v = barras(ini, fin, feed)
    if not v: return {"feed": feed, "velas": 0}
    h = lambda x: dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(NY).strftime("%H:%M")
    hi, lo = max(v, key=lambda x: x["h"]), min(v, key=lambda x: x["l"])
    aviso = [k for k, x in (("maximo", hi), ("minimo", lo)) if h(x) == "21:00"]   # el primer minuto trae picos sueltos
    resto = [x for x in v if h(x) != "21:00"] or v
    return {"feed": feed, "dudoso_por_primer_minuto": aviso, "maximo_sin_21_00": max(x["h"] for x in resto),
            "minimo_sin_21_00": min(x["l"] for x in resto), "apertura": v[0]["o"], "hora_apertura": h(v[0]), "maximo": hi["h"], "hora_maximo": h(hi),
            "minimo": lo["l"], "hora_minimo": h(lo), "cierre": v[-1]["c"], "velas": len(v), "volumen": sum(x["v"] for x in v)}


def corregir(r, tope=.01):
    """Precio suelto: si un extremo de sip se aleja más del 1 % [fijado] del de Blue Ocean, vale el de Blue Ocean. 28-dic-2026: 142,10 a las 21:05 con la vela abriendo y cerrando en 139,4.
    En las 14 noches anteriores con las dos fuentes, la mayor diferencia fue de 1,14 USD: no cambia ninguna."""
    s, b = r.get("sip") or {}, r.get("boats") or {}
    if not s.get("velas") or b.get("velas", 0) < 60: return
    for k, x in (("maximo_sin_21_00", 1), ("minimo_sin_21_00", -1)):
        if x * (s[k] - b[k]) > tope * b[k]:
            s.setdefault("corregido", {})[k] = s[k]; s[k] = b[k]


def main(fecha):
    r = {}
    for feed in ("sip", "boats"):                 # sip: Nasdaq y NYSE Arca; boats: Blue Ocean
        try: r[feed] = noche(fecha, feed)
        except urllib.error.HTTPError as ex: r[feed] = {"feed": feed, "error": f"HTTP {ex.code}: {ex.read()[:160].decode(errors='replace')}"}
        except Exception as ex: r[feed] = {"feed": feed, "error": str(ex)[:160]}
    corregir(r)
    pm = os.path.join(RAIZ, "data/diario", fecha, "premercado.json")
    if os.path.exists(pm) and r["sip"].get("velas"):   # "Coincidencia de Récords" del blog (22-dic-2026): se muestra la distancia, sin decidir nada
        p = json.load(open(pm))
        r["coincidencia_records"] = {"distancia_maximos": round(abs(r["sip"]["maximo"] - p["maximo"]), 2),
                                     "distancia_minimos": round(abs(r["sip"]["minimo"] - p["minimo"]), 2),
                                     "nota": "el blog pide que el récord se repita; no da tolerancia. Solo informa"}
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if any(x.get("velas") for x in r.values()):
        c = os.path.join(RAIZ, "data/diario", fecha); os.makedirs(c, exist_ok=True)
        json.dump(r, open(os.path.join(c, "nocturna.json"), "w"), ensure_ascii=False, indent=1)
    return r


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
