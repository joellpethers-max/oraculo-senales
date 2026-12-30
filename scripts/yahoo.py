"""Velas gratuitas de Yahoo Finance (pre-mercado 4:00-9:30 y sesión regular), en hora de Nueva York.

    python scripts/yahoo.py premercado AAAA-MM-DD   # guarda el pre-mercado de NVDA y el precio de las 9:20
"""
import json, os, sys, urllib.request, datetime as dt
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(__file__))
from datos import escribir, leer


LARGO = {"1d": "7d", "5d": "8d"}  # periodo de repuesto si el corto llega vacío


def velas(simbolo, intervalo="5m", rango="1d", prepost=True, ahora=None):
    """Devuelve solo velas CERRADAS. ahora: datetime NY sin tz (por defecto, la hora actual)."""
    def pide(r):
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{simbolo}?interval={intervalo}"
               f"&range={r}&includePrePost={'true' if prepost else 'false'}")
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as f:
            return json.load(f)["chart"]["result"][0]
    try: d = pide(rango)
    except Exception:
        if rango not in LARGO: raise
        d = {}
    if not d.get("timestamp") and rango in LARGO:  # 30-dic-2026, 11:19: Yahoo dejó vacíos los periodos cortos de los futuros, pero no los largos
        d = pide(LARGO[rango] if intervalo == "1m" else "1mo")
        T = d.get("timestamp") or []; dia_de = [dt.datetime.fromtimestamp(t, NY).date() for t in T]
        ultimos = set(sorted(set(dia_de))[-int(rango[:-1]):]); ok = sorted((i for i in range(len(T)) if dia_de[i] in ultimos), key=lambda i: T[i])
        q = d["indicators"]["quote"][0]; d["timestamp"] = [T[i] for i in ok]
        d["indicators"]["quote"][0] = {k: [q[k][i] for i in ok] for k in ("open", "high", "low", "close", "volume")}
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
    if simbolo == "GC=F":
        out = huecos_oro(out, minutos, ahora)
        return completar_oro(out, minutos, ahora) if minutos <= 30 else out
    if simbolo == "NVDA" and minutos <= 30: corregir_apertura(out, ahora)
    return completar(out, minutos, prepost, ahora) if simbolo == "NVDA" and minutos <= 30 else out


APERTURA = {}  # fecha -> apertura oficial de NVDA
EXTREMOS = {}  # fecha -> (máximo, mínimo) oficiales de NVDA


def corregir_apertura(out, ahora):
    """La vela de las 9:30 de Yahoo trae a menudo como apertura otro precio (28-dic-2026: 137,88 en vez de 138,66; en 20 días comparados, error mediano de 0,30 USD y hasta 1,44).
    La apertura de su gráfico DIARIO es la oficial y coincide con la «campana» del autor (mediana 0,06 USD). La de hoy se vuelve a pedir hasta las 9:45."""
    hoy, hm = ahora.date().isoformat(), ahora.strftime("%H:%M"); V = [v for v in out if v["datetime"][11:16] == "09:30"]
    if any(v["datetime"][:10] not in APERTURA for v in V) or (hoy not in APERTURA or hm < "09:45") and any(v["datetime"][:10] == hoy for v in V):
        try:
            u = "https://query1.finance.yahoo.com/v8/finance/chart/NVDA?interval=1d&range=3mo"
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r: d = json.load(r)["chart"]["result"][0]
            q = d["indicators"]["quote"][0]
            for ts, o, h, l in zip(d.get("timestamp") or [], q["open"], q["high"], q["low"]):
                f = dt.datetime.fromtimestamp(ts, NY).date().isoformat()
                if o: APERTURA[f] = o
                if h and l: EXTREMOS[f] = (h, l)
        except Exception as e:
            print("Apertura diaria de NVDA no disponible:", type(e).__name__, str(e)[:100])
    for v in V:
        o = APERTURA.get(v["datetime"][:10])
        if o: v["open"], v["high"], v["low"] = o, max(v["high"], o), min(v["low"], o)
        e = EXTREMOS.get(v["datetime"][:10])
        if e and v["datetime"][:10] < hoy:  # sesión ya cerrada: la primera vela también pierde a veces el extremo del día (28-dic-2026: 137,83 en vez de 137,71)
            v["high"], v["low"] = max(v["high"], e[0]), min(v["low"], e[1])


RESPALDO = set()  # símbolos cuyo precio reciente viene de otra fuente


def huecos_oro(out, n, ahora):
    """Yahoo pierde a veces horas enteras del oro en días de poco volumen (24-dic-2026: de 0:00 a 9:30). Se rellenan con PAXG escalado, solo en los últimos 7 días.
    Un hueco que termina a las 18:00 es el cierre normal del mercado y no se toca."""
    D = lambda x: dt.datetime.fromisoformat(x["datetime"]); utc = lambda s: s.replace(tzinfo=NY).astimezone(dt.timezone.utc); nuevas = []
    for a, b in zip(out, out[1:]):
        x, y = D(a), D(b); h = (y - x).total_seconds() / 60 - n
        if y < ahora - dt.timedelta(days=7) or h < max(30, n) or h > 1380 or y.strftime("%H:%M") in ("18:00", "17:00"): continue
        try:
            from datos import binance
            P = {}; ini, fin = utc(x - dt.timedelta(minutes=20 * n)), utc(y + dt.timedelta(minutes=20 * n))
            while ini < fin:
                q = binance("PAXGUSDT", "1h" if n == 60 else f"{n}m", 1000, start_ms=int(ini.timestamp() * 1000))
                for v in q: P[dt.datetime.fromisoformat(v["datetime"]).replace(tzinfo=dt.timezone.utc).astimezone(NY).replace(tzinfo=None)] = v
                if len(q) < 1000: break
                ini = dt.datetime.fromisoformat(q[-1]["datetime"]).replace(tzinfo=dt.timezone.utc) + dt.timedelta(minutes=n)
            Q = sorted(v["close"] / P[D(v)]["close"] for v in out[-1500:] if D(v) in P)
            if len(Q) < 5: continue
            k = Q[len(Q) // 2]
            N = [{"datetime": t.strftime("%Y-%m-%d %H:%M:%S"), **{c: v[c] * k for c in ("open", "high", "low", "close")}, "volume": 0.} for t, v in P.items() if x + dt.timedelta(minutes=n) <= t and t + dt.timedelta(minutes=n) <= y and t.hour != 17]
            nuevas += N; print(f"Oro: hueco de Yahoo del {x} al {y} rellenado con {len(N)} velas de PAXG")
        except Exception as e:
            print("Oro: hueco sin rellenar:", str(e)[:120])
    return sorted(out + nuevas, key=lambda v: v["datetime"]) if nuevas else out


def con_gld(out, n, ahora, ult):
    """Minutos que faltan del oro con GLD (fondo de oro, en tiempo real en Yahoo), escalado a las últimas velas comunes. [] si no llega.
    Medido el 24, 28, 29 y 30-dic-2026 de 9:45 a 12:00: error mediano de 0,21 USD y máximo de 1,37; con PAXG, 0,63 y 3,29."""
    try: G = {v["datetime"]: v for v in velas("GLD", f"{n}m", "5d", True, ahora)}
    except Exception as e: print("GLD no disponible:", str(e)[:100]); return []
    Q = sorted(v["close"] / G[v["datetime"]]["close"] for v in out[-30:] if v["datetime"] in G)
    fin = (ahora - dt.timedelta(minutes=3 * n)).strftime("%Y-%m-%d %H:%M:%S")
    if len(Q) < 5 or not G or max(G) < fin: return []
    k = Q[len(Q) // 2]; u = ult.strftime("%Y-%m-%d %H:%M:%S")
    return [{"datetime": t, **{a: v[a] * k for a in ("open", "high", "low", "close")}, "volume": 0.} for t, v in sorted(G.items()) if t > u]


def completar_oro(out, n, ahora):
    """El futuro del oro llega siempre unos 10 min tarde: los minutos que faltan se completan con GLD y, si no llega, con PAXG (token de oro, Binance) escalado a su último precio.
    Medido del 18 al 23-dic-2026: desvío típico 0,08 % a las 10 h, y menos de 0,16 % el 95 % de las veces."""
    RESPALDO.discard("GC=F")
    if not out: return out
    ult = dt.datetime.fromisoformat(out[-1]["datetime"]); falta = (ahora - ult).total_seconds() / 60
    if falta <= (3 if n == 1 else 20) + n or falta > 1440: return out
    N = con_gld(out, n, ahora, ult)
    if N:
        if falta > 20 + n: RESPALDO.add("GC=F"); print(f"Oro atrasado en Yahoo (último {ult}): {len(N)} velas de GLD")
        return out + N
    try:
        from datos import binance
        utc = lambda t: t.replace(tzinfo=NY).astimezone(dt.timezone.utc); ny = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).astimezone(NY).replace(tzinfo=None)
        P = []; ini = int(utc(ult - dt.timedelta(minutes=30 * n)).timestamp() * 1000)
        for _ in range(2):  # 1440 min como mucho
            b = binance("PAXGUSDT", f"{n}m", 1000, start_ms=ini)
            P += b
            if len(b) < 1000: break
            ini = int(dt.datetime.fromisoformat(b[-1]["datetime"]).replace(tzinfo=dt.timezone.utc).timestamp() * 1000) + n * 60000
        P = [(ny(x["datetime"]), x) for x in P]
        O = {x["datetime"]: x["close"] for x in out[-60:]}; Q = sorted(O[t] / x["close"] for t, x in ((str(t), x) for t, x in P) if t in O)
        if len(Q) < 5 or (ahora - P[-1][0]).total_seconds() > (15 + 2 * n) * 60: return out
        k = Q[len(Q) // 2]  # proporción mediana de las últimas velas comunes
        N = [{"datetime": t.strftime("%Y-%m-%d %H:%M:%S"), **{a: x[a] * k for a in ("open", "high", "low", "close")}, "volume": 0.} for t, x in P if t > ult and t + dt.timedelta(minutes=n) <= ahora]
        if N and falta > 20 + n: RESPALDO.add("GC=F"); print(f"Oro atrasado en Yahoo (último {ult}): {len(N)} velas de PAXG")
        return out + N
    except Exception as e:
        print("Oro atrasado y PAXG no disponible:", str(e)[:120]); return out


def completar(out, n, prepost, ahora):
    """Si Yahoo se queda atrás más de 10 min en NVDA, añade lo que falte con los DATOS de Alpaca (nunca órdenes).
    sip: todas las bolsas con 15 min de retraso; iex: el último cuarto de hora."""
    import mercado
    f, hm = ahora.strftime("%Y-%m-%d"), ahora.strftime("%H:%M"); ult = out[-1]["datetime"] if out else ""
    tope = min(ahora, ahora.replace(hour=16, minute=0, second=0, microsecond=0)); ini = "04:00" if prepost else "09:30"
    if not mercado.abierto(f) or hm < ("04:20" if prepost else "09:40") or ult >= (tope - dt.timedelta(minutes=10 + n)).strftime("%Y-%m-%d %H:%M:%S"):
        return out
    try:
        import nocturna
        a = dt.datetime.fromisoformat(f"{f} {ini}").replace(tzinfo=NY); z = ahora.replace(tzinfo=NY); m = z - dt.timedelta(minutes=16); V = {}
        for x, y, feed in ((a, min(m, z), "sip"), (max(a, m - dt.timedelta(minutes=1)), z, "iex")):
            for b in nocturna.barras(x, y, feed) if y > x else []:
                V.setdefault(dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY).replace(tzinfo=None), b)
        G = {}
        for t in sorted(V):
            k = t.replace(minute=t.minute // n * n, second=0); b = V[t]
            if k.strftime("%Y-%m-%d %H:%M:%S") <= ult or k + dt.timedelta(minutes=n) > ahora: continue
            g = G.setdefault(k, {"datetime": k.strftime("%Y-%m-%d %H:%M:%S"), "open": b["o"], "high": b["h"], "low": b["l"], "close": b["c"], "volume": 0.})
            g["high"] = max(g["high"], b["h"]); g["low"] = min(g["low"], b["l"]); g["close"] = b["c"]; g["volume"] += b["v"]
        if G: print(f"Yahoo atrasado (último {ult}): {len(G)} velas añadidas de Alpaca")
        return [x for x in out if x["datetime"][:10] == f or n * len(out) > 960 or not G] + [G[k] for k in sorted(G)]
    except Exception as e:
        print("Yahoo atrasado y Alpaca no disponible:", str(e)[:120]); return out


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
