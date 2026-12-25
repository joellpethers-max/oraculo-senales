"""Señal diaria según el Manual (ver MANUAL.md). Uso:

    python scripts/senal.py AAAA-MM-DD

Lee:
  data/mercado/NVDA_1day.csv                  velas diarias (sesión regular)
  data/diario/FECHA/premercado.json           {"precio": 127.31, "hora": "09:18"}
  data/diario/FECHA/noticias.json             triaje de noticias (Unidad 2.2), lo escribe Claude
  data/mercado/<SIM>_1week.csv / _1month.csv  para los Triángulos
Escribe data/diario/FECHA/senal.json y senales/FECHA.md
"""
import json, math, os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
from indicadores import ema, sma, bollinger, sar, macd, doji_t
from datos import leer, binance, ny_a_utc_ms

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(RAIZ, "config.json")))


def r2(x):
    return None if x is None else round(x, 2)


def cargar_json(p, defecto=None):
    return json.load(open(p)) if os.path.exists(p) else defecto


def tamano(capital, riesgo_pct, techo, precio, d):
    """Tamaño orientativo con la distancia puerta-stop; el definitivo se recalcula en la entrada (motor.tamano_real)."""
    riesgo = capital * riesgo_pct / 100
    n = math.floor(riesgo / d) if d > 0 else 0
    if n and n * d >= riesgo:  # pérdida estrictamente por debajo del 1 %
        n -= 1
    n = min(n, math.floor(techo / precio))
    return {"acciones": n, "riesgo_usd": round(n * d, 2), "capital_usd": round(n * precio, 2)}


def ecosistema(precio, sar_v, e20, e20_prev, e50, e200, umbral_pct):
    """Unidad 3.1: SAR vs EMA 20; EMAs entrelazadas -> Sidelines."""
    medias = [e20, e50, e200]
    if None not in medias and (max(medias) - min(medias)) / precio * 100 < umbral_pct:
        return "transicion", f"EMAs 20/50/200 entrelazadas (spread {(max(medias)-min(medias))/precio*100:.2f}% < {umbral_pct}%)"
    if sar_v < precio and precio > e20 and e20 >= e20_prev:
        return "positivo", "SAR debajo del precio y precio sobre EMA 20 ascendente"
    if sar_v > precio and precio < e20:
        return "negativo", "SAR encima del precio y precio bajo EMA 20"
    return "transicion", "SAR y EMA 20 no coinciden en dirección"


def plan(direccion, puerta, d, escalera, precio_ref, cap, plano="15:55"):
    s = 1 if direccion == "largo" else -1
    stop = puerta - s * d
    niveles = sorted([v for v in escalera.values() if v is not None and s * (v - puerta) > 0], key=lambda v: s * (v - puerta))
    o1 = next((v for v in niveles if s * (v - puerta) >= d), puerta + s * 1.5 * d)
    o2 = next((v for v in niveles if s * (v - puerta) >= 2 * d and s * (v - o1) >= 0.5 * d), max(puerta + s * 3 * d, o1 + s * d, key=lambda x: s * x))
    techo = cap["techo_capital_usd"] * cap.get("fraccion_por_disparo", 1)
    t = tamano(cap["capital_usd"], cap["riesgo_por_operacion_pct"], techo, precio_ref, d)
    x = dict(CFG["nvda"].get("ejecucion", {}))
    x.update(riesgo_max_usd=cap["capital_usd"] * cap["riesgo_por_operacion_pct"] / 100, techo_disparo_usd=techo)
    lim = x.get("no_perseguir_R")
    return {"direccion": direccion,
            "gatillo": f"vela de 5 min que CIERRE {'por encima' if s > 0 else 'por debajo'} de {puerta:.2f} entre 9:35 y 11:30"
                       + (f", sin pasar de {puerta + s * lim * d:.2f} (no se persigue: si cierra más lejos o más allá del O1, se espera retroceso)" if lim else ""),
            "puerta": r2(puerta), "stop": r2(stop), "objetivo1": r2(o1), "objetivo2": r2(o2),
            "riesgo_por_accion": r2(d), **t, "ejecucion": x,
            "gestion": (f"Stop por CIERRE de vela de {x.get('stop_por_cierre_min', 5)} min al otro lado de {stop:.2f}. "
                        f"En Objetivo 1 cerrar la mitad y subir el stop a la entrada (break-even); el resto sale en Objetivo 2 "
                        f"o si una vela de 5 min cierra al otro lado de la EMA {x.get('trailing_ema', 9)} (trailing). "
                        f"Acciones recalculadas en la entrada con el riesgo real (< 1 %) y como mucho {techo:,.0f} USD por disparo. Plano a las {plano} NY.")}


def nvda(fecha, carpeta):
    c = CFG["nvda"]
    velas = [v for v in leer(os.path.join(RAIZ, "data/mercado/NVDA_1day.csv")) if v["datetime"][:10] < fecha]
    if len(velas) < 210:
        raise SystemExit(f"Hacen falta ≥210 velas diarias previas a {fecha}; hay {len(velas)}")
    O = [v["open"] for v in velas]; H = [v["high"] for v in velas]; L = [v["low"] for v in velas]; C = [v["close"] for v in velas]
    ant = velas[-1]
    e = {n: ema(C, n) for n in (3, 9, 20, 50, 200)}
    bu, bm, bl = bollinger(C)
    sr = sar(H, L)
    ml, ms = macd(C)
    pm = cargar_json(os.path.join(carpeta, "premercado.json"), {})
    p = pm.get("precio") or ant["close"]
    rango = ant["high"] - ant["low"]
    tercio = rango / 3                       # Tercio Oficial (rango del día anterior)
    pm_hi, pm_lo = pm.get("maximo"), pm.get("minimo")
    if pm_hi and pm_lo and pm_hi > pm_lo:     # Tercio Extendido (rango del pre-mercado), como en el Oráculo del blog
        rango_ext = pm_hi - pm_lo
        base_ext = "pre-mercado"
    else:
        rango_ext = rango
        base_ext = "día anterior (sin pre-mercado)"
    t_ext = rango_ext / 3
    eco, eco_txt = ecosistema(ant["close"], sr[-1], e[20][-1], e[20][-2], e[50][-1], e[200][-1], c["umbral_entrelazado_pct"])
    escalera = {
        "Giro extremo superior (+100% rango ext.)": p + rango_ext, "+66% (2 tercios ext.)": p + 2 * t_ext, "+33% (1 tercio ext.)": p + t_ext,
        "Apertura + Tercio Oficial": p + tercio, "Apertura - Tercio Oficial": p - tercio,
        "Zona superior tercio oficial (máx - 1/3)": ant["high"] - tercio, "Máximo T-1": ant["high"],
        "Banda Bollinger superior": bu[-1], "Media Bollinger (SMA20)": bm[-1], "Banda Bollinger inferior": bl[-1],
        "EMA 9": e[9][-1], "EMA 20": e[20][-1], "EMA 50": e[50][-1], "EMA 200": e[200][-1], "SAR": sr[-1],
        "Cierre T-1": ant["close"], "Apertura T-1": ant["open"],
        "Zona inferior tercio oficial (mín + 1/3)": ant["low"] + tercio, "Mínimo T-1": ant["low"],
        "-33% (1 tercio ext.)": p - t_ext, "-66% (2 tercios ext.)": p - 2 * t_ext, "Giro extremo inferior (-100% rango ext.)": p - rango_ext,
    }
    radares = {}
    if pm_hi and pm_lo:
        escalera["Lechuga (máximo pre-mercado)"] = pm_hi
        escalera["Barrido (mínimo pre-mercado)"] = pm_lo
        pos = (p - pm_lo) / (pm_hi - pm_lo) * 100 if pm_hi > pm_lo else 50
        zona = "Zona de Venta Activa (tercio inferior)" if pos < 33.3 else "Zona de Compra Activa (tercio superior)" if pos > 66.7 else "Zona de Equilibrio"
        radares["radar_2_3"] = f"Precio al {pos:.1f}% del rango del pre-mercado ({pm_lo:.2f}–{pm_hi:.2f}): {zona}"
        perf_lo, perf_hi = ant["low"] - pm_lo, pm_hi - ant["high"]
        if 0 < perf_lo <= 0.10 and p > ant["low"]:
            radares["radar_1_mandinga"] = f"Mandinga ALCISTA: barrió el mínimo T-1 por {perf_lo:.2f} (≤ 0,10) y fue absorbido"
        elif 0 < perf_hi <= 0.10 and p < ant["high"]:
            radares["radar_1_mandinga"] = f"Mandinga BAJISTA: barrió el máximo T-1 por {perf_hi:.2f} (≤ 0,10) y fue rechazado"
        else:
            radares["radar_1_mandinga"] = "Sin señal Mandinga estricta"
    umbral = p * c["umbral_alerta95_pct"] / 100
    alertas = []
    for nombre in ("Cierre T-1", "Máximo T-1", "Mínimo T-1", "SAR", "EMA 20", "Banda Bollinger inferior", "Banda Bollinger superior",
                   "Lechuga (máximo pre-mercado)", "Barrido (mínimo pre-mercado)"):
        v = escalera.get(nombre)
        if v is not None and abs(p - v) <= umbral:
            alertas.append({"nivel": nombre, "valor": r2(v), "sesgo": "alcista" if p >= v else "bajista", "distancia": r2(p - v)})
    pctb = (p - bl[-1]) / (bu[-1] - bl[-1]) * 100 if bu[-1] != bl[-1] else None
    noticias = cargar_json(os.path.join(carpeta, "noticias.json"), {})
    hercules = noticias.get("hercules", "NO")
    herc_dir = noticias.get("direccion")
    d = max(p * c["stop_min_pct"] / 100, rango * c["stop_frac_rango"])
    cap = {"capital_usd": CFG["capital_usd"], "riesgo_por_operacion_pct": CFG["riesgo_por_operacion_pct"], "techo_capital_usd": CFG["techo_capital_usd"],
           "fraccion_por_disparo": CFG.get("fraccion_por_disparo", 1)}
    import mercado
    plano = mercado.horas(fecha)[1]
    largo = plan("largo", max(p, ant["close"]), d, escalera, p, cap, plano)
    corto = plan("corto", min(p, ant["close"]), d, escalera, p, cap, plano)
    motivo = []
    if eco == "positivo":
        decision, p1, p2 = "COMPRAR (largo)", largo, corto
    elif eco == "negativo":
        decision, p1, p2 = "VENDER EN CORTO", corto, largo
    else:
        decision, p1, p2 = "NO OPERAR (Sidelines)", None, None
        motivo.append("Unidad 3.1: ecosistema en transición → Sidelines obligatorio")
    if p1 and hercules == "SI" and herc_dir and ((herc_dir == "alcista") != (p1["direccion"] == "largo")):
        decision, p1, p2 = "NO OPERAR (Sidelines)", None, None
        motivo.append("Hércules encendido en contra del ecosistema: catalizador propio contradice la tabla")
    contra = [a for a in alertas if p1 and (a["sesgo"] == "alcista") != (p1["direccion"] == "largo")]
    if contra:
        motivo.append("Atención: Alerta 95% en contra del plan (" + ", ".join(a["nivel"] for a in contra) + ") → esperar el gatillo sin anticiparse")
    return {
        "activo": "NVDA", "fecha": fecha, "decision": decision, "motivos": motivo,
        "datos": {"dia_previo": ant["datetime"][:10], "apertura_T1": ant["open"], "maximo_T1": ant["high"], "minimo_T1": ant["low"], "cierre_T1": ant["close"],
                  "premercado": p, "hora_premercado": pm.get("hora"), "gap": r2(p - ant["close"]), "gap_pct": r2((p / ant["close"] - 1) * 100),
                  "rango_T1": r2(rango), "tercio": r2(tercio), "pctB": r2(pctb),
                  "premercado_max": pm_hi, "hora_max": pm.get("hora_maximo"), "premercado_min": pm_lo, "hora_min": pm.get("hora_minimo"),
                  "rango_ext": r2(rango_ext), "tercio_ext": r2(t_ext), "base_tercio_ext": base_ext, "fuente_premercado": pm.get("fuente"),
                  "macd": r2(ml[-1]), "macd_senal": r2(ms[-1]), "doji_T1": doji_t(ant["open"], ant["high"], ant["low"], ant["close"])},
        "ecosistema": {"estado": eco, "detalle": eco_txt},
        "hercules": {"estado": hercules, "direccion": herc_dir, "propio": noticias.get("propio", []), "comun": noticias.get("comun", []), "ruido": noticias.get("ruido", [])},
        "alertas95": alertas, "radares": radares,
        "escalera": {k: r2(v) for k, v in sorted(escalera.items(), key=lambda kv: -(kv[1] or 0))},
        "plan1": p1, "plan2_contingencia": p2,
    }


def ny_ms(x):
    return int(dt.datetime.strptime(x["datetime"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def btc(fecha):
    """Call de Bitcoin: estructura 1H y 3D con EMA 50/200 y SAR, vela mensual y regla del tercio."""
    fin = ny_a_utc_ms(fecha, "09:20")  # solo velas cerradas antes de la señal
    h1 = [x for x in binance("BTCUSDT", "1h", 1000, end_ms=fin) if ny_ms(x) + 3600_000 <= fin]
    d3 = binance("BTCUSDT", "3d", 300, end_ms=fin)
    mes = binance("BTCUSDT", "1M", 3, end_ms=fin)
    def estado(v):
        C = [x["close"] for x in v]; s = sar([x["high"] for x in v], [x["low"] for x in v])
        e50, e200 = ema(C, 50)[-1], ema(C, 200)[-1]
        p = C[-1]
        if s[-1] < p and p > e50:
            st = "positivo"
        elif s[-1] > p and p < e50:
            st = "negativo"
        else:
            st = "transicion"
        return {"estado": st, "precio": r2(p), "ema50": r2(e50), "ema200": r2(e200), "sar": r2(s[-1])}
    e1, e3 = estado(h1), estado(d3)
    # Clase del 2-dic-2026: «Alineación Bajista Total: precio < EMA 20 < MA 50 < MA 200» en 1 h (y al revés para comprar). [fijado] las tres como EMA.
    C1 = [x["close"] for x in h1]; e20 = ema(C1, 20)[-1]; a, b, c = e20, ema(C1, 50)[-1], ema(C1, 200)[-1]
    e1["ema20"] = r2(e20); e1["alineacion"] = "alcista" if C1[-1] > a > b > c else "bajista" if C1[-1] < a < b < c else "sin alinear"
    m = mes[-1]
    rango_m = m["high"] - m["low"]
    # Regla del retroceso de un tercio en la vela mensual
    if m["close"] < m["open"]:
        retro = (m["close"] - m["low"]) / rango_m if rango_m else 0
        mensual = "bajista sin retroceso de 1/3" if retro < 1 / 3 else "bajista con retroceso ≥ 1/3"
    else:
        retro = (m["high"] - m["close"]) / rango_m if rango_m else 0
        mensual = "alcista sin retroceso de 1/3" if retro < 1 / 3 else "alcista con retroceso ≥ 1/3"
    u24 = h1[-24:]
    hi, lo = max(x["high"] for x in u24), min(x["low"] for x in u24)
    p = h1[-1]["close"]
    tercio = (hi - lo) / 3
    if e1["estado"] == e3["estado"] == "positivo":
        dec, direc = "COMPRAR (largo)", "largo"
    elif e1["estado"] == e3["estado"] == "negativo":
        dec, direc = "VENDER EN CORTO", "corto"
    else:
        dec, direc = "NO OPERAR (Sidelines)", None
    if direc and e1["alineacion"] != ("alcista" if direc == "largo" else "bajista"):
        dec, direc = "NO OPERAR (medias de 1 h sin alinear)", None
    p1 = None
    if direc:
        s = 1 if direc == "largo" else -1
        puerta = hi - tercio if s > 0 else lo + tercio
        puerta = max(puerta, p) if s > 0 else min(puerta, p)
        d = tercio
        cb = CFG["btc"]
        riesgo = cb["capital_usd"] * cb["riesgo_por_operacion_pct"] / 100
        cant = min(riesgo / d, cb["capital_usd"] / puerta)
        p1 = {"direccion": direc, "gatillo": f"vela de 1H que CIERRE {'por encima' if s > 0 else 'por debajo'} de {puerta:,.0f}",
              "puerta": r2(puerta), "stop": r2(puerta - s * d), "objetivo1": r2(puerta + s * d), "objetivo2": r2(puerta + s * 2 * d),
              "trailing_callback": r2(d), "cantidad_btc": round(cant, 5), "riesgo_usd": round(cant * d, 2),
              "gestion": "En Objetivo 1 cerrar la mitad y subir el stop a la entrada; el resto en Objetivo 2, en el stop o al caducar (validez 24h). Sin entradas desde el viernes a las 16:00 hasta el domingo a las 18:00, hora de Nueva York. (El trailing de 1/3 de la Unidad 27 está pendiente de aprobación.)"}
    return {"activo": "BTC", "fecha": fecha, "decision": dec, "estructura_1h": e1, "estructura_3d": e3,
            "vela_mensual": {"apertura": r2(m["open"]), "maximo": r2(m["high"]), "minimo": r2(m["low"]), "actual": r2(m["close"]), "lectura": mensual, "retroceso": r2(retro * 100)},
            "rango_24h": {"maximo": r2(hi), "minimo": r2(lo), "tercio": r2(tercio)}, "plan1": p1}


def agregar(diario, marco):
    """Velas diarias -> semanales (lunes) o mensuales."""
    out = {}
    for x in diario:
        d = dt.date.fromisoformat(x["datetime"][:10])
        k = (d - dt.timedelta(days=d.weekday())).isoformat() if marco == "1week" else d.strftime("%Y-%m-01")
        if k not in out:
            out[k] = dict(x, datetime=k)
        else:
            o = out[k]; o["high"] = max(o["high"], x["high"]); o["low"] = min(o["low"], x["low"]); o["close"] = x["close"]
    return [out[k] for k in sorted(out)]


def diario_yahoo(sim, fecha):
    """Velas diarias cerradas antes de `fecha`: [(máx, mín, cierre)]. Lista vacía si no hay datos recientes."""
    import contexto
    try:
        d = contexto.pedir(f"https://query1.finance.yahoo.com/v8/finance/chart/{sim}?interval=1d&range=1y")["chart"]["result"][0]; q = d["indicators"]["quote"][0]
        v = [(dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat(), q["high"][i], q["low"][i], q["close"][i]) for i, t in enumerate(d["timestamp"]) if None not in (q["high"][i], q["low"][i], q["close"][i])]
        v = [x for x in v if x[0] < fecha]
        return [x[1:] for x in v] if len(v) > 60 and (dt.date.fromisoformat(fecha) - dt.date.fromisoformat(v[-1][0])).days <= 5 else []
    except Exception as e:
        print("diario", sim, str(e)[:80]); return []


def filtro_triangulo(v, s):
    """Reglas escritas por el autor. 26-feb-2014: no abrir nunca antes del décimo día del MACD. 14-may-2014: no comprar con el estocástico sobre 80.
    [fijado] «día del MACD» = sesiones seguidas del histograma 12-26-9 en contra de la operación (es cuando sale el extremo)."""
    if len(v) < 60: return {"estado": "sin revisar (faltan datos diarios)"}
    C = [x[2] for x in v]; m = [a - b for a, b in zip(ema(C, 12), ema(C, 26)) if a is not None and b is not None]; h = [a - b for a, b in zip(m, ema(m, 9)) if b is not None]; n = 0
    while n < len(h) and s * h[-1 - n] < 0: n += 1
    K = []
    for i in (3, 2, 1):
        w = v[len(v) - i - 11:len(v) - i + 1]; a, b = max(x[0] for x in w), min(x[1] for x in w); K.append((C[-i] - b) / (a - b) * 100 if a > b else 50)
    k = sum(K) / 3; no = ([f"día {n} del MACD, se espera al 10"] if n < 10 else []) + (["estocástico sobre 80"] if s > 0 and k > 80 else [])
    return {"dia_macd": n, "estocastico": round(k, 1), "estado": "ESPERAR: " + " y ".join(no) if no else "se cumplen los filtros"}


def triangulos(fecha):
    """Triángulos semanales/mensuales (aproximación de MarketClub: ruptura de N periodos) con la regla de 2012:
    Triángulo Rojo -> abrir COMPRA; Triángulo Verde -> abrir VENTA EN CORTO; cerrar al aparecer el contrario.
    Filtro SMA10 vs SMA20 diaria si hay datos."""
    ct = CFG["triangulos"]
    out = []
    for sim in ct["watchlist"]:
        fila = {"simbolo": sim}
        diario = [x for x in leer(os.path.join(RAIZ, f"data/mercado/{sim}_1day.csv")) if x["datetime"][:10] < fecha]
        for marco, n in (("1week", ct["semanas_ruptura"]), ("1month", ct["meses_ruptura"])):
            f = os.path.join(RAIZ, f"data/mercado/{sim}_{marco}.csv")
            fw = os.path.join(RAIZ, f"data/mercado/{sim}_1week.csv")
            # solo periodos TERMINADOS antes de la señal (la semana o el mes en curso aún no han cerrado)
            f_dt = dt.date.fromisoformat(fecha)
            corte = (f_dt - dt.timedelta(days=f_dt.weekday())).isoformat() if marco == "1week" else f_dt.strftime("%Y-%m-01")
            if os.path.exists(f):
                v = [x for x in leer(f) if x["datetime"][:10] < corte]
            elif marco == "1month" and os.path.exists(fw):  # mensual aproximado desde las semanas
                v = [x for x in agregar([x for x in leer(fw) if x["datetime"][:10] < corte], "1month") if x["datetime"][:10] < corte]
            else:
                v = [x for x in agregar(diario, marco) if x["datetime"][:10] < corte]
            if len(v) < n + 1:
                fila[marco] = None
                continue
            act, prev = v[-1], v[-1 - n:-1]
            if act["high"] > max(x["high"] for x in prev):
                tri = "verde"
            elif act["low"] < min(x["low"] for x in prev):
                tri = "rojo"
            else:
                tri = None
            vig = None
            for i in range(n, len(v)):
                if v[i]["high"] > max(x["high"] for x in v[i - n:i]):
                    vig = ("verde", v[i]["datetime"][:10])
                elif v[i]["low"] < min(x["low"] for x in v[i - n:i]):
                    vig = ("rojo", v[i]["datetime"][:10])
            fila[marco] = {"nuevo": tri, "vigente": vig, "cierre": act["close"]}
        d = [x["close"] for x in leer(os.path.join(RAIZ, f"data/mercado/{sim}_1day.csv")) if x["datetime"][:10] < fecha]
        if len(d) >= 20:
            fila["sma10_vs_sma20"] = "sma10 > sma20 (compra)" if sma(d, 10)[-1] > sma(d, 20)[-1] else "sma10 < sma20 (venta)"
        w = fila.get("1week") or {}
        if w.get("nuevo") == "rojo":
            fila["accion_blog_2012"] = "Triángulo Rojo Semanal → ABRIR COMPRA (cerrar cortos)"
        elif w.get("nuevo") == "verde":
            fila["accion_blog_2012"] = "Triángulo Verde Semanal → ABRIR VENTA EN CORTO (cerrar compras). ⚠️ Con precios de 2012 a 2026 esta venta perdió un 6 % de media"
        if w.get("nuevo"):
            fila["filtro"] = filtro_triangulo(diario_yahoo(sim, fecha), 1 if w["nuevo"] == "rojo" else -1); fila["accion_blog_2012"] += " · " + fila["filtro"]["estado"]
        out.append(fila)
    return out


def a_markdown(s):
    n, b = s["nvda"], s["btc"]
    L = [f"# Señal del día {s['fecha']}", "", "> Interpretación mecánica del Manual del blog *Invertir en América*. No es asesoramiento financiero; riesgo máximo 1 % por operación.", ""]
    L += [f"## NVDA — Oráculo (tabla propia 9:20 NY)", "", f"### ➡️ {n['decision']}", ""]
    for m in n["motivos"]:
        L.append(f"- {m}")
    dd = n["datos"]
    L += ["", f"- Día previo {dd['dia_previo']}: A {dd['apertura_T1']} · Máx {dd['maximo_T1']} · Mín {dd['minimo_T1']} · Cierre {dd['cierre_T1']}",
          f"- Pre-mercado {dd['premercado']} ({dd['hora_premercado'] or 'sin dato: se usa el cierre'}) → gap {dd['gap']} ({dd['gap_pct']}%) · %B {dd['pctB']}%",
          f"- Pre-mercado ({dd.get('fuente_premercado') or 's/d'}): Lechuga {dd.get('premercado_max')} ({dd.get('hora_max')}) · Barrido {dd.get('premercado_min')} ({dd.get('hora_min')})",
          f"- Regla del 33%: Tercio Oficial {dd['tercio']} (rango T-1 {dd['rango_T1']}) · Tercio Extendido {dd.get('tercio_ext')} (rango {dd.get('base_tercio_ext')} {dd.get('rango_ext')})",
          f"- MACD {dd['macd']} / señal {dd['macd_senal']} · Doji T-1: {dd['doji_T1'] or 'no'}",
          f"- Ecosistema (U3.1): **{n['ecosistema']['estado']}** — {n['ecosistema']['detalle']}",
          f"- Hércules: **{n['hercules']['estado']}** {('(' + n['hercules']['direccion'] + ')') if n['hercules']['direccion'] else ''}"]
    for k, t in (("propio", "Fundamento propio"), ("comun", "Fundamento común"), ("ruido", "No fundamento / ruido")):
        for x in n["hercules"][k]:
            L.append(f"  - {t}: {x}")
    for k, v in n.get("radares", {}).items():
        L.append(f"- {k.replace('_', ' ').capitalize()}: {v}")
    if n["alertas95"]:
        L.append("- Alertas 95%: " + "; ".join(f"{a['nivel']} {a['valor']} ({a['sesgo']}, Δ {a['distancia']})" for a in n["alertas95"]))
    for titulo, p in (("Plan #1", n["plan1"]), ("Plan #2 (contingencia)", n["plan2_contingencia"])):
        if p:
            L += ["", f"### {titulo}: {p['direccion'].upper()}", f"- Gatillo: {p['gatillo']}", f"- Stop: **{p['stop']}** · Objetivo 1: **{p['objetivo1']}** · Objetivo 2: **{p['objetivo2']}**",
                  f"- Tamaño orientativo: {p['acciones']} acciones (riesgo {p['riesgo_usd']} USD, capital {p['capital_usd']} USD); se recalcula en la entrada", f"- {p['gestion']}"]
    L += ["", "<details><summary>Escalera de niveles</summary>", "", "| Nivel | Precio |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in n["escalera"].items()]
    L += ["", "</details>", "", "## Bitcoin — Call de Bitcoin", "", f"### ➡️ {b['decision']}", ""]
    if b.get("estructura_1h"):
        L += [f"- Estructura 1H: {b['estructura_1h']['estado']} (precio {b['estructura_1h']['precio']}, EMA50 {b['estructura_1h']['ema50']}, EMA200 {b['estructura_1h']['ema200']}, SAR {b['estructura_1h']['sar']}) · medias de 1 h: {b['estructura_1h'].get('alineacion', 'sin dato')}",
              f"- Estructura 3D: {b['estructura_3d']['estado']} (EMA50 {b['estructura_3d']['ema50']}, EMA200 {b['estructura_3d']['ema200']}, SAR {b['estructura_3d']['sar']})",
              f"- Vela mensual: {b['vela_mensual']['lectura']} (retroceso {b['vela_mensual']['retroceso']}%; máx {b['vela_mensual']['maximo']}, mín {b['vela_mensual']['minimo']})",
              f"- Rango 24h: {b['rango_24h']['minimo']} – {b['rango_24h']['maximo']} · tercio {b['rango_24h']['tercio']}"]
    if b["plan1"]:
        p = b["plan1"]
        L += [f"- Plan: {p['direccion'].upper()} · {p['gatillo']} · Stop {p['stop']} · O1 {p['objetivo1']} · O2 {p['objetivo2']} · {p['cantidad_btc']} BTC (riesgo {p['riesgo_usd']} USD)", f"- {p['gestion']}"]
    L += ["", "## Triángulos (watchlist)", "", "| Símbolo | Semanal (última semana) | Semanal vigente | Mensual vigente | SMA10/20 | Acción (regla 2012) |", "|---|---|---|---|---|---|"]
    for t in s["triangulos"]:
        w, m = t.get("1week") or {}, t.get("1month") or {}
        vig = lambda x: f"{x['vigente'][0]} ({x['vigente'][1]})" if x and x.get("vigente") else "—"
        L.append(f"| {t['simbolo']} | {w.get('nuevo') or '—'} | {vig(w)} | {vig(m)} | {t.get('sma10_vs_sma20', '—')} | {t.get('accion_blog_2012', '—')} |")
    L += ["", "*Triángulo = extremo de 3 semanas o 3 meses; el indicador original de MarketClub no es público. En 96 aperturas del autor de 2012 y 2013, el 92 % coincide con un extremo de 3 semanas. Solo informa: no lleva stop ni tamaño.*"]
    return "\n".join(L) + "\n"


def cortafuegos(s):
    """Reglamento: pérdida acumulada > 33 % del capital descalifica el portafolio -> no se opera más ese activo."""
    import csv
    ruta = os.path.join(RAIZ, "data/bitacora.csv")
    filas = list(csv.DictReader(open(ruta))) if os.path.exists(ruta) else []
    for clave, activo, capital in (("nvda", "NVDA", CFG["capital_usd"]), ("btc", "BTC", CFG["btc"]["capital_usd"])):
        usd = sum(float(f["resultado_usd"] or 0) for f in filas if f["activo"] == activo and f["plan"] == "1" and f["disparo"] == "si")
        lim = capital * CFG.get("cortafuegos_pct", 33) / 100
        s[clave]["cuenta"] = {"resultado_acumulado_usd": round(usd, 2), "cortafuegos_usd": -lim}
        if usd <= -lim:
            s[clave]["decision"] = "NO OPERAR (cortafuegos 33% superado)"
            s[clave]["plan1"] = None
            s[clave]["motivos"] = [m for m in s[clave].get("motivos", []) if "Alerta 95%" not in m]
            s[clave]["motivos"].append(f"Cortafuegos: pérdida acumulada {usd:.2f} USD ≤ -{lim:.0f} USD (33 % del capital). Portafolio descalificado.")
            if clave == "nvda":
                s[clave]["plan2_contingencia"] = None


def generar(fecha, respaldo=False):
    carpeta = os.path.join(RAIZ, "data/diario", fecha)
    os.makedirs(carpeta, exist_ok=True)
    s = {"fecha": fecha, "origen": "respaldo automático (GitHub Actions, sin triaje de noticias)" if respaldo else "Claude 9:20 NY",
         "generada_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "nvda": nvda(fecha, carpeta)}
    import mercado
    if not mercado.abierto(fecha):  # festivo o fin de semana: nunca hay plan de NVDA
        s["nvda"].update(decision="NO OPERAR (bolsa cerrada)", motivos=["La Bolsa de Nueva York no abre hoy"], plan1=None, plan2_contingencia=None)
    try:
        s["btc"] = btc(fecha)
    except Exception as e:
        s["btc"] = {"activo": "BTC", "decision": f"sin datos ({e})", "estructura_1h": {}, "estructura_3d": {}, "vela_mensual": {}, "rango_24h": {}, "plan1": None}
    s["triangulos"] = triangulos(fecha)
    cortafuegos(s)
    json.dump(s, open(os.path.join(carpeta, "senal.json"), "w"), ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(RAIZ, "senales"), exist_ok=True)
    md = a_markdown(s)
    if respaldo:
        md = md.replace("\n", "\n> ⚠️ **Señal de respaldo automática**: Claude no publicó la señal a tiempo. Hércules = NO por defecto (sin triaje de noticias).\n", 1)
    open(os.path.join(RAIZ, "senales", f"{fecha}.md"), "w").write(md)
    return s, md


if __name__ == "__main__":
    fecha = sys.argv[1] if len(sys.argv) > 1 else dt.date.today().isoformat()
    print(generar(fecha)[1])
