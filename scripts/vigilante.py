"""Vigilante en vivo. Lo ejecuta GitHub Actions cada 5-10 min en horario de mercado (ver .github/workflows/vigilante.yml).

Cada ejecución:
  1. Mira si el blog publicó un Oráculo nuevo y lo notifica con su plan, tal cual lo escribió el autor.
  2. Lee la señal del día (data/diario/FECHA/senal.json, publicada por Claude a las 9:20 NY).
  3. Descarga de Yahoo las velas CERRADAS de NVDA y aplica el plan con scripts/motor.py (la misma regla que la bitácora).
  4. Notifica por ntfy cada evento nuevo (entrada, objetivo 1, stop, break-even, objetivo 2, plano, sin gatillo)
     y lo guarda en data/diario/FECHA/vivo.json junto con las velas usadas, para poder verificarlo después.
Nunca envía órdenes.
"""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(__file__))
from datos import escribir, agrupar
from motor import eventos
from ntfy import enviar, hora_usuario, REPO
import yahoo
import blog

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NY = ZoneInfo("America/New_York")

TEXTO = {"entrada": ("🔔 ENTRADA", 5), "objetivo1": ("🎯 OBJETIVO 1: cierra la mitad y stop a la entrada", 4),
         "objetivo2": ("🏁 OBJETIVO 2: cierra el resto", 4), "stop": ("🛑 STOP", 5), "breakeven": ("⚖️ STOP EN LA ENTRADA (break-even)", 4),
         "plano": ("⏰ PLANO: cierra lo que quede", 4), "sin_gatillo": ("⏸️ Sin gatillo hoy: no se opera", 2)}


def revisar_blog():
    """Notifica Oráculos nuevos del blog (solo la primera página del feed)."""
    ruta = os.path.join(RAIZ, "data/blog/oraculos.jsonl")
    vistos = {json.loads(l)["url"] for l in open(ruta)} if os.path.exists(ruta) else set()
    f = blog.pagina(1)
    nuevos = [blog.entrada(e) for e in f.get("entry", [])]
    nuevos = [p for p in nuevos if "Oráculo" in p["titulo"] and p["url"] not in vistos]
    for p in reversed(nuevos):
        plan = blog.plan_oraculo(p)
        with open(ruta, "a") as fh:
            fh.write(json.dumps({"titulo": p["titulo"], "url": p["url"], "publicado": p["publicado"]}, ensure_ascii=False) + "\n")
        msg = "\n".join(l[:180] for l in plan[:12]) or "(sin líneas de plan reconocibles)"
        enviar("📜 Oráculo del blog publicado", f"{p['titulo']}\n\n{msg}", ["scroll"], 3, p["url"])
    return bool(nuevos)


def main():
    ahora = dt.datetime.now(NY).replace(tzinfo=None, second=0, microsecond=0)
    if ahora.weekday() >= 5:
        print("Fin de semana"); return
    cambios = False
    try:
        cambios |= revisar_blog()
    except Exception as e:
        print("Blog no disponible:", e)
    fecha = ahora.date().isoformat()
    carpeta = os.path.join(RAIZ, "data/diario", fecha)
    ruta_vivo = os.path.join(carpeta, "vivo.json")
    vivo = json.load(open(ruta_vivo)) if os.path.exists(ruta_vivo) else {"notificados": []}
    ruta_senal = os.path.join(carpeta, "senal.json")
    if not os.path.exists(ruta_senal):
        if ahora.strftime("%H:%M") >= "09:40" and "falta_senal" not in vivo["notificados"]:
            enviar("⚠️ Sin señal publicada", f"No hay señal para {fecha}: el vigilante no opera hoy.", ["warning"], 3)
            vivo["notificados"].append("falta_senal"); cambios = True
        guardar(carpeta, ruta_vivo, vivo, cambios); return
    n = json.load(open(ruta_senal))["nvda"]
    p = n.get("plan1")
    if not p:
        print("Sidelines:", n["decision"]); guardar(carpeta, ruta_vivo, vivo, cambios); return
    if ahora.strftime("%H:%M") < "09:40":
        print("Aún no hay velas de 5 min cerradas tras las 9:35"); guardar(carpeta, ruta_vivo, vivo, cambios); return
    v1 = [x for x in yahoo.velas("NVDA", "1m", "1d", False, ahora) if x["datetime"][:10] == fecha and "09:30" <= x["datetime"][11:16] < "16:00"]
    if not v1:
        print("Yahoo sin velas de hoy"); guardar(carpeta, ruta_vivo, vivo, cambios); return
    v5 = [x for x in agrupar(v1, 5)
          if dt.datetime.strptime(x["datetime"], "%Y-%m-%d %H:%M:%S") + dt.timedelta(minutes=5) <= ahora]
    ev = eventos(p, v5, v1, ahora)
    nuevo = False
    for e in ev:
        clave = f"{e['tipo']}@{e['hora']}"
        if clave in vivo["notificados"]:
            continue
        titulo, prio = TEXTO[e["tipo"]]
        if e["tipo"] == "entrada":
            cuerpo = (f"NVDA {p['direccion'].upper()} a {e['precio']} (vela cerrada a las {hora_usuario(e['hora'])})\n"
                      f"Stop {p['stop']} · O1 {p['objetivo1']} · O2 {p['objetivo2']} · {p['acciones']} acciones")
        elif e["tipo"] == "sin_gatillo":
            cuerpo = f"Ninguna vela de 5 min cerró más allá de {p['puerta']} antes de las {hora_usuario('11:30')}."
        else:
            cuerpo = f"NVDA {e['precio']} a las {hora_usuario(e['hora'])}"
        enviar(titulo, cuerpo, ["rotating_light"] if prio == 5 else None, prio, f"{REPO}/data/diario/{fecha}/vivo.json")
        vivo["notificados"].append(clave); cambios = nuevo = True
    if ev != vivo.get("eventos") or ahora.strftime("%H:%M") >= "15:55":
        escribir(os.path.join(carpeta, "vivo_1m.csv"), v1)  # velas usadas, para verificar
    vivo["eventos"] = ev
    vivo["ultima_revision_ny"] = ahora.strftime("%H:%M")
    vivo["fuente"] = "Yahoo Finance 1m (sesión regular), solo velas cerradas"
    guardar(carpeta, ruta_vivo, vivo, cambios)
    print(json.dumps(ev, ensure_ascii=False))


def guardar(carpeta, ruta, vivo, cambios):
    if cambios:
        os.makedirs(carpeta, exist_ok=True)
        json.dump(vivo, open(ruta, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
