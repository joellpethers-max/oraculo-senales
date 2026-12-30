"""Señal principal de NVDA desde config.json -> oraculo.activo_desde: los tickets del Oráculo calculados a las 9:31 con las fórmulas del autor (oraculo.py).
Lo llama el bucle de prueba.py. SOLO SEÑAL Y BITÁCORA: nunca envía órdenes. Reglas y fuentes: ORACULO.md."""
import csv, datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contexto, letra_motor, mercado, oraculo, yahoo
from ntfy import enviar, hora_usuario
from yahoo import NY, RAIZ

CFG = json.load(open(os.path.join(RAIZ, "config.json"))); O = CFG["oraculo"]
BASE = os.path.join(RAIZ, "data/oraculo"); BIT = os.path.join(BASE, "bitacora.csv")
CAMPOS = ["fecha", "decision", "motivo", "hercules", "bloques", "disparo", "ticket", "hora_entrada", "entrada", "stop", "salida", "acciones", "R", "usd", "volumen_rel", "alerta95"]
MIN = lambda h: int(h[:2]) * 60 + int(h[3:5])
HORA = lambda m: f"{m // 60:02d}:{m % 60:02d}"
FIN = {"doji", "objetivo2", "stop", "breakeven", "trailing", "vela3", "plano", "sin_gatillo"}
TXT = {"objetivo1": "OBJETIVO 1: cierra la mitad y stop a la entrada", "objetivo2": "OBJETIVO 2: cierra el resto", "stop": "STOP: cierra todo",
       "breakeven": "STOP EN LA ENTRADA: cierra el resto", "trailing": "TRAILING: cierra el resto (EMA 9)", "vela3": "3.ª VELA: cierra todo, gane o pierda", "doji": "VELA CONTRARIA (lápida o libélula): cierra todo ya", "plano": "FIN DE SESIÓN: cierra todo"}
activo = lambda fecha: fecha >= O["activo_desde"]


def cargar(r, d):
    return json.load(open(r)) if os.path.exists(r) else d


def avisar(t, c, p=3):
    try:
        enviar(t, c, ["chart_with_upwards_trend"], p); return True
    except (Exception, SystemExit) as e:
        print("ntfy falló:", e); return False


def signo(x, umbral=0):
    return 0 if x is None or abs(x) < umbral or x == 0 else 1 if x > 0 else -1


def previo(fecha):
    """Noticias, sentimiento, agenda, resultados y noche. Lo que no se pueda leer queda escrito como SIN revisar."""
    import prueba  # noticias por IA gratuita y agenda ya escritas ahí
    r = prueba.preparar(fecha); n = r["noticias"]; r["quien"] = n.get("ia") if n["revisado"] else None
    c = cargar(os.path.join(RAIZ, "data/diario", fecha, "noticias.json"), None)
    if c and not any("Respaldo" in str(x) for x in c.get("ruido", [])):  # triaje leído por Claude a las 9:20: manda sobre la IA gratuita
        r["quien"] = "Claude"; n.update(revisado=True, propio=c.get("propio", []), hercules=c.get("hercules"), direccion=c.get("direccion"))
        if c.get("bloques"): n["bloques"] = c["bloques"]
    s = {}
    for k in ("SOXX", "NQ=F", "^KS11", "^N225"):
        try: s[k] = contexto.variacion(k, fecha)["cambio_pct"]
        except Exception: s[k] = None
    r["sentimiento"] = s; b = dict(n.get("bloques") or {})
    if b:  # el bloque común necesita que los titulares y el sector digan lo mismo
        v = b.get("comun", 0) + signo(s["SOXX"], .5) + signo(s["^KS11"], 1); b["comun"] = signo(v)
    r["bloques"] = b or None
    f = O.get("resultados_nvda") or []; r["resultados"] = "SI" if fecha in f else "NO" if any(x > fecha for x in f) else "SIN revisar"
    return r


def tramos(V, fecha, noche):
    """Parte las velas de 1 min de Yahoo en los tramos de su ciclo 23/5. noche: (máx, mín) o None."""
    ant = mercado.dia_habil_anterior(fecha); f = lambda v: [MIN(v["datetime"][11:16]), v["open"], v["high"], v["low"], v["close"]]
    d = {ant: [], fecha: []}
    for v in V:
        if v["datetime"][:10] in d: d[v["datetime"][:10]].append(f(v))
    A, H = d[ant], d[fecha]; reg = [v for v in H if 570 <= v[0] < mercado.fin_sesion(fecha)]; pre = [v for v in H if 240 <= v[0] < 570]
    antes = [f(v) for v in V if v["datetime"][:10] < fecha]; c = mercado.fin_sesion(ant)  # con cierre anticipado, «las 16:00» son las 13:00 (comprobado con su tabla del 30-nov-2026)
    ra = [v for v in A if 570 <= v[0] < c]; sr = [f(v) for v in V if v["datetime"][:10] < fecha and 570 <= MIN(v["datetime"][11:16]) < mercado.fin_sesion(v["datetime"][:10])]
    N = [[0, noche[1], noche[0], noche[1], noche[1]]] if noche else None
    if len(ra) < 180 or len(pre) < 60 or not reg or reg[0][0] != 570 or pre[-1][0] < 565:  # sin el final del pre-mercado la tabla no vale
        return None, reg, pre
    T = oraculo.tabla(ra, [v for v in A if c <= v[0] < 1200], N, pre, reg[0][1], sr[-1200:], (antes + pre)[-1200:])
    return T, reg, pre


def leer_noche(fecha):
    """Máximo y mínimo de 21:00 a 4:00, con el minuto de las 21:00: así lo mide el autor (28-dic-2026: «a las 9:01 PM abrió en su máximo exacto, 142,51»)."""
    x = cargar(os.path.join(RAIZ, "data/diario", fecha, "nocturna.json"), {}).get("sip") or {}
    return (x["maximo"], x["minimo"]) if x.get("velas") else None


def regimen(V, fecha, T, noche_ant):
    """Régimen entre sesiones (7, 8, 22, 23 y 24-dic-2026): cuánto cambian de media los niveles de la sesión de ayer (Bloque 1) y los de la madrugada
    y la campana (Bloque 2) frente al día anterior. Mismo signo = Expansión Tendencial, +1 o -1. Signo contrario (Neutralización) o sin datos = 0."""
    A, _, _ = tramos(V, mercado.dia_habil_anterior(fecha), noche_ant)
    if not A: return 0, None
    m = lambda K: (lambda d: sum(d) / len(d))([T[k] - A[k] for k in K if T.get(k) and A.get(k)])
    b1, b2 = m(("max_ayer", "min_ayer", "cierre_4pm", "corte_8pm")), m(("max_noche", "min_noche", "max_pm", "min_pm", "apertura"))
    return (signo(b1) if signo(b1) == signo(b2) else 0), [round(b1, 2), round(b2, 2)]


def perdida_acumulada():
    return sum(float(x["usd"] or 0) for x in csv.DictReader(open(BIT))) if os.path.exists(BIT) else 0.


def escenario(por):
    """Solo informa. Simulación de feb-2021 a dic-2026 (744 operaciones, con costos): sincronía de medias sin la Ley de los 3 Términos en contra, +0,10 R en 128; el resto, -0,01 R en 616."""
    if por.startswith("sincronía") and "3 Términos" not in por: return "Escenario: medias en sincronía, el que mejor fue en la simulación (+0,10 R de media; no demostrado)."
    return "Escenario: la dirección no viene de la sincronía de medias; en la simulación, estos casos ni ganaron ni perdieron."


def decidir(T, P):
    """Devuelve (decisión, motivo, {1: ticket, -1: ticket}). P: previo()."""
    n = P["noticias"]; s, por = oraculo.direccion(T); N = oraculo.escalera(T); b = P["bloques"] or {}
    if perdida_acumulada() <= -CFG["capital_usd"] * CFG["cortafuegos_pct"] / 100: return "NO OPERAR", "cortafuegos del 33 %", {}
    if P["resultados"] == "SI": return "NO OPERAR", "hoy hay resultados de NVIDIA", {}
    if P["resultados"] != "NO": return "NO OPERAR", "no se sabe la fecha de los próximos resultados de NVIDIA", {}
    if not P["agenda_ok"]: return "NO OPERAR", "no se pudo revisar la agenda económica", {}
    h = n.get("hercules"); hd = signo({"alcista": 1, "bajista": -1}.get(n.get("direccion"), 0))
    if h is None:  # IA gratuita: además, NVDA debe separarse del sector en ese sentido
        x = P["sentimiento"]["SOXX"]; h = "SI" if n.get("propio") and hd and x is not None and hd * (T["gap"] / T["cierre_4pm"] * 100 - x) >= 1 else "NO"
    P["hercules"] = h; t3 = [b.get(k, 0) for k in ("propio", "comun", "ruido")]; tres = t3[0] if t3[0] and len(set(t3)) == 1 else 0
    if tres and P.get("quien") != "Claude" and tres * T["gap"] / T["cierre_4pm"] * 100 < 1:  # leído solo por la IA gratuita: el precio debe confirmarlo [fijado: 1 %]
        P["tres_sin_confirmar"] = tres; tres = 0
    P["tres_de_tres"] = tres; X = {}
    if h == "SI" and hd: s, por = hd, "Hércules SÍ: noticia propia " + ("alcista" if hd > 0 else "bajista")   # sus planes del 6 y 18-nov-2026
    elif tres: s, por = tres, "los 3 bloques de noticias " + ("a favor de subir" if tres > 0 else "a favor de bajar")  # su plan del 10-nov-2026
    if not s and T.get("regimen"):  # Ticket #1 del 24-dic-2026: «Expansión Tendencial»
        if oraculo.alerta95(T) == -T["regimen"]: return "NO OPERAR", "la expansión tendencial y la Alerta 95 % marcan lados contrarios", {}  # el 11-dic-2026 siguió la alerta, no la expansión
        s = T["regimen"]; por = "expansión tendencial " + ("alcista" if s > 0 else "bajista") + ": ayer y la madrugada empujan hacia el mismo lado"
    if not s:  # «Doble coincidencia = dirección marcada» (22-dic-2026), pero el 29-dic-2026 el autor la leyó al revés: sola ya no da dirección (aprobado por el usuario); solo frena lo contrario
        if P.get("coincidencia"): por += f"; se repite el {'máximo' if P['coincidencia'] > 0 else 'mínimo'} de la noche, pero el autor lo ha leído en los dos sentidos"
        return "NO OPERAR", por, {}
    for k in (s, -s):
        if h == "SI" and hd == -k: continue                        # Hércules en contra
        if tres == -k: continue                                    # los 3 bloques en contra
        t = oraculo.ticket(T, k, N); t["numero"] = 1 if k == s else 2
        if P.get("coincidencia") == -k: continue                   # récord repetido: dirección marcada en contra
        X[k] = {a: round(v, 2) if isinstance(v, float) else v for a, v in t.items()}
    an = T.get("tres_terminos") or 0
    if an and -an in X:  # Ley de los 3 Términos: no se va contra la reversión avisada; el otro ticket sigue
        del X[-an]; por += "; la Ley de los 3 Términos avisa reversión " + ("al alza" if an > 0 else "a la baja")
        if X: return "LARGO" if an > 0 else "CORTO", por, X
        return "NO OPERAR", por, {}
    if s not in X: return "NO OPERAR", por + "; pero el récord repetido de la noche marca lo contrario", {}
    return "LARGO" if s > 0 else "CORTO", por, X


def acciones(pe, stop):
    r = CFG["capital_usd"] * CFG["riesgo_por_operacion_pct"] / 100; d = abs(pe - stop)
    if not d: return 0
    n = int(r // d); n -= n * d >= r
    return max(0, min(n, int(CFG["techo_capital_usd"] * CFG.get("fraccion_por_disparo", 1) // pe)))


def simular(X, reg, sem, veta, plano, limite, fin):
    """Los dos tickets armados a la vez; el primero que entra anula al otro (OCO). Devuelve (lado, eventos)."""
    V = [{"datetime": f"2000-01-01 {v[0] // 60:02d}:{v[0] % 60:02d}:00", "open": v[1], "high": v[2], "low": v[3], "close": v[4]} for v in reg]
    R = {k: letra_motor.simular(p, V, sem, plano, limite, fin, x={"inicio": "09:45", "vela3": "siempre", "doji_contra": True, "no_perseguir_R": 1.0, "veta": veta}) for k, p in X.items()}
    E = [(e["hora"], k) for k, ev in R.items() for e in ev if e["tipo"] == "entrada"]
    if E: k = min(E)[1]; return k, [e for e in R[k] if e["tipo"] != "no_persigue"]
    ev = next(iter(R.values()), []); return None, [e for e in ev if e["tipo"] == "sin_gatillo"]


def pasada(ahora=None, velas=None, prep=None, avisa=avisar):
    """Una revisión. Devuelve (cambió, terminó)."""
    ahora = ahora or dt.datetime.now(NY).replace(tzinfo=None, second=0, microsecond=0); fecha, hm = ahora.date().isoformat(), ahora.strftime("%H:%M")
    if not mercado.abierto(fecha) or not activo(fecha): return False, True
    ruta = os.path.join(BASE, fecha + ".json"); dia = cargar(ruta, {"fecha": fecha, "avisos": []})
    if dia.get("cerrado"): return False, True
    if hm < "09:31": return False, False
    limite, plano = mercado.horas(fecha); cambio = False; E = dia.get("eventos") or []
    # si falta el precio con una operación abierta, se avisa igual de cerrar: la 3.ª vela acaba a los 15 min de entrar
    if E and E[-1]["tipo"] not in (*FIN, "sin_gatillo") and "sin_precio" not in dia["avisos"] and MIN(hm) >= MIN(next(z["hora"] for z in E if z["tipo"] == "entrada")) + 30:
        if avisa("CIERRA la operación de NVDA", "Ya han pasado las 3 velas y falta el precio para calcular el resultado. Míralo en tu gráfico.", 5):
            dia["avisos"].append("sin_precio"); json.dump(dia, open(ruta, "w"), ensure_ascii=False, indent=1); cambio = True
    V = velas if velas is not None else yahoo.velas("NVDA", "1m", "5d", True, ahora)
    if "decision" not in dia:
        if velas is None:
            import prueba; prueba.git("pull", "-q", "--rebase")     # noticias.json y nocturna.json que sube Claude a las 9:20
        noche = leer_noche(fecha)
        T, reg, pre = tramos(V, fecha, noche)
        if not T:
            print(hm, "Oráculo: faltan velas")
            if hm >= "09:45" and "sin_datos" not in dia["avisos"] and avisa("NVDA: sin datos, no operar", "Faltan velas de hoy. Se sigue intentando; si llegan, sale el plan.", 4):
                dia["avisos"].append("sin_datos"); os.makedirs(BASE, exist_ok=True); json.dump(dia, open(ruta, "w"), ensure_ascii=False, indent=1); return True, False
            return False, hm > "16:05"
        # la apertura decide el Radar 3: hasta las 10:00 se espera a tener la oficial, repetida en dos consultas con un minuto de diferencia
        if velas is None and hm < "10:00":
            ap = yahoo.APERTURA.get(fecha); v = dia.get("apertura_vista")
            if not ap: print(hm, "Oráculo: esperando la apertura oficial"); return False, False
            if not v or v[1] != ap:
                dia["apertura_vista"] = [hm, ap]; os.makedirs(BASE, exist_ok=True); json.dump(dia, open(ruta, "w"), ensure_ascii=False, indent=1); return True, False
            if v[0] == hm: return False, False
        dia["apertura_oficial"] = velas is not None or fecha in yahoo.APERTURA
        if prep is None and hm < "09:44":  # sin agenda se espera: hasta las 9:45 no se entra
            import prueba
            try: prueba.agenda(fecha)
            except Exception as e: print(hm, "Oráculo: esperando la agenda:", str(e)[:100]); return False, False
        try: T["regimen"], T["bloques_var"] = regimen(V, fecha, T, leer_noche(mercado.dia_habil_anterior(fecha)))
        except Exception as e: print(hm, "Oráculo: sin régimen:", type(e).__name__, str(e)[:100]); T["regimen"], T["bloques_var"] = 0, None
        P = prep or previo(fecha); P["noche"] = bool(noche); P["coincidencia"] = 0
        if noche:
            a, c = (round(abs(noche[i] - T[k]), 2) <= O["tolerancia_record_usd"] for i, k in ((0, "max_pm"), (1, "min_pm")))
            P["coincidencia"] = 1 if a and not c else -1 if c and not a else 0
        d, por, X = decidir(T, P)
        if not dia["apertura_oficial"]: d, por, X = "NO OPERAR", "no llegó la apertura oficial de NVDA", {}
        dia.update(decision=d, motivo=por, tickets={str(k): v for k, v in X.items()}, previo=P, alerta95=oraculo.alerta95(T), calculado_ny=hm, escalera=dict(sorted(((k, round(v, 2)) for k, v in oraculo.escalera(T).items()), key=lambda z: -z[1])),
                   tabla={k: ({a: round(b, 2) for a, b in v.items()} if isinstance(v, dict) else v if isinstance(v, list) else round(v, 2) if v is not None else None) for k, v in T.items()})
        cambio = True
    else:
        _, reg, pre = tramos(V, fecha, None)
    P, X = dia["previo"], {int(k): v for k, v in dia["tickets"].items()}
    if "plan" not in dia["avisos"]:
        c = [dia["motivo"].capitalize()]
        for k, t in sorted(X.items(), key=lambda z: z[1]["numero"]):
            c.append(f"Ticket #{t['numero']} {t['direccion'].upper()}: si una vela de 5 min cierra {'sobre' if k > 0 else 'bajo'} {t['puerta']} · stop {t['stop']} · O1 {t['objetivo1']} · O2 {t['objetivo2']} · unas {acciones(t['puerta'], t['stop'])} acciones")
        if X: c.append(escenario(dia["motivo"]))
        if X: c.append(f"Entrada de {hora_usuario('09:45')} a {hora_usuario(limite)}. El primero que salte anula al otro.")
        nb = lambda v: {1: "a favor", -1: "en contra", 0: "neutro"}[v]; b = P["bloques"]
        c.append(f"Noticias: {P['quien'] or 'SIN revisar'} · Hércules {P.get('hercules', 'NO')}" + (f" · propias {nb(b.get('propio', 0))}, comunes {nb(b.get('comun', 0))}, ruido {nb(b.get('ruido', 0))}" if b else ""))
        s = P["sentimiento"]; c.append("Sentimiento: " + ", ".join(f"{a} {s[k]:+.1f}%" if s[k] is not None else f"{a} sin dato" for k, a in (("SOXX", "chips"), ("NQ=F", "Nasdaq"), ("^KS11", "Corea"), ("^N225", "Japón"))))
        if dia.get("alerta95"): c.append("Alerta 95 % " + ("alcista" if dia["alerta95"] > 0 else "bajista") + ": abre pegada al " + ("máximo" if dia["alerta95"] > 0 else "mínimo") + " de la madrugada. Solo informa, no cambia el plan.")
        if P["agenda"]: c.append("Hoy: " + ", ".join(hora_usuario(z[:5]) + z[5:] for z in P["agenda"]))
        if not P["noche"]: c.append("Sin datos de la noche: Radar 3 calculado solo con el pre-mercado.")
        if avisa(f"NVDA {dia['decision']} · {fecha}", "\n".join(c) + "\nSolo señal, no asesoramiento.", 4): dia["avisos"].append("plan"); cambio = True
    fin = reg[-1][0] + 1 if reg else 0; ev, k = [], None
    if X:
        sem = {}
        for v in pre: sem[v[0] // 5] = v[4]
        pl = min(plano, "13:55") if P.get("fed") else plano
        k, ev = simular(X, reg, [sem[j] for j in sorted(sem)], P["veta"], pl, limite, fin)
        for e in ev:
            cl = f"{e['tipo']}@{e['hora']}"
            if cl in dia["avisos"]: continue
            if e["tipo"] == "entrada":
                t = X[k]; m = (f"ENTRADA {t['direccion'].upper()} (ticket #{t['numero']})", f"NVDA {e['precio']:.2f} a las {hora_usuario(e['hora'])} · stop {t['stop']} (cierre de 5 min) · O1 {t['objetivo1']} · O2 {t['objetivo2']} · {acciones(e['precio'], t['stop'])} acciones · cierra como tarde a las {hora_usuario(HORA(MIN(e['hora']) + 15))}", 5)
            elif e["tipo"] == "sin_gatillo": m = ("Sin entrada hoy", "Ningún ticket saltó a tiempo.", 2)
            else: m = (TXT[e["tipo"]], f"NVDA {e['precio']:.2f} a las {hora_usuario(e['hora'])}", 5)
            tarde = MIN(hm) - MIN(e["hora"])
            if tarde > 5 and e["tipo"] != "sin_gatillo": m = (f"TARDE ({tarde} min) · " + m[0], m[1] + ("\nEl precio ya se ha movido: no perseguir la entrada." if e["tipo"] == "entrada" else ""), m[2])
            if not avisa(*m): break
            dia["avisos"].append(cl); cambio = True
        if ev != dia.get("eventos"): dia["eventos"], dia["lado"] = ev, k; cambio = True
        b = fin // 5 * 5 + 5; pa = f"preaviso@{HORA(b)}"  # preaviso: en los 2 últimos minutos de la vela, si cerrara como está ahora habría entrada
        if not ev and 585 <= b <= MIN(limite) and 0 < b - fin <= 2 and pa not in dia["avisos"] and sum(z.startswith("preaviso") for z in dia["avisos"]) < 3:
            k2, e2 = simular(X, reg, [sem[j] for j in sorted(sem)], P["veta"], pl, limite, b)
            if k2 and e2 and e2[0]["tipo"] == "entrada" and e2[0]["hora"] == HORA(b):
                t = X[k2]
                if avisa(f"PREPÁRATE: posible {t['direccion'].upper()} de NVDA", f"Si la vela cierra así a las {hora_usuario(HORA(b))}, habrá entrada cerca de {reg[-1][4]:.2f} · stop {t['stop']}.\nTodavía NO entres: espera el aviso de ENTRADA.", 4): dia["avisos"].append(pa); cambio = True
    if not X or (ev and ev[-1]["tipo"] in FIN) or fin > MIN(plano) or hm >= "16:05":
        if k: dia["volumen_rel"] = volumen_rel(V, fecha, next(z["hora"] for z in ev if z["tipo"] == "entrada"))
        dia["resultado"] = anotar(dia, k, ev, reg[-1][4] if reg else None); dia["cerrado"] = True; dia["velas_1m"] = reg; cambio = True
        r = dia["resultado"]
        if r["disparo"] == "si": avisa(f"Resultado NVDA: {r['R']:+.2f} R", f"{r['usd']:+.2f} USD simulados con {r['acciones']} acciones.\n" + acumulado(), 3)
    if cambio:
        os.makedirs(BASE, exist_ok=True); json.dump(dia, open(ruta, "w"), ensure_ascii=False, indent=1)
    return cambio, bool(dia.get("cerrado"))


def acumulado():
    R = [float(x["R"]) for x in csv.DictReader(open(BIT)) if x["disparo"] == "si"] if os.path.exists(BIT) else []
    return f"Acumulado: {len(R)} operaciones, {sum(r > 0 for r in R) / len(R):.0%} de acierto (el autor pide 65 % en 900), {sum(R):+.2f} R." if R else "Sin operaciones todavía."


def volumen_rel(V, fecha, hora):
    """Volumen de la vela de 5 min que dio la entrada entre la media de las 20 anteriores de sesión. Solo se anota: aún no filtra."""
    G = {}
    for v in V:
        m = MIN(v["datetime"][11:16])
        if 570 <= m < 960: c = (v["datetime"][:10], m // 5); G[c] = G.get(c, 0) + v.get("volume", 0)
    K = sorted(G); c = (fecha, MIN(hora) // 5 - 1)
    if c not in G or K.index(c) < 20: return ""
    i = K.index(c); m = sum(G[k] for k in K[i - 20:i]) / 20
    return round(G[c] / m, 2) if m else ""


def anotar(dia, k, ev, ultimo):
    f = dict.fromkeys(CAMPOS, ""); b = dia["previo"]["bloques"]
    f.update(fecha=dia["fecha"], decision=dia["decision"], motivo=dia["motivo"], hercules=dia["previo"].get("hercules", ""), bloques=" ".join(f"{a}{v:+d}" for a, v in b.items()) if b else "sin revisar", disparo="no", R=0, usd=0, alerta95=dia.get("alerta95", ""))
    if k:
        t = dia["tickets"][str(k)]; e = next(z for z in ev if z["tipo"] == "entrada"); n = acciones(e["precio"], t["stop"]); R = letra_motor.en_r(t, ev, ultimo, O["costo_pct"] / 100)
        f.update(disparo="si", volumen_rel=dia.get("volumen_rel", ""), ticket=t["numero"], hora_entrada=e["hora"], entrada=round(e["precio"], 2), stop=t["stop"], salida=" + ".join(f"{z['tipo']} {z['hora']} {z['precio']:.2f}" for z in ev if z["tipo"] not in ("entrada", "sin_gatillo")),
                 acciones=n, R=round(R, 2), usd=round(R * n * abs(e["precio"] - t["stop"]), 2))
    F = [x for x in (csv.DictReader(open(BIT)) if os.path.exists(BIT) else []) if x["fecha"] != dia["fecha"]] + [f]; F.sort(key=lambda x: x["fecha"]); os.makedirs(BASE, exist_ok=True)
    with open(BIT, "w", newline="") as h: w = csv.DictWriter(h, CAMPOS); w.writeheader(); w.writerows(F)
    return f
