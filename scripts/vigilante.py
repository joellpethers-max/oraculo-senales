"""Vigilante en vivo de NVDA. Una pasada = una revisión. Lo ejecutan:
  - scripts/bucle.py (GitHub Actions, workflow vivo.yml): en continuo cada 20 s de 9:00 a 16:00 NY.
  - workflow vigilante.yml: respaldo cada 5-10 min si el bucle no está corriendo.

Cada pasada:
  1. Festivo de la NYSE -> no hace nada.
  2. Mira si el blog publicó un Oráculo nuevo y lo notifica (texto solo por ntfy; en el repositorio, título y enlace).
  3. Si a las 9:27 NY no hay señal de Claude, genera la SEÑAL DE RESPALDO (misma regla, Hércules = NO).
  4. Aplica el plan con scripts/motor.py sobre velas CERRADAS de Yahoo y notifica cada evento nuevo.
  5. Al terminar la operación o la sesión, anota la bitácora (evaluar.py) y envía el resumen del día.
Nunca envía órdenes.
"""
import datetime as dt, json, os, sys, time
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(__file__))
from datos import escribir, agrupar
from motor import eventos
from ntfy import enviar, hora_usuario, REPO
import yahoo, blog, mercado
from ntfy import CFG

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NY = ZoneInfo("America/New_York")
HORA_RESPALDO = "09:27"
_ULTIMO_BLOG = [0.0]  # en el bucle continuo el blog se mira cada 5 min; en una pasada suelta, siempre


def avisar(*a, **k):
    """ntfy sin romper la pasada: devuelve True si salió."""
    try:
        enviar(*a, **k); return True
    except Exception as e:
        print("ntfy falló; se reintenta en la próxima pasada:", e); return False

TEXTO = {"entrada": ("🔔 ENTRADA", 5), "objetivo1": ("🎯 OBJETIVO 1: cierra la mitad y stop a la entrada", 4),
         "objetivo2": ("🏁 OBJETIVO 2: cierra el resto", 4), "stop": ("🛑 STOP", 5), "breakeven": ("⚖️ STOP EN LA ENTRADA (break-even)", 4),
         "plano": ("⏰ PLANO: cierra lo que quede", 4), "sin_gatillo": ("⏸️ Sin gatillo hoy: no se opera", 2),
         "no_persigue": ("✋ Gatillo demasiado lejos: NO entrar, se espera retroceso", 4),
         "trailing": ("📉 TRAILING: cierra el resto (vela 5 min cruzó la EMA 9)", 4)}
FINALES = {"objetivo2", "stop", "breakeven", "plano", "sin_gatillo", "trailing"}


def revisar_blog():
    ruta = os.path.join(RAIZ, "data/blog/oraculos.jsonl")
    vistos = {json.loads(l)["url"] for l in open(ruta)} if os.path.exists(ruta) else set()
    nuevos = [blog.entrada(e) for e in blog.pagina(1, intentos=1, timeout=10).get("entry", [])]
    nuevos = [p for p in nuevos if "Oráculo" in p["titulo"] and p["url"] not in vistos]
    for p in reversed(nuevos):
        plan = blog.plan_oraculo(p)
        msg = "\n".join(l[:180] for l in plan[:12]) or "(sin líneas de plan reconocibles)"
        enviar("📜 Oráculo del blog publicado", f"{p['titulo']}\n\n{msg}", ["scroll"], 3, p["url"])
        with open(ruta, "a") as fh:
            fh.write(json.dumps({"titulo": p["titulo"], "url": p["url"], "publicado": p["publicado"]}, ensure_ascii=False) + "\n")
    return bool(nuevos)


def respaldo(fecha, carpeta):
    """Señal automática si Claude no publicó a tiempo."""
    import senal
    yahoo.diario("NVDA", fecha)
    try:
        yahoo.premercado(fecha)
    except SystemExit as e:
        print("Pre-mercado no disponible:", e)
    ruta_n = os.path.join(carpeta, "noticias.json")
    if not os.path.exists(ruta_n):
        json.dump({"hercules": "NO", "direccion": None, "propio": [], "comun": [],
                   "ruido": ["Respaldo automático: sin triaje de noticias (Hércules = NO por defecto)"]},
                  open(ruta_n, "w"), ensure_ascii=False, indent=1)
    s, _ = senal.generar(fecha, respaldo=True)
    return s


def avisar_respaldo(fecha, vivo):
    from ntfy import senal as ntfy_senal
    try:
        ntfy_senal(fecha, prefijo="[Respaldo automático] ")
        vivo["notificados"].append("respaldo"); return True
    except Exception as e:
        print("Aviso de la señal de respaldo pendiente:", e); return False


def cerrar_dia(fecha, vivo):
    """Bitácora y resumen automáticos (una vez por día)."""
    if "bitacora" in vivo["notificados"]:
        return False
    import evaluar
    from ntfy import resumen
    err, ant = [], mercado.dia_habil_anterior(fecha)
    pasos = [("NVDA", lambda: evaluar.main(fecha)),  # cada paso por separado: si uno falla, los demás siguen
             ("BTC del día anterior", lambda: os.path.exists(os.path.join(RAIZ, "data/diario", ant, "senal.json")) and evaluar.main(ant)),
             ("resumen", lambda: resumen(fecha))]
    for nombre, paso in pasos:
        try:
            paso()
        except (Exception, SystemExit) as e:
            print("Bitácora automática:", nombre, e); err.append(f"{nombre}: {e}")
    if err:
        avisar("⚠️ Bitácora incompleta", f"{fecha}: " + "; ".join(err), ["warning"], 3)
    vivo["notificados"].append("bitacora")
    return True


def main(ahora=None):
    ahora = ahora or dt.datetime.now(NY).replace(tzinfo=None, second=0, microsecond=0)
    fecha = ahora.date().isoformat()
    hm = ahora.strftime("%H:%M")
    callar = fecha >= CFG["oraculo"]["activo_desde"]  # la regla antigua de NVDA solo se anota: avisa oraculo_vivo.py
    if not mercado.abierto(fecha):
        print("Mercado cerrado (fin de semana o festivo NYSE)"); return False
    limite, plano = mercado.horas(fecha)
    cambios = False
    try:
        if time.time() - _ULTIMO_BLOG[0] >= 300:  # el blog, cada 5 min y con espera corta: nunca frena la vigilancia
            _ULTIMO_BLOG[0] = time.time()
            cambios |= revisar_blog()
    except (Exception, SystemExit) as e:
        print("Blog no disponible:", e)
    carpeta = os.path.join(RAIZ, "data/diario", fecha)
    os.makedirs(carpeta, exist_ok=True)
    ruta_vivo = os.path.join(carpeta, "vivo.json")
    vivo = json.load(open(ruta_vivo)) if os.path.exists(ruta_vivo) else {"notificados": []}
    ruta_senal = os.path.join(carpeta, "senal.json")
    if not os.path.exists(ruta_senal):
        if hm < HORA_RESPALDO:
            print("Esperando la señal de Claude"); return guardar(ruta_vivo, vivo, cambios)
        try:
            respaldo(fecha, carpeta); cambios = True
        except (Exception, SystemExit) as e:
            if "falta_senal" not in vivo["notificados"] and avisar("⚠️ Sin señal hoy", f"No se pudo generar la señal de {fecha}: {e}", ["warning"], 4):
                vivo["notificados"].append("falta_senal")
            return guardar(ruta_vivo, vivo, True)
    s_dia = json.load(open(ruta_senal))
    if str(s_dia.get("origen", "")).startswith("respaldo") and "respaldo" not in vivo["notificados"]:
        cambios |= avisar_respaldo(fecha, vivo)  # se reintenta hasta que el aviso salga
    n = s_dia["nvda"]
    p = n.get("plan1")
    # Plan congelado: si Claude publica tarde y el plan cambia, se avisa; tras la entrada no se cambia nunca.
    if p and vivo.get("plan") and vivo["plan"] != p:
        if any(k.startswith("entrada@") for k in vivo["notificados"]):
            p = vivo["plan"]
        elif callar or avisar("🔄 Plan actualizado", f"Nuevo plan NVDA: {p['direccion'].upper()} si vela 5m cierra "
                    f"{'>' if p['direccion'] == 'largo' else '<'} {p['puerta']} · Stop {p['stop']} · O1 {p['objetivo1']} · O2 {p['objetivo2']}", ["arrows_counterclockwise"], 4):
            vivo["plan"] = p; cambios = True
        else:
            p = vivo["plan"]
    if p and not vivo.get("plan"):
        vivo["plan"] = p; cambios = True
    if not p:
        if hm >= plano:
            cambios |= cerrar_dia(fecha, vivo)
        print("Sidelines:", n["decision"]); return guardar(ruta_vivo, vivo, cambios)
    if hm < "09:35":
        print("Aún no hay velas de 5 min cerradas (la primera cierra a las 9:35)"); return guardar(ruta_vivo, vivo, cambios)
    v1 = [x for x in yahoo.velas("NVDA", "1m", "1d", False, ahora) if x["datetime"][:10] == fecha and "09:30" <= x["datetime"][11:16] < "16:00"]
    if not v1:
        print("Yahoo sin velas de hoy"); return guardar(ruta_vivo, vivo, cambios)
    # solo hasta donde Yahoo ya publicó: una vela de 5 min no se da por cerrada si falta su último minuto
    ult = dt.datetime.strptime(v1[-1]["datetime"], "%Y-%m-%d %H:%M:%S")
    ahora_d = min(ahora, ult + dt.timedelta(minutes=1))
    v5 = [x for x in agrupar(v1, 5) if dt.datetime.strptime(x["datetime"], "%Y-%m-%d %H:%M:%S") + dt.timedelta(minutes=5) <= ahora_d]
    pm5 = os.path.join(carpeta, "premercado_5m.csv")
    from datos import leer
    semilla = [x["close"] for x in leer(pm5) if x["datetime"][11:16] < "09:30"] if os.path.exists(pm5) else []
    ev = eventos(p, v5, v1, ahora_d, plano=plano, limite_entrada=limite, ema_previas=semilla)
    for e in ev:
        clave = f"{e['tipo']}@{e['hora']}"
        if clave in vivo["notificados"]:
            continue
        titulo, prio = TEXTO[e["tipo"]]
        if e["tipo"] == "entrada":
            cuerpo = (f"NVDA {p['direccion'].upper()} a {e['precio']} (vela cerrada a las {hora_usuario(e['hora'])})\n"
                      f"Stop {p['stop']}{' (por cierre 5m)' if (p.get('ejecucion') or {}).get('stop_por_cierre_min') else ''} · O1 {p['objetivo1']} · O2 {p['objetivo2']} · "
                      f"{e.get('acciones', p['acciones'])} acciones" + (f" (riesgo real {e['riesgo_usd']} USD)" if 'riesgo_usd' in e else ""))
        elif e["tipo"] == "sin_gatillo":
            cuerpo = f"Ninguna vela de 5 min cerró más allá de {p['puerta']} (dentro de 1R) antes de las {hora_usuario(limite)}."
        elif e["tipo"] == "no_persigue":
            cuerpo = (f"La vela cerró a {e['precio']} ({hora_usuario(e['hora'])}), demasiado lejos de la puerta {p['puerta']}. "
                      f"Solo se entra si una vela posterior cierra entre la puerta y 1R antes de las {hora_usuario(limite)}.")
        else:
            cuerpo = f"NVDA {e['precio']} a las {hora_usuario(e['hora'])}"
        if not callar and not avisar(titulo, cuerpo, ["rotating_light"] if prio == 5 else None, prio, f"{REPO}/data/diario/{fecha}/vivo.json"):
            break  # ntfy caído: se reintenta en la próxima pasada, pero el resto (estado, bitácora) sigue
        vivo["notificados"].append(clave); cambios = True
        guardar(ruta_vivo, vivo, True)  # guardado tras cada aviso: si algo falla después, no se repite
    if ev != vivo.get("eventos"):
        escribir(os.path.join(carpeta, "vivo_1m.csv"), v1)  # velas usadas en cada decisión, para verificar
        vivo["eventos"] = ev; cambios = True
    # bitácora con la sesión completa: cuando ya está publicada la vela de la hora de plano (o a las 16:00)
    fin_plano = dt.datetime.strptime(f"{fecha} {plano}", "%Y-%m-%d %H:%M") + dt.timedelta(minutes=1)
    if (ev and ev[-1]["tipo"] in FINALES and hm >= plano) or ahora_d >= fin_plano or hm >= "16:00":
        escribir(os.path.join(carpeta, "vivo_1m.csv"), v1)
        cambios |= cerrar_dia(fecha, vivo)
    vivo["fuente"] = "Yahoo Finance 1m (sesión regular), solo velas cerradas"
    print(hm, json.dumps(ev, ensure_ascii=False))
    return guardar(ruta_vivo, vivo, cambios)


def guardar(ruta, vivo, cambios):
    if cambios:
        json.dump(vivo, open(ruta, "w"), ensure_ascii=False, indent=1)
    return cambios


if __name__ == "__main__":
    main()
