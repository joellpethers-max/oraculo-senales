"""Guardia 24/7. GitHub se salta la mayoría de los horarios programados (el 23 y 24-dic-2026: 5 a 9 h entre revisiones),
así que un solo trabajo queda en marcha y se releva a sí mismo (btc.yml). Hace cuatro cosas:
 1. Bitcoin cada minuto, si no lo está mirando ya el vigilante continuo.
 2. Blog cada 10 minutos, si no lo está mirando ya la versión en prueba.
 3. De lunes a viernes con bolsa abierta, de 8:45 a 15:50 NY: si falta uno de los dos vigilantes, lo lanza.
 4. Avisa si a las 9:50 no hay plan de NVDA.
Solo señal: nunca envía órdenes."""
import datetime as dt, json, os, subprocess, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import btc_vigilante, bucle, mercado, oraculo_vivo, prueba
from yahoo import NY, RAIZ

REPO = os.environ.get("GITHUB_REPOSITORY", "")


def vivos(w):
    """Cuántas ejecuciones de un vigilante hay en marcha o en cola. None: no se pudo saber."""
    try:
        r = subprocess.run(["gh", "run", "list", "-R", REPO, "--workflow", w, "-L", "10", "--json", "status"], capture_output=True, text=True, timeout=40)
        return sum(x["status"] != "completed" for x in json.loads(r.stdout)) if r.returncode == 0 else None
    except Exception:
        return None


def lanzar(w):
    r = subprocess.run(["gh", "workflow", "run", w, "-R", REPO, "--ref", "main"], capture_output=True, text=True, timeout=40)
    print(dt.datetime.now(NY).strftime("%H:%M"), "NY · lanzado" if r.returncode == 0 else "NY · NO se pudo lanzar", w, r.stderr[:150], flush=True)


def parado(fecha):
    """Minutos sin noticias del oro con el oro en vigilancia (se guarda cada minuto). None: no hay nada que vigilar."""
    r = os.path.join("data/prueba", fecha + "_multi.json"); x = oraculo_vivo.cargar(os.path.join(RAIZ, r), {}).get("m", {}).get("XAUUSD", {})
    if x.get("cerrado") or x.get("decision") not in ("LARGO", "CORTO"): return None
    t = subprocess.run(["git", "log", "-1", "--format=%ct", "--", r], cwd=RAIZ, capture_output=True, text=True, timeout=30).stdout.strip()
    return (time.time() - int(t)) / 60 if t else None


def ronda(ahora, S, n=vivos, lanza=lanzar, avisa=oraculo_vivo.avisar, btc=btc_vigilante.main, blog=None, quieto=parado):
    """Una vuelta. S: memoria entre vueltas. Devuelve si hay algo que guardar."""
    fecha, hm, t, cambio = ahora.date().isoformat(), ahora.strftime("%H:%M"), ahora.timestamp(), False
    if t - S.get("estado", 0) >= (120 if "09:25" <= hm < "11:45" else 300):
        S["estado"] = t; abierto = mercado.abierto(fecha) and "08:45" <= hm < "15:50"
        for w in ("vivo.yml", "prueba.yml"):
            S[w] = n(w)
            if abierto and S[w] == 0:
                lanza(w); S[w] = 1
    if not S.get("vivo.yml"):  # 0 o desconocido
        try: cambio |= bool(btc())
        except (Exception, SystemExit): traceback.print_exc()
    if not S.get("prueba.yml") and t - S.get("blog", 0) >= 600:
        S["blog"] = t
        try: cambio |= bool((blog or prueba.mirar_blog)())
        except (Exception, SystemExit) as e: print("Blog no disponible:", str(e)[:120])
    if mercado.abierto(fecha) and oraculo_vivo.activo(fecha) and "09:50" <= hm < "11:30" and S.get("sin_plan") != fecha:
        d = oraculo_vivo.cargar(os.path.join(oraculo_vivo.BASE, fecha + ".json"), {})
        if "decision" not in d and "sin_datos" not in d.get("avisos", []) and avisa("NVDA: el plan de hoy no ha salido", "La guardia sigue intentando arrancar el vigilante. Sin plan, no operar.", 4):
            S["sin_plan"] = fecha
    if mercado.abierto(fecha) and "09:50" <= hm < "12:30" and S.get("parado") != fecha:  # 30-dic-2026: el oro se quedó sin precio a las 11:19 y nadie avisó
        q = quieto(fecha)
        if q and q > 8 and avisa("Vigilante sin datos", f"El oro lleva {q:.0f} min sin actualizarse. No abras nada nuevo; si tienes una operación simulada abierta, ciérrala a su hora.", 5): S["parado"] = fecha
    return cambio


def main(horas=5.3):
    t0, S = time.time(), {}
    while time.time() - t0 < horas * 3600:
        t = time.time()
        try:
            if bucle.run("status", "--porcelain").stdout.strip(): bucle.git_guardar("Guardia (pendiente)")
            bucle.traer(); a = dt.datetime.now(NY)
            if ronda(a, S): bucle.git_guardar(f"Guardia {a:%Y-%m-%d %H:%M} NY")
        except (Exception, SystemExit):
            traceback.print_exc()
        time.sleep(max(5, 60 - (time.time() - t)))


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 5.3)
