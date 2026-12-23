"""Versión EN PRUEBA "al pie de la letra": corre sola en GitHub (prueba.yml), sin Claude y sin tocar la señal oficial.

    python3 scripts/prueba.py            # bucle del turno
    python3 scripts/prueba.py --una      # una sola pasada

Cada día: 9:20-9:31 noticias (IA gratuita) y agenda; 9:31 plan con el precio real de apertura; 9:45-11:30 busca entrada;
gestiona hasta el cierre; anota data/prueba/bitacora.csv y PRUEBA.md. Cada 30 min mira el blog y avisa si enseña una regla nueva.
SOLO SIMULA: nunca envía órdenes. Los avisos llevan "[EN PRUEBA]".
"""
import csv, datetime as dt, json, os, re, subprocess, sys, time, traceback, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blog, contexto, ia_gratis, letra_motor, mercado, yahoo
from datos import leer
from letra_plan import REGLAS, UMBRAL_HERCULES, indicadores, plan
from ntfy import enviar, hora_usuario
from yahoo import NY, RAIZ

BASE = os.path.join(RAIZ, "data/prueba")
BIT = os.path.join(BASE, "bitacora.csv")
VISTOS = os.path.join(BASE, "blog_vistos.json")
CAMPOS = ["fecha", "decision", "noticias_revisadas", "hercules", "disparo", "hora_entrada", "entrada", "salida", "acciones", "R", "usd", "R_oficial"]
FINALES = {"objetivo2", "stop", "breakeven", "trailing", "vela3", "plano", "sin_gatillo"}
TEXTO = {"entrada": "ENTRADA", "objetivo1": "Objetivo 1: cierra la mitad, stop a la entrada", "objetivo2": "Objetivo 2: cierra el resto",
         "stop": "STOP: cierra", "breakeven": "Stop en la entrada: cierra el resto", "trailing": "Cruzó la EMA 9: cierra el resto",
         "vela3": "3.ª vela con ganancia: cierra lo que quede", "plano": "Fin de sesión: cierra", "sin_gatillo": "Sin entrada hoy", "no_persigue": "Se alejó demasiado: no entrar todavía"}
CFG = json.load(open(os.path.join(RAIZ, "config.json")))


def cargar(r, d):
    return json.load(open(r)) if os.path.exists(r) else d


def guardar(r, o):
    os.makedirs(os.path.dirname(r), exist_ok=True)
    json.dump(o, open(r, "w"), ensure_ascii=False, indent=1)


def avisar(titulo, cuerpo, prio=3):
    try:
        enviar("[EN PRUEBA] " + titulo, cuerpo, ["test_tube"], prio); return True
    except (Exception, SystemExit) as e:
        print("ntfy falló:", e); return False


def agenda(fecha):
    """Datos de EE. UU. de impacto alto de hoy. Devuelve (vetos, dia_de_Fed, lista)."""
    r = urllib.request.Request("https://nfs.faireconomy.media/ff_calendar_thisweek.json", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(r, timeout=20) as f:
        E = json.load(f)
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
    if not P:
        return d, "NO OPERAR (medias entrelazadas o sin dirección)", None
    if h == "SI" and (n["direccion"] == "alcista") != (P["direccion"] == "largo"):
        return d, "NO OPERAR (Hércules en contra)", None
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
    ev = dia.get("eventos", []); P = dia.get("plan"); en = next((e for e in ev if e["tipo"] == "entrada"), None)
    f = dict.fromkeys(CAMPOS, ""); f.update(fecha=fecha, decision=dia["decision"], noticias_revisadas="si" if dia["previo"]["noticias"]["revisado"] else "no",
                                            hercules=dia["datos"]["hercules"], disparo="si" if en else "no", R=0, usd=0)
    if en:
        R = letra_motor.en_r(P, ev, ultimo); n = acciones(en["precio"], en["stop"]); u = ev[-1]
        f.update(hora_entrada=en["hora"], entrada=round(en["precio"], 2), salida=f"{u['tipo']} {u['hora']} a {u['precio']:.2f}", acciones=n,
                 R=round(R, 2), usd=round(R * n * abs(en["precio"] - en["stop"]), 2))
    F = [x for x in (csv.DictReader(open(BIT)) if os.path.exists(BIT) else []) if x["fecha"] != fecha] + [f]
    ofi = os.path.join(RAIZ, "data/bitacora.csv")
    O = {x["fecha"]: x for x in csv.DictReader(open(ofi)) if x["activo"] == "NVDA" and x["plan"] == "1"} if os.path.exists(ofi) else {}
    for x in F:  # la oficial puede anotarse después: se completa al día siguiente
        if x["fecha"] in O:
            x["R_oficial"] = O[x["fecha"]]["resultado_R"] if O[x["fecha"]]["disparo"] == "si" else "no operó"
    F.sort(key=lambda x: x["fecha"])
    with open(BIT, "w", newline="") as fh:
        w = csv.DictWriter(fh, CAMPOS); w.writeheader(); w.writerows(F)
    ops = [float(x["R"]) for x in F if x["disparo"] == "si"]; of = [float(x["R_oficial"]) for x in F if x["R_oficial"] not in ("", "no operó")]
    fila = lambda n, R: f"| {n} | {len(R)} | {sum(r > 0 for r in R) / len(R):.0%} | {sum(R):+.2f} |" if R else f"| {n} | 0 | — | 0 |"
    L = ["# Comparación: versión en prueba y señal oficial (NVDA)", "", "Mismos días. Solo simulación, sin comisiones. Con menos de 30 operaciones no demuestra nada; el blog pide 900 con 65 % de acierto.", "",
         "| Versión | Operaciones | Acierto | Total en R |", "|---|---|---|---|", fila("En prueba (al pie de la letra)", ops), fila("Señal oficial", of), "",
         "| Fecha | Decisión | Noticias revisadas | Entrada | Salida | R en prueba | R oficial |", "|---|---|---|---|---|---|---|"]
    L += [f"| {x['fecha']} | {x['decision']} | {x['noticias_revisadas']} | {x['hora_entrada']} {x['entrada']} | {x['salida']} | {x['R'] if x['disparo'] == 'si' else 'no operó'} | {x['R_oficial'] or 'pendiente'} |" for x in F[-60:]]
    open(os.path.join(RAIZ, "PRUEBA.md"), "w").write("\n".join(L) + "\n")
    return f


def mirar_blog():
    """Entradas nuevas: resumen solo por ntfy; en el repositorio público, título y enlace."""
    E = [blog.entrada(e) for e in blog.pagina(1, intentos=1, timeout=15).get("entry", [])]
    v = cargar(VISTOS, None)
    if v is None:
        guardar(VISTOS, [{"url": p["url"]} for p in E]); return True
    ya = {x["url"] for x in v}; nuevas = [p for p in reversed(E) if p["url"] not in ya][:4]
    for p in nuevas:
        r, quien = ia_gratis.entrada_blog(p["titulo"], p["texto"])
        x = {"url": p["url"], "titulo": p["titulo"], "fecha": p["fecha"], "leida_por_ia": bool(r)}
        por_titulo = bool(re.search(r"\b(regla|reglas|unidad|gu[ií]a|manual|ley|reglamento|estrategia)\b", p["titulo"], re.I))  # no depende de la IA
        if r:
            r["cambia_regla"] |= por_titulo; x["posible_regla_nueva"] = r["cambia_regla"]
            c = "\n".join("• " + z for z in r["resumen"])
            if r["cambia_regla"]:
                c += (f"\n\nPosible regla nueva ({'cita comprobada' if r['literal'] else 'cita SIN comprobar'}): «{r['regla']}»" if r["regla"] else "\n\nPor el título, puede traer una regla.") + "\nNo se aplica sola: decide tú."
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
            c += [f"Entra si una vela de 5 min cierra {'sobre' if P['direccion'] == 'largo' else 'bajo'} {P['puerta']} ({hora_usuario('09:45')}–{hora_usuario(limite)})",
                  f"Stop {P['stop']} · O1 {P['objetivo1']} · O2 {P['objetivo2']} · cierra en la 3.ª vela si hay ganancia"]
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
        for e in ev:
            k = f"{e['tipo']}@{e['hora']}"
            if k in dia["avisos"]:
                continue
            c = f"NVDA {e['precio']:.2f} a las {hora_usuario(e['hora'])}" if "precio" in e else "Ninguna vela cumplió la regla."
            if e["tipo"] == "entrada":
                c = f"NVDA {P['direccion'].upper()} a {e['precio']:.2f} ({hora_usuario(e['hora'])}) · Stop {e['stop']:.2f} · {acciones(e['precio'], e['stop'])} acciones simuladas"
            if not avisar(TEXTO[e["tipo"]], c):
                break
            dia["avisos"].append(k); cambio = True
        if ev != dia.get("eventos"):
            dia["eventos"] = ev; cambio = True
    pm = int(plano[:2]) * 60 + int(plano[3:])
    if not P or (ev and ev[-1]["tipo"] in FINALES) or fin_dato > pm or hm >= "16:05":
        dia["resultado"] = anotar(fecha, dia, reg[-1]["close"]); dia["cerrado"] = True; cambio = True
        dia["velas_1m"] = [[x["datetime"][11:16]] + [round(x[k], 3) for k in ("open", "high", "low", "close")] for x in reg]
    if cambio:
        guardar(ruta, dia)
    return cambio, bool(dia.get("cerrado"))


def git(*a):
    return subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, text=True, timeout=90)


def subir(msg):
    git("add", "-A", "--", *[p for p in ("data/prueba", "PRUEBA.md") if os.path.exists(os.path.join(RAIZ, p))])
    if git("diff", "--cached", "--quiet").returncode:
        git("commit", "-q", "-m", msg)
    for i in range(5):
        if git("pull", "-q", "--rebase").returncode:
            git("rebase", "--abort")
        elif git("push", "-q").returncode == 0:
            return True
        time.sleep(4 * (i + 1))
    print("No se pudo subir a git"); return False


def bucle():
    git("pull", "-q", "--rebase")  # un flujo que esperó en cola arranca con archivos viejos
    t0, blog_t, fin, pendiente = time.time(), 0, False, False
    while time.time() - t0 < 4.9 * 3600:
        h = dt.datetime.now(NY); hm = h.strftime("%H:%M"); cambio = False
        if hm >= "16:10" or not mercado.abierto(h.date().isoformat()):
            break
        try:
            if not fin:
                cambio, fin = pasada()
        except (Exception, SystemExit):
            traceback.print_exc()
        try:
            if time.time() - blog_t > 1800:
                blog_t = time.time(); cambio |= mirar_blog()
        except (Exception, SystemExit) as e:
            print("Blog no disponible:", e)
        if cambio or pendiente:
            pendiente = not subir(f"Versión en prueba {h:%Y-%m-%d %H:%M} NY")
        time.sleep(300 if fin else 30)


def comprobar():
    """Revisa que todo responda, sin avisar ni operar."""
    n = preparar(dt.datetime.now(NY).date().isoformat())
    print("noticias revisadas:", n["noticias"]["revisado"], "|", n["noticias"].get("ia") or n["noticias"].get("error"))
    print("agenda:", n["agenda_ok"], n["agenda"])
    print("velas de hoy:", len(yahoo.velas("NVDA", "1m", "1d", True)))
    p = blog.entrada(blog.pagina(1, intentos=1, timeout=15)["entry"][0]); r, q = ia_gratis.entrada_blog(p["titulo"], p["texto"]); print("blog leído:", bool(r), "|", q)
    print("tema de ntfy configurado:", bool(os.environ.get("NTFY_TEMA")))
    if not os.path.exists(VISTOS): mirar_blog()
    print("subida a git:", subir("Versión en prueba: puesta en marcha"))


if __name__ == "__main__":
    if "--comprobar" in sys.argv:
        git("pull", "-q", "--rebase"); comprobar()
    elif "--una" in sys.argv:
        git("pull", "-q", "--rebase")
        print(pasada()); print("blog:", mirar_blog()); subir("Versión en prueba: pasada suelta") if "--subir" in sys.argv else None
    else:
        bucle()
