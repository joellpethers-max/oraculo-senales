"""Vigilante de Bitcoin (24/7). Aplica el plan de la última señal (válido 24 h desde las 9:20 NY)
con velas de Binance: gatillo = cierre de vela de 1 hora; gestión con velas de 1 minuto. Notifica por ntfy."""
import datetime as dt, json, os, sys, glob
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(__file__))
from datos import binance, ny_a_utc_ms
from motor import eventos
import mercado
from ntfy import enviar, CFG, REPO

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UTC = dt.timezone.utc
TEXTO = {"entrada": "🔔 BTC ENTRADA", "objetivo1": "🎯 BTC OBJETIVO 1: cierra la mitad y stop a la entrada", "objetivo2": "🏁 BTC OBJETIVO 2",
         "stop": "🛑 BTC STOP", "breakeven": "⚖️ BTC STOP EN LA ENTRADA", "plano": "⏰ BTC plan caducado (24 h): cierra lo que quede",
         "sin_gatillo": "⏸️ BTC sin gatillo en 24 h"}


def hora_local(utc_str):
    t = dt.datetime.strptime(utc_str, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
    return t.astimezone(ZoneInfo(CFG.get("zona_usuario", "Etc/GMT+3"))).strftime("%d/%m %H:%M")


def main(ahora=None):
    ahora = ahora or dt.datetime.now(UTC).replace(tzinfo=None, second=0, microsecond=0)
    cambios = False
    for ruta in sorted(glob.glob(os.path.join(RAIZ, "data/diario/*/senal.json")))[-2:]:
        fecha = ruta.split("/")[-2]
        b = json.load(open(ruta)).get("btc", {})
        p = b.get("plan1")
        if not p:
            continue
        ini_ms = ny_a_utc_ms(fecha, "09:20")
        ini = dt.datetime.fromtimestamp(ini_ms / 1000, UTC).replace(tzinfo=None)
        fin = ini + dt.timedelta(hours=24)
        if ahora < ini:
            continue
        ruta_v = os.path.join(os.path.dirname(ruta), "vivo_btc.json")
        vivo = json.load(open(ruta_v)) if os.path.exists(ruta_v) else {"notificados": []}
        if "cerrado" in vivo["notificados"]:
            continue
        h1 = [x for x in binance("BTCUSDT", "1h", 30, start_ms=ini_ms) if x["datetime"] >= ini.strftime("%Y-%m-%d %H:%M:%S")]
        m1 = binance("BTCUSDT", "1m", 1000, start_ms=ini_ms)
        while m1 and len(m1) % 1000 == 0 and dt.datetime.strptime(m1[-1]["datetime"], "%Y-%m-%d %H:%M:%S") < min(ahora, fin):
            m1 += binance("BTCUSDT", "1m", 1000, start_ms=int(dt.datetime.strptime(m1[-1]["datetime"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC).timestamp() * 1000) + 60000)
        ev = eventos(p, h1, m1, ahora, plano="99:99", limite_entrada="99:99", inicio="00:00", min_gatillo=60, fin_validez=fin, pausa=mercado.pausa_btc)
        for e in ev:
            ts = e.get("ts")  # fecha y hora UTC completas (las 24 h cruzan medianoche)
            clave = f"{e['tipo']}@{ts or e['hora']}"
            cuando = hora_local(ts) if ts else e["hora"]
            if clave in vivo["notificados"] or f"{e['tipo']}@{e['hora']}" in vivo["notificados"]:  # clave antigua HH:MM
                continue
            if e["tipo"] == "entrada":
                cuerpo = (f"{p['direccion'].upper()} a {e['precio']:,.0f} (vela 1H cerrada {cuando})\n"
                          f"Stop {p['stop']:,.0f} · O1 {p['objetivo1']:,.0f} · O2 {p['objetivo2']:,.0f} · {p['cantidad_btc']} BTC")
            elif e["tipo"] == "sin_gatillo":
                cuerpo = f"Ninguna vela de 1H cerró más allá de {p['puerta']:,.0f} en horario válido. En fin de semana no se entra."
            else:
                cuerpo = f"BTC {e.get('precio', 0):,.0f} ({cuando})"
            tarde = int((ahora - dt.datetime.strptime(ts, "%Y-%m-%d %H:%M")).total_seconds() // 60) if ts and e["tipo"] != "sin_gatillo" else 0
            if tarde > 10 and e["tipo"] == "entrada": cuerpo += "\nEl precio ya se ha movido: no perseguir la entrada."
            enviar((f"TARDE ({tarde} min) · " if tarde > 10 else "") + TEXTO[e["tipo"]], cuerpo, ["rotating_light"] if e["tipo"] in ("entrada", "stop") else None,
                   5 if e["tipo"] in ("entrada", "stop") else 4, f"{REPO}/senales/{fecha}.md")
            vivo["notificados"].append(clave); cambios = True
            json.dump(vivo, open(ruta_v, "w"), ensure_ascii=False, indent=1)  # guardado tras cada aviso
        if ev and ev[-1]["tipo"] in {"objetivo2", "stop", "breakeven", "plano", "sin_gatillo"}:
            vivo["notificados"].append("cerrado"); cambios = True
        if ev != vivo.get("eventos"):
            vivo["eventos"] = ev; cambios = True
        if cambios:
            json.dump(vivo, open(ruta_v, "w"), ensure_ascii=False, indent=1)
    return cambios


if __name__ == "__main__":
    main()
