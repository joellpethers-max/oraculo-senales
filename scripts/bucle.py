"""Bucle continuo para GitHub Actions: revisa NVDA y BTC cada 20 s y guarda en git solo cuando algo cambia.
Uso: python3 scripts/bucle.py HH:MM   (hora NY de fin, por defecto 16:05)"""
import datetime as dt, subprocess, sys, time, os, traceback
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(__file__))
import vigilante, btc_vigilante

NY = ZoneInfo("America/New_York")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*a):
    """git con tiempo límite: un git colgado no debe dejar el trabajo "en curso" sin vigilar."""
    try:
        return subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        print("git", a[0], "tardó demasiado")
        return subprocess.CompletedProcess(a, 1, "", "timeout")


def traer():
    """pull sin autostash: en conflicto gana lo que ya está en GitHub y nunca queda un rebase a medias."""
    if run("pull", "-q", "--rebase", "-X", "ours").returncode == 0:
        return True
    run("rebase", "--abort")
    return False


def git_guardar(msg):
    rutas = [p for p in ("data", "senales", "BITACORA.md") if os.path.exists(os.path.join(RAIZ, p))]
    if run("add", "-A", "--", *rutas).returncode:
        print("git add falló"); return
    if run("diff", "--cached", "--quiet").returncode == 0:
        return
    run("commit", "-q", "-m", msg)
    for _ in range(4):
        # en conflicto gana lo que ya está en GitHub (p. ej. la señal de Claude)
        if traer() and run("push", "-q").returncode == 0:
            return
        time.sleep(5)
    print("No se pudo subir a git:", msg)


def main(fin="16:05"):
    ultimo_btc = 0
    while dt.datetime.now(NY).strftime("%H:%M") < fin:
        t = time.time()
        hora = dt.datetime.now(NY).strftime("%Y-%m-%d %H:%M")
        try:
            if run("status", "--porcelain").stdout.strip():  # cambios sin subir de una pasada anterior: se guardan primero
                git_guardar(f"Vigilante {hora} NY (pendiente)")
            traer()
            c = vigilante.main()
            if time.time() - ultimo_btc >= 60:
                c = btc_vigilante.main() or c
                ultimo_btc = time.time()
            if c:
                git_guardar(f"Vigilante {hora} NY")
        except (Exception, SystemExit):
            traceback.print_exc()
        time.sleep(max(5, 20 - (time.time() - t)))


def turno():
    """Dos turnos (un trabajo de GitHub dura como máximo 6 h): 8:40-12:35 y 12:30-16:05 NY."""
    h = dt.datetime.now(NY).strftime("%H:%M")
    if h < "08:40" or h >= "16:00":
        return None
    return "12:35" if h < "12:30" else "16:05"


if __name__ == "__main__":
    fin = sys.argv[1] if len(sys.argv) > 1 else turno()
    if fin:
        print("Turno hasta", fin, "NY"); main(fin)
    else:
        print("Fuera de horario: nada que hacer")
