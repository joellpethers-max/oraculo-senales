"""Almacén de velas en CSV y utilidades de datos.

Twelve Data solo es accesible vía la herramienta MCP de Claude, que devuelve texto
`datetime;open;high;low;close;volume`. Para guardarlo:

    python scripts/datos.py guardar data/mercado/NVDA_1day.csv < salida.txt

Binance (BTC) se descarga directamente desde este script.
"""
import csv, json, os, sys, urllib.request, datetime as dt

CAMPOS = ["datetime", "open", "high", "low", "close", "volume"]


def leer(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [{k: (r[k] if k == "datetime" else float(r[k] or 0)) for k in CAMPOS} for r in csv.DictReader(f)]


def escribir(path, filas):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    filas = sorted({r["datetime"]: r for r in filas}.values(), key=lambda r: r["datetime"])
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        for r in filas:
            w.writerow({k: r[k] for k in CAMPOS})
    return filas


def parse_twelve(texto):
    """Acepta el texto de la herramienta MCP (con o sin envoltorio JSON {"result": ...})."""
    texto = texto.strip()
    if texto.startswith("{"):
        texto = json.loads(texto)["result"]
    filas = []
    for ln in texto.replace("\\n", "\n").splitlines():
        p = ln.strip().split(";")
        if len(p) < 5 or p[0] == "datetime":
            continue
        filas.append({"datetime": p[0], "open": float(p[1]), "high": float(p[2]), "low": float(p[3]),
                      "close": float(p[4]), "volume": float(p[5]) if len(p) > 5 and p[5] else 0.0})
    return filas


def guardar(path, texto):
    nuevas = parse_twelve(texto)
    if not nuevas:
        sys.exit("No se encontraron velas en la entrada")
    total = escribir(path, leer(path) + nuevas)
    print(f"{path}: +{len(nuevas)} velas, total {len(total)}, última {total[-1]['datetime']}")


def binance(symbol="BTCUSDT", interval="1h", limit=1000, start_ms=None, end_ms=None):
    url = f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    if start_ms:
        url += f"&startTime={start_ms}"
    if end_ms:
        url += f"&endTime={end_ms}"
    with urllib.request.urlopen(url, timeout=60) as r:
        k = json.load(r)
    return [{"datetime": dt.datetime.utcfromtimestamp(x[0] / 1000).strftime("%Y-%m-%d %H:%M:%S"),
             "open": float(x[1]), "high": float(x[2]), "low": float(x[3]), "close": float(x[4]),
             "volume": float(x[5])} for x in k]


def ny_a_utc_ms(fecha, hora="09:20"):
    """Milisegundos UTC de una hora de Nueva York (con horario de verano)."""
    from zoneinfo import ZoneInfo
    t = dt.datetime.strptime(f"{fecha} {hora}", "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("America/New_York"))
    return int(t.timestamp() * 1000)


def agrupar(filas, minutos):
    """Agrupa velas de 1 minuto en velas de N minutos (por hora de reloj)."""
    out, cur, key = [], None, None
    for r in filas:
        t = dt.datetime.strptime(r["datetime"], "%Y-%m-%d %H:%M:%S")
        k = t.replace(minute=(t.minute // minutos) * minutos, second=0)
        if k != key:
            if cur:
                out.append(cur)
            key = k
            cur = dict(r, datetime=k.strftime("%Y-%m-%d %H:%M:%S"))
        else:
            cur["high"] = max(cur["high"], r["high"]); cur["low"] = min(cur["low"], r["low"])
            cur["close"] = r["close"]; cur["volume"] += r["volume"]
    if cur:
        out.append(cur)
    return out


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "guardar":
        guardar(sys.argv[2], sys.stdin.read())
    else:
        sys.exit(__doc__)
