"""Evalúa la señal de un día contra lo que hizo el mercado y lo anota en la bitácora.

    python scripts/evaluar.py AAAA-MM-DD

NVDA: necesita data/diario/FECHA/nvda_1min.csv (sesión regular 9:30-16:00, guardado con datos.py).
BTC: descarga de Binance las velas de 5 min de las 24 h siguientes a la señal (solo si ya pasaron).
Escribe data/bitacora.csv y BITACORA.md (estadística acumulada).
"""
import csv, json, os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
from datos import leer, agrupar, binance, ny_a_utc_ms
from motor import eventos, resultado
import mercado

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CFG = json.load(open(os.path.join(RAIZ, "config.json")))
CAP = {"NVDA": _CFG["capital_usd"], "BTC": _CFG["btc"]["capital_usd"]}
BIT = os.path.join(RAIZ, "data/bitacora.csv")
CAMPOS = ["fecha", "activo", "plan", "decision", "direccion", "puerta", "stop", "objetivo1", "objetivo2", "cantidad",
          "disparo", "hora_entrada", "precio_entrada", "acciones_reales", "salida", "resultado_R", "resultado_usd", "nota"]


def simular(p, velas5, velas1, plano="15:55", limite_entrada="11:30", inicio="09:35", **kw):
    """Misma regla que el vigilante en vivo (scripts/motor.py)."""
    return resultado(p, eventos(p, velas5, velas1, None, plano, limite_entrada, inicio, **kw),
                     velas1[-1]["close"] if velas1 else None)


def ema_previas(carpeta):
    """Cierres de 5 min del pre-mercado del día (siembran la EMA del trailing, igual que en vivo)."""
    f = os.path.join(carpeta, "premercado_5m.csv")
    return [v["close"] for v in leer(f) if v["datetime"][11:16] < "09:30"] if os.path.exists(f) else []


def anotar(filas):
    prev = list(csv.DictReader(open(BIT))) if os.path.exists(BIT) else []
    claves = {(f["fecha"], f["activo"], f["plan"]) for f in filas}
    prev = [f for f in prev if (f["fecha"], f["activo"], f["plan"]) not in claves]
    todo = sorted(prev + [{k: f.get(k, "") for k in CAMPOS} for f in filas], key=lambda f: (f["fecha"], f["activo"], f["plan"]))
    os.makedirs(os.path.dirname(BIT), exist_ok=True)
    with open(BIT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS); w.writeheader(); w.writerows(todo)
    return todo


def resumen(todo):
    L = ["# Bitácora de señales", "", "Solo cuenta el **Plan #1** (el que se opera). Una muestra de menos de 30 operaciones no demuestra nada.", ""]
    for activo in sorted({f["activo"] for f in todo}):
        ops = [f for f in todo if f["activo"] == activo and f["plan"] == "1" and f["disparo"] == "si"]
        dias = [f for f in todo if f["activo"] == activo and f["plan"] == "1"]
        R = [float(f["resultado_R"]) for f in ops]
        gan = [r for r in R if r > 0]
        eq, pico, dd = 0, 0, 0
        for r in R:
            eq += r; pico = max(pico, eq); dd = min(dd, eq - pico)
        L += [f"## {activo}", "", f"- Días con señal evaluada: {len(dias)} · operaciones disparadas: {len(ops)}",
              f"- Acierto: {len(gan)}/{len(ops)} ({(len(gan)/len(ops)*100 if ops else 0):.1f}%) — el reglamento exige ≥ 65%",
              f"- Resultado total: {sum(R):.2f} R · media por operación: {(sum(R)/len(R) if R else 0):.2f} R · peor racha acumulada: {dd:.2f} R",
              f"- Resultado en USD (tamaño real): {sum(float(f['resultado_usd'] or 0) for f in ops):.2f} · cortafuegos: −{CAP[activo] * _CFG.get('cortafuegos_pct', 33) / 100:.0f} USD", ""]
        meses = {}
        for f in ops:
            meses[f["fecha"][:7]] = meses.get(f["fecha"][:7], 0) + float(f["resultado_usd"] or 0)
        if meses:
            L += ["| Mes | USD | % del capital | Eficiencia mínima +1 % |", "|---|---|---|---|"]
            L += [f"| {m} | {u:.2f} | {u / CAP[activo] * 100:.2f}% | {'✅' if u / CAP[activo] >= 0.01 else '❌'} |" for m, u in sorted(meses.items())]
            L.append("")
    L += ["## Últimas 20 filas", "", "| Fecha | Activo | Plan | Decisión | Disparo | Entrada | Salida | R |", "|---|---|---|---|---|---|---|---|"]
    for f in todo[-20:]:
        L.append(f"| {f['fecha']} | {f['activo']} | {f['plan']} | {f['decision']} | {f['disparo']} | {f['precio_entrada']} | {f['salida']} | {f['resultado_R']} |")
    open(os.path.join(RAIZ, "BITACORA.md"), "w").write("\n".join(L) + "\n")


def main(fecha):
    carpeta = os.path.join(RAIZ, "data/diario", fecha)
    s = json.load(open(os.path.join(carpeta, "senal.json")))
    filas = []
    n = s["nvda"]
    limite, plano = mercado.horas(fecha)  # cierre anticipado: plano a las 12:45
    f1 = os.path.join(carpeta, "nvda_1min.csv")
    if not os.path.exists(f1):
        f1 = os.path.join(carpeta, "vivo_1m.csv")  # velas de Yahoo guardadas por el vigilante
    m1 = [v for v in leer(f1) if v["datetime"][:10] == fecha and "09:30" <= v["datetime"][11:16] < "16:00"]
    m5 = [v for v in leer(os.path.join(carpeta, "nvda_5min.csv")) if v["datetime"][:10] == fecha and "09:30" <= v["datetime"][11:16] < "16:00"]
    min1 = 1
    if m1:
        m5 = agrupar(m1, 5)
    elif m5:
        m1, min1 = m5, 5  # sin velas de 1 min: se recorre en velas de 5 min (supuesto conservador: stop primero)
    if not n.get("plan1") and not n.get("plan2_contingencia"):  # Sidelines / cortafuegos: se anota aunque no haya velas
        for num in ("1", "2"):
            filas.append({"fecha": fecha, "activo": "NVDA", "plan": num, "decision": n["decision"], "disparo": "sidelines",
                          "resultado_R": 0, "nota": "; ".join(n.get("motivos", []))})
    elif not m1:
        print("Falta data/diario/FECHA/nvda_5min.csv (o nvda_1min.csv): NVDA no se evalúa")
    else:
        for num, clave in (("1", "plan1"), ("2", "plan2_contingencia")):
            p = n.get(clave)
            base = {"fecha": fecha, "activo": "NVDA", "plan": num, "decision": n["decision"]}
            if not p:
                filas.append({**base, "disparo": "sidelines", "resultado_R": 0, "nota": "; ".join(n["motivos"])}); continue
            filas.append({**base, "direccion": p["direccion"], "puerta": p["puerta"], "stop": p["stop"], "objetivo1": p["objetivo1"],
                          "objetivo2": p["objetivo2"], "cantidad": p["acciones"], **simular(p, m5, m1, plano, limite, min1=min1, ema_previas=ema_previas(carpeta))})
    b = s.get("btc", {})
    p = b.get("plan1")
    base = {"fecha": fecha, "activo": "BTC", "plan": "1", "decision": b.get("decision", "")}
    ms = ny_a_utc_ms(fecha, "09:20")
    ahora = int(dt.datetime.now(dt.timezone.utc).timestamp() * 1000)
    if ahora < ms + 24 * 3600_000:
        print("BTC: aún no han pasado 24 h desde la señal; se evaluará mañana")
    elif not p:
        filas.append({**base, "disparo": "sidelines", "resultado_R": 0})
    else:
        # misma regla que btc_vigilante: gatillo en velas de 1 h, gestión en 1 min, validez 24 h
        ini = dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).replace(tzinfo=None)
        k1 = binance("BTCUSDT", "1m", 1000, ms) + binance("BTCUSDT", "1m", 441, ms + 1000 * 60000)
        h1 = [x for x in binance("BTCUSDT", "1h", 30, start_ms=ms) if x["datetime"] >= ini.strftime("%Y-%m-%d %H:%M:%S")]
        r = simular({**p, "acciones": p["cantidad_btc"]}, h1, k1, plano="99:99", limite_entrada="99:99", inicio="00:00",
                    min_gatillo=60, fin_validez=ini + dt.timedelta(hours=24), pausa=mercado.pausa_btc)
        filas.append({**base, "direccion": p["direccion"], "puerta": p["puerta"], "stop": p["stop"], "objetivo1": p["objetivo1"],
                      "objetivo2": p["objetivo2"], "cantidad": p["cantidad_btc"], **r})
    todo = anotar(filas)
    resumen(todo)
    for f in filas:
        print(f)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else dt.date.today().isoformat())
