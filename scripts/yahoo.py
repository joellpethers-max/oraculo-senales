"""Velas gratuitas de Yahoo Finance (pre-mercado 4:00-9:30 y sesión regular), en hora de Nueva York.

    python scripts/yahoo.py premercado AAAA-MM-DD   # guarda el pre-mercado de NVDA y el precio de las 9:20
"""
import json, os, sys, urllib.request, datetime as dt
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(__file__))
from datos import escribir, leer


def velas(simbolo, intervalo="5m", rango="1d", prepost=True, ahora=None):
    """Devuelve solo velas CERRADAS. ahora: datetime NY sin tz (por defecto, la hora actual)."""
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{simbolo}?interval={intervalo}"
           f"&range={rango}&includePrePost={'true' if prepost else 'false'}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    minutos = {"1m": 1, "2m": 2, "5m": 5, "15m": 15, "30m": 30, "60m": 60}[intervalo]
    ahora = ahora or dt.datetime.now(NY).replace(tzinfo=None)
    out = []
    for i, ts in enumerate(d.get("timestamp") or []):
        t = dt.datetime.fromtimestamp(ts, NY).replace(tzinfo=None)
        if t.second or t + dt.timedelta(minutes=minutos) > ahora:  # punto en vivo o vela sin cerrar
            continue
        if None in (q["open"][i], q["high"][i], q["low"][i], q["close"][i]):
            continue
        out.append({"datetime": t.strftime("%Y-%m-%d %H:%M:%S"), "open": q["open"][i], "high": q["high"][i],
                    "low": q["low"][i], "close": q["close"][i], "volume": float(q["volume"][i] or 0)})
    return out


def diario(simbolo="NVDA", hasta=None):
    """Añade a data/mercado/<SIM>_1day.csv los días que falten (sesión regular), sin tocar los existentes.
    hasta: solo días anteriores a esta fecha (la vela de hoy aún no está cerrada)."""
    ruta = os.path.join(RAIZ, f"data/mercado/{simbolo}_1day.csv")
    previas = leer(ruta)
    tengo = {x["datetime"][:10] for x in previas}
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{simbolo}?interval=1d&range=1mo"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    nuevas = []
    for i, ts in enumerate(d.get("timestamp") or []):
        f = dt.datetime.fromtimestamp(ts, NY).strftime("%Y-%m-%d")
        if f in tengo or (hasta and f >= hasta) or None in (q["open"][i], q["close"][i]):
            continue
        nuevas.append({"datetime": f, "open": round(q["open"][i], 4), "high": round(q["high"][i], 4), "low": round(q["low"][i], 4),
                       "close": round(q["close"][i], 4), "volume": float(q["volume"][i] or 0)})
    if nuevas:
        escribir(ruta, previas + nuevas)
    return [x["datetime"] for x in nuevas]


def premercado(fecha, simbolo="NVDA"):
    v = [x for x in velas(simbolo, "5m", "1d", True) if x["datetime"][:10] == fecha and "04:00" <= x["datetime"][11:16] < "09:30"]
    if not v:
        raise SystemExit("Yahoo no devolvió velas de pre-mercado para " + fecha)
    carpeta = os.path.join(RAIZ, "data/diario", fecha)
    os.makedirs(carpeta, exist_ok=True)
    escribir(os.path.join(carpeta, "premercado_5m.csv"), v)
    hi = max(v, key=lambda x: x["high"]); lo = min(v, key=lambda x: x["low"])
    info = {"precio": round(v[-1]["close"], 2), "hora": (dt.datetime.strptime(v[-1]["datetime"], "%Y-%m-%d %H:%M:%S") + dt.timedelta(minutes=5)).strftime("%H:%M"),
            "fuente": "Yahoo Finance 5m (pre-mercado)", "apertura_4am": round(v[0]["open"], 2),
            "maximo": round(hi["high"], 2), "hora_maximo": hi["datetime"][11:16],
            "minimo": round(lo["low"], 2), "hora_minimo": lo["datetime"][11:16], "velas": len(v)}
    json.dump(info, open(os.path.join(carpeta, "premercado.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "premercado":
        premercado(sys.argv[2])
    else:
        sys.exit(__doc__)
