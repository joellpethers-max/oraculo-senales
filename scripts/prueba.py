"""Versión EN PRUEBA "al pie de la letra": corre sola en GitHub (prueba.yml), sin Claude y sin tocar la señal oficial.

    python3 scripts/prueba.py            # bucle del turno
    python3 scripts/prueba.py --una      # una sola pasada

Versión que avisa: ZONAS (zonas.py): solo entra en un nivel exacto, con cruce 3/9 o doji de 15 min. La anterior (letra_*.py) se anota sin avisar.
Cada día: 9:15 noticias (IA gratuita) y agenda; 9:31 zonas con el precio real de apertura; 9:45-11:30 busca entrada; gestiona hasta el cierre; anota data/prueba/bitacora.csv y PRUEBA.md. Cada 30 min mira el blog y avisa si enseña una regla nueva.
SOLO SIMULA: nunca envía órdenes. Los avisos llevan "[EN PRUEBA]".
"""
import csv, datetime as dt, json, os, re, subprocess, sys, tempfile, time, traceback, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blog, btc_zonas, contexto, ia_gratis, letra_motor, mercado, multi, nocturna, oraculo_vivo, yahoo, zonas
from datos import leer
from letra_plan import REGLAS, UMBRAL_HERCULES, indicadores, plan
from ntfy import enviar, hora_usuario
from yahoo import NY, RAIZ

BASE = os.path.join(RAIZ, "data/prueba")
BIT = os.path.join(BASE, "bitacora.csv")
VISTOS = os.path.join(BASE, "blog_vistos.json")
CAMPOS = ["fecha", "decision", "noticias_revisadas", "hercules", "disparo", "hora_entrada", "entrada", "stop", "zona", "gatillo", "salida", "acciones", "R", "usd", "R_letra", "R_oficial"]
MIN = lambda h: int(h[:2]) * 60 + int(h[3:5])
HORA = lambda m: f"{m // 60:02d}:{m % 60:02d}"
FINALES = {"objetivo2", "stop", "breakeven", "trailing", "vela3", "plano", "sin_gatillo"}
CFG = json.load(open(os.path.join(RAIZ, "config.json")))


def cargar(r, d):
    return json.load(open(r)) if os.path.exists(r) else d


def guardar(r, o):
    os.makedirs(os.path.dirname(r), exist_ok=True)
    json.dump(o, open(r, "w"), ensure_ascii=False, indent=1)


def avisar(titulo, cuerpo, prio=3):
    if titulo.startswith("Blog"):
        return oraculo_vivo.avisar(titulo, cuerpo, prio)
    if oraculo_vivo.activo(dt.datetime.now(NY).date().isoformat()):
        return True  # desde que manda el Oráculo, la versión ZONAS de NVDA solo se anota
    try:
        enviar("[EN PRUEBA] " + titulo, cuerpo, ["test_tube"], prio); return True
    except (Exception, SystemExit) as e:
        print("ntfy falló:", e); return False


def agenda(fecha):
    """Datos de EE. UU. de impacto alto de hoy. Devuelve (vetos, dia_de_Fed, lista)."""
    E = mercado.agenda_semana(fecha)
    veta, fed, lista = [], False, []
    for e in E:
        if e.get("country") != "USD" or e.get("impact") != "High":
            continue
        t = dt.datetime.fromisoformat(e["date"]).astimezone(NY)
        if t.date().isoformat() != fecha:
            continue
        veta.append([(t - dt.timedelta(minutes=5)).strftime("%H:%M"), (t + dt.timedelta(minutes=15)).strftime("%H:%M")])
        fed |= any(k in e["title"] for k in ("Federal Funds Rate", "FOMC Statement"))
        lista.append(f"{t:%H:%M} {e['title']}")
    return veta, fed, lista


def diario(fecha):
    """Velas diarias anteriores a hoy: archivo del repositorio + Yahoo, sin escribir nada."""
    V = {x["datetime"][:10]: x for x in leer(os.path.join(RAIZ, "data/mercado/NVDA_1day.csv"))}
    d = contexto.pedir("https://query1.finance.yahoo.com/v8/finance/chart/NVDA?interval=1d&range=1mo")["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    for i, ts in enumerate(d["timestamp"]):
        f = dt.datetime.fromtimestamp(ts, NY).strftime("%Y-%m-%d")
        if f not in V and None not in (q["open"][i], q["high"][i], q["low"][i], q["close"][i]):
            V[f] = {"datetime": f, "open": q["open"][i], "high": q["high"][i], "low": q["low"][i], "close": q["close"][i]}
    out = [V[k] for k in sorted(V) if k < fecha]
    if out[-1]["datetime"][:10] != mercado.dia_habil_anterior(fecha):
        raise RuntimeError("falta la vela diaria de " + mercado.dia_habil_anterior(fecha))
    return out


def preparar(fecha):
    """Noticias y agenda (antes de la campana). Si algo falla, queda escrito que no se revisó."""
    r = {"generado_ny": dt.datetime.now(NY).strftime("%H:%M")}
    try:
        r["noticias"] = ia_gratis.noticias(contexto.titulares())
    except Exception as e:
        r["noticias"] = {"revisado": False, "error": str(e)[:150], "propio": [], "comun": [], "ruido": 0, "direccion": None}
    try:
        r["veta"], r["fed"], r["agenda"] = agenda(fecha); r["agenda_ok"] = True
    except Exception as e:
        r.update(veta=[], fed=False, agenda=[], agenda_ok=False, agenda_error=str(e)[:150])
    return r


def minuto(v):
    return [MIN(v["datetime"][11:16]), v["open"], v["high"], v["low"], v["close"]]


def operar_zonas(dia, reg, plano, limite, fin_dato):
    """Entrada y salidas de la versión ZONAS con las velas cerradas hasta ahora."""
    P, d = dia["plan"], dia["datos"]; s = 1 if P["direccion"] == "largo" else -1
    V1 = [minuto(v) for v in reg]; V = [v for v in zonas.quince(V1) if v[0] + 15 <= fin_dato]
    x = {"veta": [(MIN(a), MIN(b)) for a, b in dia["previo"]["veta"]]}; fin = min(MIN(plano), MIN(P["ejecucion"].get("plano", plano)))
    en = zonas.entrada(V, s, list(d["zonas"].values()), 585, MIN(limite), x, d["previas"])
    if not en:
        return {"entrada": None, "salidas": [], "abierta": 0}
    S, q = zonas.gestion(V1, V, en, s, fin, x)
    en["zona_nombre"] = min(d["zonas"], key=lambda k: abs(d["zonas"][k] - en["zona"])) if min(abs(v - en["zona"]) for v in d["zonas"].values()) < .02 else "EMA 50 de 15 min"
    return {"entrada": en, "salidas": S, "abierta": q}


def hacer_plan(fecha, dia, pre, reg):
    p = reg[0]["close"]; hi = max(x["high"] for x in pre); lo = min(x["low"] for x in pre)
    i = indicadores(diario(fecha)); c = CFG["nvda"]
    eco, txt, P = plan(i, p, hi, lo, c["stop_min_pct"], c["stop_frac_rango"], c["umbral_entrelazado_pct"])
    gap = (p / i["ant"]["close"] - 1) * 100
    try:
        sox = contexto.variacion("SOXX", fecha)["cambio_pct"]
    except Exception:
        sox = None
    n = dia["previo"]["noticias"]; h = "NO"
    # Hércules (U2.2): fundamento propio Y separación real del sector en el mismo sentido
    if n.get("propio") and n.get("direccion") and sox is not None:
        s = 1 if n["direccion"] == "alcista" else -1
        if s * (gap - sox) >= UMBRAL_HERCULES:
            h = "SI"
    d = {"precio_931": round(p, 2), "maximo_pm": round(hi, 2), "minimo_pm": round(lo, 2), "gap_pct": round(gap, 2), "soxx_pct": sox,
         "ecosistema": eco, "detalle": txt, "hercules": h, "hercules_direccion": n.get("direccion") if h == "SI" else None}
    a4 = pre[0]["open"]; noche = None
    try:  # opcional: hace falta la clave de datos de Alpaca
        x = cargar(os.path.join(RAIZ, "data/diario", fecha, "nocturna.json"), None) or ({"sip": nocturna.noche(fecha, "sip")} if os.environ.get("ALPACA_ID") else {})
        x = x.get("sip") or {}; noche = (x["maximo"], x["minimo"]) if x.get("velas") else None
    except Exception as e:
        print("Sesión nocturna no disponible:", e)
    d["noche"] = noche; d["coincidencia"] = 0
    if noche:  # regla del 22-dic-2026: récord repetido = dirección marcada
        x, y = abs(noche[0] - hi) <= .001 * p, abs(noche[1] - lo) <= .001 * p; d["coincidencia"] = 1 if x and not y else -1 if y and not x else 0
    if P:
        h15 = [v for v in yahoo.velas("NVDA", "15m", "1mo", True) if v["datetime"][:10] < fecha and "04:00" <= v["datetime"][11:16] < "16:00"]
        d["zonas"] = {k: round(v, 2) for k, v in zonas.niveles(i, hi, lo, a4, noche).items()}
        d["previas"] = [round(v["close"], 4) for v in h15][-400:] + [q[4] for q in zonas.quince([minuto(v) for v in pre])]
    if not P:
        return d, "NO OPERAR (medias entrelazadas o sin dirección)", None
    if h == "SI" and (n["direccion"] == "alcista") != (P["direccion"] == "largo"):
        return d, "NO OPERAR (Hércules en contra)", None
    if d["coincidencia"] == (-1 if P["direccion"] == "largo" else 1):
        return d, "NO OPERAR (el récord repetido marca la dirección contraria)", None
    P = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in P.items()}
    P["ejecucion"] = dict(REGLAS, veta=dia["previo"]["veta"])
    if dia["previo"]["fed"]:
        P["ejecucion"]["plano"] = "13:55"
    return d, "LARGO" if P["direccion"] == "largo" else "CORTO", P


def acciones(pe, stop):
    r = CFG["capital_usd"] * CFG["riesgo_por_operacion_pct"] / 100; techo = CFG["techo_capital_usd"] * CFG.get("fraccion_por_disparo", 1)
    d = abs(pe - stop)
    if not d: return 0
    n = int(r // d); n -= n * d >= r
    return max(0, min(n, int(techo // pe)))


def anotar(fecha, dia, ultimo):
    P, Z = dia.get("plan"), dia.get("zonas") or {}; en = Z.get("entrada")
    f = dict.fromkeys(CAMPOS, ""); f.update(fecha=fecha, decision=dia["decision"], noticias_revisadas="si" if dia["previo"]["noticias"]["revisado"] else "no",
                                            hercules=dia["datos"]["hercules"], disparo="si" if en else "no", R=0, usd=0, R_letra="no operó")
    if P and any(e["tipo"] == "entrada" for e in dia.get("eventos", [])):
        f["R_letra"] = round(letra_motor.en_r(P, dia["eventos"], ultimo), 2)
    if en:
        s = 1 if P["direccion"] == "largo" else -1; R = zonas.en_r(en, Z["salidas"], s, 0, Z["abierta"], ultimo); n = acciones(en["pe"], en["stop"])
        f.update(hora_entrada=HORA(en["t"]), entrada=round(en["pe"], 2), stop=round(en["stop"], 2), zona=en["zona_nombre"], gatillo=en["gatillo"], acciones=n,
                 salida=" + ".join(f"{m} {HORA(h)} a {p:.2f}" for _, p, m, h in Z["salidas"]) or "sin cerrar", R=round(R, 2), usd=round(R * n * abs(en["pe"] - en["stop"]), 2))
    F = [x for x in (csv.DictReader(open(BIT)) if os.path.exists(BIT) else []) if x["fecha"] != fecha] + [f]
    ofi = os.path.join(RAIZ, "data/bitacora.csv")
    O = {x["fecha"]: x for x in csv.DictReader(open(ofi)) if x["activo"] == "NVDA" and x["plan"] == "1"} if os.path.exists(ofi) else {}
    for x in F:  # la oficial puede anotarse después: se completa al día siguiente
        if x["fecha"] in O:
            x["R_oficial"] = O[x["fecha"]]["resultado_R"] if O[x["fecha"]]["disparo"] == "si" else "no operó"
    F.sort(key=lambda x: x["fecha"])
    with open(BIT, "w", newline="") as fh:
        w = csv.DictWriter(fh, CAMPOS); w.writeheader(); w.writerows(F)
    num = lambda k: [float(x[k]) for x in F if x[k] not in ("", "no operó")]
    fila = lambda n, R: f"| {n} | {len(R)} | {sum(r > 0 for r in R) / len(R):.0%} | {sum(R):+.2f} |" if R else f"| {n} | 0 | — | 0 |"
    B = list(csv.DictReader(open(btc_zonas.CSV))) if os.path.exists(btc_zonas.CSV) else []
    L = ["# Comparación: versiones en prueba y señal oficial", "", "Mismos días. Solo simulación, sin comisiones. Con menos de 30 operaciones no demuestra nada; el blog pide 900 con 65 % de acierto.", "",
         "| Versión | Operaciones | Acierto | Total en R |", "|---|---|---|---|", fila("NVDA solo en zonas (la que avisa)", [float(x["R"]) for x in F if x["disparo"] == "si"]),
         fila("NVDA al pie de la letra, sin exigir zona", num("R_letra")), fila("NVDA señal oficial", num("R_oficial")),
         fila("Bitcoin solo en zonas", [float(x["R"]) for x in B if x["disparo"] == "si"]), "",
         "| Fecha | Decisión | Zona y gatillo | Entrada | Salida | R zonas | R sin zona | R oficial |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {x['fecha']} | {x['decision']} | {x['zona']} {x['gatillo']} | {x['hora_entrada']} {x['entrada']} | {x['salida']} | {x['R'] if x['disparo'] == 'si' else 'no operó'} | {x['R_letra']} | {x['R_oficial'] or 'pendiente'} |" for x in F[-60:]]
    open(os.path.join(RAIZ, "PRUEBA.md"), "w").write("\n".join(L) + "\n")
    return f


FALLOS_R = os.path.join(tempfile.gettempdir(), "fallos_blog.json")  # cada lectura es un proceso nuevo: los intentos se guardan en disco


def mirar_blog():
    """Entradas nuevas: resumen solo por ntfy; en el repositorio público, título y enlace."""
    E = [blog.entrada(e) for e in blog.pagina(1, intentos=1, timeout=15).get("entry", [])]
    v = cargar(VISTOS, None)
    if v is None:
        guardar(VISTOS, [{"url": p["url"]} for p in E]); return True
    ya = {x["url"] for x in v}; nuevas = [p for p in reversed(E) if p["url"] not in ya][:4]
    for p in nuevas:
        r, quien = ia_gratis.entrada_blog(p["titulo"], p["texto"])
        if not r:  # IA saturada: no se da por vista; se reintenta en la próxima ronda, hasta 3 veces
            FALLOS = cargar(FALLOS_R, {}); FALLOS[p["url"]] = FALLOS.get(p["url"], 0) + 1; json.dump(FALLOS, open(FALLOS_R, "w"))
            if FALLOS[p["url"]] < 3:
                print("blog sin leer, se reintentará:", quien[:150]); break
        x = {"url": p["url"], "titulo": p["titulo"], "fecha": p["fecha"], "leida_por_ia": bool(r)}
        por_titulo = bool(re.search(r"\b(regla|reglas|unidad|gu[ií]a|manual|ley|reglamento|estrategia)\b", p["titulo"], re.I))  # no depende de la IA
        if r:
            r["cambia_regla"] |= por_titulo; x["posible_regla_nueva"] = r["cambia_regla"]
            c = "\n".join("• " + z for z in r["resumen"])
            if r["cambia_regla"]:
                c += (f"\n\nPosible regla nueva ({'cita comprobada' if r['literal'] else 'cita SIN comprobar'}): «{r['regla']}»" if r["regla"] else "\n\nPor el título, puede traer una regla.") + "\nNo se aplica sola: Claude la revisa y la prueba, y te avisa de qué cambia."
        else:
            x["posible_regla_nueva"] = por_titulo
            c = "La IA gratuita no pudo resumirla: ábrela en el blog." + (" Por el título, puede traer una regla." if por_titulo else "")
        regla = x["posible_regla_nueva"]
        # de los Oráculos ya avisa el vigilante oficial: aquí solo si traen regla
        if (regla or "Oráculo" not in p["titulo"]) and not avisar("Blog: posible regla nueva" if regla else "Blog: entrada nueva", f"{p['titulo'][:150]}\n{c}\n{p['url']}", 4 if regla else 2):
            break
        v.append(x); guardar(VISTOS, v[-400:])
    return bool(nuevas)


def pasada(ahora=None, velas=None):
    """Una revisión de NVDA. Devuelve (cambió, terminó)."""
    ahora = ahora or dt.datetime.now(NY).replace(tzinfo=None, second=0, microsecond=0)
    fecha, hm = ahora.date().isoformat(), ahora.strftime("%H:%M")
    if not mercado.abierto(fecha):
        return False, True
    ruta = os.path.join(BASE, fecha + ".json"); dia = cargar(ruta, {"fecha": fecha, "avisos": []})
    if dia.get("cerrado"):
        return False, True
    if hm < "09:15":
        return False, False
    cambio = False
    if "previo" not in dia:
        dia["previo"] = preparar(fecha); guardar(ruta, dia); cambio = True
    elif hm < "09:31" and dia.get("intentos", 1) < 6 and not (dia["previo"]["noticias"]["revisado"] and dia["previo"]["agenda_ok"]):
        dia["previo"] = preparar(fecha); dia["intentos"] = dia.get("intentos", 1) + 1; guardar(ruta, dia); cambio = True
    if hm < "09:31":
        return cambio, False
    limite, plano = mercado.horas(fecha)
    V = [x for x in (velas or yahoo.velas("NVDA", "1m", "1d", True, ahora)) if x["datetime"][:10] == fecha]
    pre = [x for x in V if "04:00" <= x["datetime"][11:16] < "09:30"]; reg = [x for x in V if "09:30" <= x["datetime"][11:16] < "16:00"]
    if not reg or reg[0]["datetime"][11:16] > "09:31" or len(pre) < 10:
        print(hm, "sin velas suficientes todavía"); return cambio, hm > "16:05"
    if "decision" not in dia:  # el plan se calcula una vez y no cambia
        dia["datos"], dia["decision"], dia["plan"] = hacer_plan(fecha, dia, pre, reg)
        dia["plan_calculado_ny"] = hm
        guardar(ruta, dia); cambio = True
    P, n = dia["plan"], dia["previo"]["noticias"]
    if "plan" not in dia["avisos"]:
        c = [f"NVDA: {dia['decision']}"]
        if P:
            largo = P["direccion"] == "largo"; pr = dia["datos"]["precio_931"]
            cerca = sorted(((k, v) for k, v in dia["datos"]["zonas"].items() if (v <= pr) == largo), key=lambda z: abs(z[1] - pr))[:3]
            c += [f"Solo se entra si toca una zona {'de soporte' if largo else 'de resistencia'} y la confirma una vela de 15 min con cruce 3/9 o doji ({hora_usuario('09:45')}–{hora_usuario(limite)}).",
                  "Zonas más cercanas: " + (", ".join(f"{v} ({k})" for k, v in cerca) or "ninguna")]
        c += ["Noticias: " + ("revisadas por IA gratuita" if n["revisado"] else "SIN revisar") + f" · Hércules {dia['datos']['hercules']}"]
        c += ["Hoy: " + ", ".join(dia["previo"]["agenda"])] if dia["previo"]["agenda"] else [] if dia["previo"]["agenda_ok"] else ["Agenda económica SIN revisar"]
        if avisar(f"NVDA {dia['decision']}", "\n".join(c) + "\nSolo simulación."):
            dia["avisos"].append("plan"); cambio = True
    ult = reg[-1]["datetime"]; fin_dato = int(ult[11:13]) * 60 + int(ult[14:16]) + 1
    ev = []
    if P:
        sem = {}
        for x in pre:
            m = int(x["datetime"][11:13]) * 60 + int(x["datetime"][14:16]); sem[m // 5] = x["close"]
        ev = letra_motor.simular(P, reg, [sem[k] for k in sorted(sem)], plano, limite, fin_dato)
        Z = operar_zonas(dia, reg, plano, limite, fin_dato); en = Z["entrada"]; M = []
        if en:
            M.append((f"entrada@{en['t']}", "ENTRADA " + P["direccion"].upper(), f"NVDA a {en['pe']:.2f} ({hora_usuario(HORA(en['t']))}) · {en['gatillo']} en {en['zona_nombre']} ({en['zona']:.2f})\n"
                      f"Stop {en['stop']:.2f} · O1 {en['o1']:.2f} · O2 {en['o2']:.2f} · {acciones(en['pe'], en['stop'])} acciones simuladas · como mucho 3 velas de 15 min", 4))
            for q, p, m, h in Z["salidas"]:
                M.append((f"{m}@{h}", ("Cierra la mitad: " if q == .5 and m == "objetivo 1" else "Cierra: ") + m, f"NVDA {p:.2f} a las {hora_usuario(HORA(h))}" + (" · stop a la entrada" if m == "objetivo 1" else ""), 4))
        elif fin_dato >= MIN(limite):
            M.append(("sin_entrada", "Sin entrada hoy", "Ninguna vela de 15 min confirmó en una zona exacta.", 2))
        for k, t, c, pr in M:
            if k in dia["avisos"]:
                continue
            if not avisar(t, c, pr):
                break
            dia["avisos"].append(k); cambio = True
        Z = json.loads(json.dumps(Z))
        if Z != dia.get("zonas"):
            dia["zonas"] = Z; cambio = True
        if ev != dia.get("eventos"):
            dia["eventos"] = ev; cambio = True
    pm = int(plano[:2]) * 60 + int(plano[3:])
    z_fin = P and (not dia["zonas"]["abierta"] if dia["zonas"]["entrada"] else fin_dato >= MIN(limite))
    if not P or (z_fin and ev and ev[-1]["tipo"] in FINALES) or fin_dato > pm or hm >= "16:05":
        dia["resultado"] = anotar(fecha, dia, reg[-1]["close"]); dia["cerrado"] = True; cambio = True
        dia["velas_1m"] = [[x["datetime"][11:16]] + [round(x[k], 3) for k in ("open", "high", "low", "close")] for x in reg]
    if cambio:
        guardar(ruta, dia)
    return cambio, bool(dia.get("cerrado"))


def git(*a):
    return subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, text=True, timeout=90)


def subir(msg, n=5):
    git("add", "-A", "--", *[p for p in ("data/prueba", "data/oraculo", "PRUEBA.md") if os.path.exists(os.path.join(RAIZ, p))])
    if git("diff", "--cached", "--quiet").returncode:
        git("commit", "-q", "-m", msg)
    for i in range(n):
        if git("pull", "-q", "--rebase").returncode:
            git("rebase", "--abort")
        elif git("push", "-q").returncode == 0:
            return True
        time.sleep(4 * (i + 1))
    print("No se pudo subir a git"); return False


def espera(ahora):
    """Segundos hasta la próxima mirada: a los 6, 18, 32 y 46 s de cada minuto. Así se mira justo después de cerrar cada vela."""
    s = ahora.second + ahora.microsecond / 1e6
    return next((x for x in (6, 18, 32, 46, 66) if x > s + .5), 66) - s


def bucle():
    git("pull", "-q", "--rebase")  # un flujo que esperó en cola arranca con archivos viejos
    t0, blog_t, fin, pendiente, fin_m, fin_o = time.time(), 0, False, False, False, False; lector = None
    while time.time() - t0 < 4.9 * 3600:
        h = dt.datetime.now(NY); hm = h.strftime("%H:%M"); cambio = False
        if hm >= "16:10" or not mercado.abierto(h.date().isoformat()):
            break
        try:
            if not fin_o:  # la señal principal va primero
                cambio, fin_o = oraculo_vivo.pasada()
        except (Exception, SystemExit):
            traceback.print_exc()
        try:
            if not fin_m:  # oro y Nasdaq
                c, fin_m = multi.pasada(); cambio |= c
        except (Exception, SystemExit):
            traceback.print_exc()
        try:
            if not fin:
                c, fin = pasada(); cambio |= c
        except (Exception, SystemExit):
            traceback.print_exc()
        try:
            if time.time() - blog_t > 1800:
                cambio |= btc_zonas.anotar()
        except (Exception, SystemExit) as e:
            print("BTC en prueba:", e)
        try:
            # el blog y su IA pueden tardar minutos: van en un proceso aparte para no frenar los avisos
            if lector and lector.poll() is not None: lector = None; cambio = True
            if not lector and time.time() - blog_t > 600:
                blog_t = time.time(); lector = subprocess.Popen([sys.executable, os.path.join(RAIZ, "scripts/prueba.py"), "--blog"])
        except (Exception, SystemExit) as e:
            print("Blog no disponible:", e)
        if cambio or pendiente:
            pendiente = not subir(f"Versión en prueba {h:%Y-%m-%d %H:%M} NY", 1 if "09:30" <= hm < "12:30" else 5)  # con el mercado en marcha no se queda esperando a git: reintenta en la vuelta siguiente
        time.sleep(300 if fin and fin_m and fin_o else espera(dt.datetime.now(NY)))


def comprobar():
    """Revisa que todo responda, sin avisar ni operar."""
    n = preparar(dt.datetime.now(NY).date().isoformat())
    print("noticias revisadas:", n["noticias"]["revisado"], "|", n["noticias"].get("ia") or n["noticias"].get("error"))
    print("agenda:", n["agenda_ok"], n["agenda"])
    print("bloques:", n["noticias"].get("bloques"), "| clave de Alpaca:", bool(os.environ.get("ALPACA_ID")))
    print("velas de hoy:", len(yahoo.velas("NVDA", "1m", "1d", True)))
    for m, c in multi.M.items():
        n = multi.noticias(m); v = yahoo.velas(c["y"], "15m", "5d", True)
        print(m, "| velas:", len(v), "| noticias revisadas:", n["revisado"], n["dir"], "fuerte" if n["fuerte"] else "", n["motivo"], "| ajuste:", round(multi.ajuste(m, v[-1]["close"]), 2))
    time.sleep(61)  # cupo por minuto de la IA gratuita
    p = blog.entrada(blog.pagina(1, intentos=1, timeout=15)["entry"][0]); r, q = ia_gratis.entrada_blog(p["titulo"], p["texto"]); print("blog leído:", bool(r), "|", q)
    print("tema de ntfy configurado:", bool(os.environ.get("NTFY_TEMA")))
    if not os.path.exists(VISTOS): mirar_blog()
    print("subida a git:", subir("Versión en prueba: puesta en marcha"))


if __name__ == "__main__":
    if "--blog" in sys.argv:
        mirar_blog()
    elif "--comprobar" in sys.argv:
        git("pull", "-q", "--rebase"); comprobar()
    elif "--una" in sys.argv:
        git("pull", "-q", "--rebase")
        print(pasada()); print("blog:", mirar_blog()); subir("Versión en prueba: pasada suelta") if "--subir" in sys.argv else None
    else:
        bucle()
