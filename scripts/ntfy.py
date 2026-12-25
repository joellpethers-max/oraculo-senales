"""Notificaciones ntfy.

    python scripts/ntfy.py senal AAAA-MM-DD        # resumen de la señal del día
    python scripts/ntfy.py resumen AAAA-MM-DD      # resultado del día + bitácora
    python scripts/ntfy.py texto "Título" "Mensaje"
"""
import csv, json, os, sys, time, urllib.error, urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(RAIZ, "config.json")))
REPO = "https://github.com/joellpethers-max/oraculo-senales/blob/main"


def hora_usuario(h):
    """HH:MM de Nueva York (hoy) -> HH:MM en la zona del usuario (config: zona_usuario, UTC-3)."""
    if not h or ":" not in str(h):
        return h
    import datetime as dt
    from zoneinfo import ZoneInfo
    hh, mm = map(int, str(h)[:5].split(":"))
    t = dt.datetime.now(ZoneInfo("America/New_York")).replace(hour=hh, minute=mm, second=0, microsecond=0)
    return t.astimezone(ZoneInfo(CFG.get("zona_usuario", "Etc/GMT+3"))).strftime("%H:%M")


def tema():
    t = os.environ.get("NTFY_TEMA")
    priv = os.path.join(RAIZ, "config_privado.json")
    if not t and os.path.exists(priv):
        t = json.load(open(priv)).get("ntfy_tema")
    if not t:
        raise SystemExit("Falta el tema de ntfy: secreto NTFY_TEMA o config_privado.json")
    return t


def enviar(titulo, mensaje, tags=None, prioridad=3, click=None):
    cuerpo = {"topic": tema(), "title": titulo, "message": mensaje, "priority": prioridad}
    if tags:
        cuerpo["tags"] = tags
    if click:
        cuerpo["click"] = click
    req = urllib.request.Request(CFG.get("ntfy_servidor", "https://ntfy.sh"), data=json.dumps(cuerpo).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    import time
    for intento in range(4):  # ntfy.sh limita por IP: reintento con espera
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if e.code != 429 or intento == 3:
                raise
            time.sleep(15 * (intento + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if intento == 3:
                raise
            time.sleep((2, 5, 10)[intento])


def fmt_plan(p, activo="NVDA"):
    if activo == "BTC":
        return (f"{p['direccion'].upper()} si vela 1H cierra {'>' if p['direccion'] == 'largo' else '<'} {p['puerta']:,.0f}\n"
                f"Stop {p['stop']:,.0f} · O1 {p['objetivo1']:,.0f} · O2 {p['objetivo2']:,.0f} · {p['cantidad_btc']} BTC")
    return (f"{p['direccion'].upper()} si vela 5m cierra {'>' if p['direccion'] == 'largo' else '<'} {p['puerta']} "
            f"({hora_usuario('09:35')}–{hora_usuario('11:30')})\n"
            + (f"Stop {p['stop']} (por cierre 5m) · O1 {p['objetivo1']} · O2 {p['objetivo2']} · ~{p['acciones']} acciones, se recalculan al entrar"
               if p.get('ejecucion') else f"Stop {p['stop']} · O1 {p['objetivo1']} · O2 {p['objetivo2']} · {p['acciones']} acciones (riesgo {p['riesgo_usd']} USD)")
            + (f"\nNo perseguir: no entrar si cierra más allá de {round(p['puerta'] + (1 if p['direccion'] == 'largo' else -1) * p['ejecucion']['no_perseguir_R'] * abs(p['puerta'] - p['stop']), 2)}"
               if (p.get('ejecucion') or {}).get('no_perseguir_R') else ""))


def senal(fecha, prefijo=""):
    s = json.load(open(os.path.join(RAIZ, "data/diario", fecha, "senal.json")))
    n, b = s["nvda"], s["btc"]
    L = [f"NVDA: {n['decision']}"]
    import mercado
    cerrada = not mercado.abierto(fecha); nuevo = cerrada or fecha >= CFG["oraculo"]["activo_desde"]
    if cerrada:
        L = ["NVDA: hoy no hay sesión, la Bolsa de Nueva York está cerrada."]
    elif nuevo:
        L = [f"NVDA: los tickets del Oráculo llegan a las {hora_usuario('09:31')}, con el precio real de apertura."]
    elif n.get("plan1"):
        L.append(fmt_plan(n["plan1"]))
    L += [] if nuevo else [f"Ecosistema {n['ecosistema']['estado']} · Hércules {n['hercules']['estado']}"] + n.get("motivos", [])
    L += ["", f"BTC: {b['decision']}"]
    if b.get("plan1"):
        L.append(fmt_plan(b["plan1"], "BTC"))
    tri = [f"{t['simbolo']} {t['1week']['nuevo']}" for t in s.get("triangulos", []) if (t.get("1week") or {}).get("nuevo")]
    if tri:
        L += ["", "Triángulos semanales: " + ", ".join(tri)]
    L += ["", ("" if cerrada else f"Plano {hora_usuario(mercado.horas(fecha)[1])}. ") + "Solo estudio, no asesoramiento."]
    if nuevo:
        return enviar(f"{prefijo}Señal {fecha}: BTC {b['decision']}", "\n".join(L), ["chart_with_upwards_trend"], 3, f"{REPO}/senales/{fecha}.md")
    tag = "chart_with_downwards_trend" if "CORTO" in n["decision"] else "chart_with_upwards_trend" if "COMPRAR" in n["decision"] else "pause_button"
    return enviar(f"{prefijo}Señal {fecha}: NVDA {n['decision']}", "\n".join(L), [tag], 4, f"{REPO}/senales/{fecha}.md")


def resumen(fecha):
    filas = list(csv.DictReader(open(os.path.join(RAIZ, "data/bitacora.csv")))) if os.path.exists(os.path.join(RAIZ, "data/bitacora.csv")) else []
    hoy = [f for f in filas if f["fecha"] == fecha and f["plan"] == "1"]
    ops = [f for f in filas if f["plan"] == "1" and f["disparo"] == "si"]
    R = [float(f["resultado_R"]) for f in ops]
    viejo = " (regla antigua)" if fecha >= CFG["oraculo"]["activo_desde"] else ""
    L = [f"{f['activo']}{viejo if f['activo'] == 'NVDA' else ''}: {f['decision']} · {f['disparo']} · {f['salida']} · {f['resultado_R']} R ({f['resultado_usd'] or 0} USD)" for f in hoy] or ["Sin filas para hoy"]
    gan = sum(1 for r in R if r > 0)
    L += ["", f"Acumulado: {len(ops)} operaciones · acierto {gan}/{len(ops)} ({(gan / len(ops) * 100 if ops else 0):.0f}%, meta 65%) · {sum(R):.2f} R"]
    if len(ops) < 30:
        L.append("Menos de 30 operaciones: la muestra aún no demuestra nada.")
    return enviar(f"Resultado {fecha}", "\n".join(L), ["bar_chart"], 3, f"{REPO}/BITACORA.md")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "senal":
        print(senal(sys.argv[2]))
    elif len(sys.argv) >= 3 and sys.argv[1] == "resumen":
        print(resumen(sys.argv[2]))
    elif len(sys.argv) >= 4 and sys.argv[1] == "texto":
        print(enviar(sys.argv[2], sys.argv[3]))
    else:
        sys.exit(__doc__)
