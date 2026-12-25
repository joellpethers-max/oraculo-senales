"""Datos de contexto que cita el Oráculo del blog. Gratis (Yahoo Finance). SOLO INFORMA: no cambia la señal.

    python3 scripts/contexto.py AAAA-MM-DD   # guarda data/diario/FECHA/contexto.json y lo resume
"""
import concurrent.futures as cf, datetime as dt, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yahoo import NY, RAIZ, velas

MERCADO = {"SOXX": "Semiconductores (SOXX)", "XSD": "Semiconductores (XSD)", "SPY": "S&P 500 (SPY)", "QQQ": "Nasdaq 100 (QQQ)",
           "AMD": "AMD", "MU": "Micron", "AVGO": "Broadcom", "TSM": "TSMC",
           "NQ=F": "Futuro Nasdaq", "ES=F": "Futuro S&P", "^TNX": "Bono EE. UU. 10 años (%)", "^VIX": "VIX",
           "CL=F": "Petróleo WTI", "BZ=F": "Petróleo Brent", "DX-Y.NYB": "Dólar (DXY)", "GC=F": "Oro", "BTC-USD": "Bitcoin",
           "^N225": "Nikkei", "^KS11": "KOSPI"}
BUSQUEDAS = ["NVDA", "Nvidia", "SOXX", "semiconductor export controls", "chip stocks", "stock market today"]
CLAVE = re.compile(r"nvidia|nvda|chip|semicon|export|tariff|china|taiwan|tsmc|micron|broadcom|\bamd\b|fed\b|pce|gdp|cpi|inflation|treasury|"
                   r"yield|oil|hormuz|iran|stock futures|wall street|nasdaq|data center", re.I)


def pedir(url):
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(r, timeout=20) as f:
        return json.load(f)


def variacion(simbolo, fecha):
    """Último precio (incluye fuera de horario) frente al cierre del último día anterior a FECHA."""
    s = urllib.parse.quote(simbolo)
    base = f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?"
    d = pedir(base + "interval=1d&range=10d")["chart"]["result"][0]
    zona = dt.timezone(dt.timedelta(seconds=d["meta"]["gmtoffset"]))
    cierres = [(dt.datetime.fromtimestamp(t, zona).strftime("%Y-%m-%d"), c)
               for t, c in zip(d["timestamp"], d["indicators"]["quote"][0]["close"]) if c]
    # Yahoo a veces deja vacía la vela diaria de ayer: el último precio regular la completa.
    m = d["meta"]; ult = dt.datetime.fromtimestamp(m["regularMarketTime"], zona).strftime("%Y-%m-%d")
    if ult < fecha and ult > max((x[0] for x in cierres if x[0] < fecha), default=""):
        cierres.append((ult, m["regularMarketPrice"]))
    prev = max(x for x in cierres if x[0] < fecha)
    i = pedir(base + "interval=5m&range=2d&includePrePost=true")["chart"]["result"][0]
    puntos = [(t, c) for t, c in zip(i["timestamp"], i["indicators"]["quote"][0]["close"]) if c]
    t, precio = puntos[-1]
    hora = dt.datetime.fromtimestamp(t, NY)
    fresco = dt.datetime.fromtimestamp(t, zona).strftime("%Y-%m-%d") >= fecha
    return {"precio": round(precio, 3), "hora_ny": hora.strftime("%Y-%m-%d %H:%M"), "cierre_previo": round(prev[1], 3),
            "fecha_cierre_previo": prev[0], "cambio_pct": round((precio / prev[1] - 1) * 100, 2) if fresco else None,
            "dato_de_hoy": fresco}


def fuera_de_hora(fecha, simbolo="NVDA"):
    """Sesión posterior al cierre (16:00-20:00) del último día con velas anterior a FECHA."""
    v = [x for x in velas(simbolo, "5m", "5d", True) if x["datetime"][:10] < fecha and x["datetime"][11:16] >= "16:00"]
    if not v:
        return None
    dia = v[-1]["datetime"][:10]
    v = [x for x in v if x["datetime"][:10] == dia]
    hi, lo = max(v, key=lambda x: x["high"]), min(v, key=lambda x: x["low"])
    return {"dia": dia, "maximo": round(hi["high"], 2), "hora_maximo": hi["datetime"][11:16], "minimo": round(lo["low"], 2),
            "hora_minimo": lo["datetime"][11:16], "ultimo": round(v[-1]["close"], 2), "hora_ultimo": v[-1]["datetime"][11:16],
            "velas": len(v), "nota": "el corte de las 20:00 del blog es el último precio de esta sesión; aproximado si la última vela es anterior a las 19:55"}


def inicio_noticias(ahora):
    """Mundo 1 empieza a las 14:00 de la sesión anterior (Unidad 2). El lunes, o tras un festivo, entra así todo lo acumulado desde entonces (Postal del 17-jun-2026)."""
    import mercado
    return dt.datetime.combine(dt.date.fromisoformat(mercado.dia_habil_anterior(ahora.date().isoformat())), dt.time(14, 0), NY)


def google(q, desde):
    """Titulares de Google Noticias publicados desde `desde`, en su orden de importancia."""
    import re, xml.etree.ElementTree as ET
    from email.utils import parsedate_to_datetime
    dias = max(1, (dt.datetime.now(NY).date() - desde.date()).days)
    u = "https://news.google.com/rss/search?" + urllib.parse.urlencode(dict(q=f"{q} when:{dias}d", hl="en-US", gl="US", ceid="US:en"))
    for espera in (3, 8, None):  # Google rechaza a ratos las peticiones seguidas (429)
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as f: x = f.read()
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or espera is None: raise
            time.sleep(espera)
    out = []
    for n in ET.fromstring(x).findall(".//item"):
        h = parsedate_to_datetime(n.findtext("pubDate")).astimezone(NY); medio = n.findtext("source") or ""
        if h >= desde: out.append({"hora_ny": h.strftime("%Y-%m-%d %H:%M"), "medio": medio, "titulo": re.sub(r"\s+-\s+[^-]+$", "", n.findtext("title")), "enlace": n.findtext("link")})
    return out


def titulares(ahora=None):
    desde = inicio_noticias(ahora or dt.datetime.now(NY))
    vistos, out, G = set(), [], []
    for q in ("Nvidia", "semiconductor export controls", "stock market"):  # Yahoo solo da lo último (el 25-dic-2026, 3 horas): Google cubre el resto de la ventana
        try: G.append([x for x in google(q, desde) if CLAVE.search(x["titulo"])])
        except Exception as ex: out.append({"error": f"Google {q}: {str(ex)[:100]}"})
    for q in BUSQUEDAS:
        try:
            d = pedir("https://query1.finance.yahoo.com/v1/finance/search?quotesCount=0&newsCount=20&q=" + urllib.parse.quote(q))
        except Exception as ex:
            out.append({"error": f"{q}: {ex}"}); continue
        for n in d.get("news", []):
            h = dt.datetime.fromtimestamp(n["providerPublishTime"], NY)
            if n["title"] in vistos or h < desde or not CLAVE.search(n["title"]):
                continue
            vistos.add(n["title"])
            out.append({"hora_ny": h.strftime("%Y-%m-%d %H:%M"), "medio": n.get("publisher"), "titulo": n["title"], "enlace": n.get("link")})
    err = [x for x in out if "error" in x]; out = sorted((x for x in out if "error" not in x), key=lambda x: x["hora_ny"], reverse=True); n = 0
    G = [g[i] for i in range(100) for g in G if i < len(g)]  # por turnos, en el orden de importancia de Google
    otros = []
    for x in G:
        if x["titulo"] not in vistos: vistos.add(x["titulo"]); otros.append(x)
    out = out[:max(20, 40 - len(otros))]; out += otros[:40 - len(out)]  # la IA lee 40 [fijado: al menos la mitad para cada fuente si hay bastantes]
    return sorted(out, key=lambda x: x["hora_ny"], reverse=True) + err


def main(fecha):
    def uno(s):
        try: return s, variacion(s, fecha)
        except Exception as ex: return s, {"error": str(ex)[:120]}
    with cf.ThreadPoolExecutor(6) as ex:
        m = {s: {"nombre": MERCADO[s], **d} for s, d in ex.map(uno, MERCADO)}
    try: post = fuera_de_hora(fecha)
    except Exception as ex: post = {"error": str(ex)[:120]}
    c = {"generado_ny": dt.datetime.now(NY).strftime("%Y-%m-%d %H:%M"), "mercado": m, "posterior_al_cierre": post,
         "sesion_nocturna": "ver nocturna.json (scripts/nocturna.py)", "titulares": titulares()}
    carpeta = os.path.join(RAIZ, "data/diario", fecha); os.makedirs(carpeta, exist_ok=True)
    json.dump(c, open(os.path.join(carpeta, "contexto.json"), "w"), ensure_ascii=False, indent=1)
    for s, d in m.items():
        print(f"{d['nombre']}: " + (d.get("error") or f"{d['precio']} ({d['cambio_pct']}% vs {d['cierre_previo']} del {d['fecha_cierre_previo']}; {d['hora_ny']})"))
    print("Posterior al cierre:", post)
    for n in c["titulares"][:45]: print(n.get("hora_ny", "")[5:], "|", n.get("medio"), "|", n.get("titulo") or n.get("error"))


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
