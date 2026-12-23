"""Bitcoin EN PRUEBA, solo en zonas exactas. Se simula al cumplirse las 24 h de cada señal y se anota, SIN avisos: en la prueba con
precios pasados perdió (ver PRUEBA_METODO.md). Dirección y tercio salen de la señal oficial del día."""
import csv, datetime as dt, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zonas
from datos import binance, ny_a_utc_ms
from indicadores import ema

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(RAIZ, "data/prueba/bitacora_btc.csv")
CAMPOS = ["fecha", "direccion", "disparo", "hora_utc", "entrada", "stop", "zona", "activa_trailing", "salida", "R"]
ms = lambda v: int(dt.datetime.strptime(v["datetime"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def velas(marco, minutos, ini, fin):
    out, t = [], ini
    while t < fin:
        k = [[ms(v), v["open"], v["high"], v["low"], v["close"]] for v in binance("BTCUSDT", marco, 1000, start_ms=t, end_ms=fin - 1)]
        if not k: break
        out += k; t = k[-1][0] + minutos * 60000
    return out


def niveles(t0, h1, ter):
    """h1: velas de 1 h cerradas antes de t0. 24 h, tercios, EMA 50/200 de 1 h, mes y sus tercios, y día anterior (UTC)."""
    u = h1[-24:]; hi, lo = max(x[2] for x in u), min(x[3] for x in u); C = [x[4] for x in h1]
    d = dt.datetime.fromtimestamp(t0 / 1000, dt.timezone.utc); dia = int(d.replace(hour=0, minute=0, second=0).timestamp() * 1000)
    mes = int(d.replace(day=1, hour=0, minute=0, second=0).timestamp() * 1000)
    w = [x for x in h1 if x[0] >= mes] or u; mh, ml = max(x[2] for x in w), min(x[3] for x in w); y = [x for x in h1 if dia - 86400000 <= x[0] < dia]
    return {"máximo 24 h": hi, "mínimo 24 h": lo, "tercio superior 24 h": hi - ter, "tercio inferior 24 h": lo + ter, "EMA 50 de 1 h": ema(C, 50)[-1],
            "EMA 200 de 1 h": ema(C, 200)[-1], "máximo del mes": mh, "mínimo del mes": ml, "tercio superior del mes": mh - (mh - ml) / 3,
            "tercio inferior del mes": ml + (mh - ml) / 3, "apertura del mes": w[0][1], "máximo de ayer": max(x[2] for x in y), "mínimo de ayer": min(x[3] for x in y)}


def simular(s, ter, N, Q, i0, mm, costo=0.0):
    """Q: velas de 15 min con historia (i0 = primera de la ventana); mm: velas de 5 min de las 24 h."""
    C = [q[4] for q in Q]; E = {n: ema(C, n) for n in (3, 9, 20, 50)}
    for k in range(i0, min(i0 + 95, len(Q) - 1)):
        q = Q[k]; c = q[4]; tol = zonas.TOL * c; rec = Q[k - 2:k + 1]; e3, e9, e20, e50 = (E[n][k] for n in (3, 9, 20, 50))
        z = [(abs(c - v), n) for n, v in N.items() if 0 < s * (c - v) <= zonas.CERCA * c and any(abs((w[3] if s > 0 else w[2]) - v) <= tol for w in rec)]
        if not z: continue
        if not ((s * (e3 - e9) > 0 and s * (c - e9) > 0 and any(s * (E[3][m] - E[9][m]) <= 0 for m in (k - 3, k - 2, k - 1))) or zonas.doji(*q[1:]) == s): continue
        lo, hi = zonas.banda(C, k)
        if min(e20, e50) < c < max(e20, e50) or abs(c - e20) <= tol or (c >= hi if s > 0 else c <= lo): continue
        st = (min(w[3] for w in rec) if s > 0 else max(w[2] for w in rec)) - s * .0005 * c   # detrás de la zona
        if abs(c - st) < .004 * c: st = c - s * .004 * c                                      # [fijado] mínimo 0,4 % por comisiones
        t = q[0] + 900000; pe, st0, r = c, st, abs(c - st)
        act = next((v for v in sorted(N.values(), key=lambda v: s * v) if s * (v - pe) >= ter), pe + s * ter)   # solo tras la siguiente zona
        on, mx, sal = False, pe, None
        for x in mm:
            if x[0] < t: continue
            pi, pf = (x[3], x[2]) if s > 0 else (x[2], x[3])
            if s * (pi - st) <= 0: sal = ("trailing" if on else "stop", st); break
            on |= s * (pf - act) >= 0
            if on: mx = max(mx, pf, key=lambda v: s * v); st = max(st, mx - s * ter, key=lambda v: s * v)
        sal = sal or ("24 h cumplidas", mm[-1][4])
        return {"t": t, "entrada": pe, "stop": st0, "zona": min(z)[1], "activa": act, "salida": sal, "R": (s * (sal[1] - pe) - costo * pe) / r}
    return None


def anotar():
    """Evalúa las señales con las 24 h cumplidas que falten. Devuelve True si anotó algo."""
    F = list(csv.DictReader(open(CSV))) if os.path.exists(CSV) else []; ya = {f["fecha"] for f in F}; n = 0
    ahora = int(dt.datetime.now(dt.timezone.utc).timestamp() * 1000)
    for ruta in sorted(glob.glob(os.path.join(RAIZ, "data/diario/*/senal.json")))[-4:]:
        fecha = ruta.split("/")[-2]; b = json.load(open(ruta)).get("btc", {}); p = b.get("plan1"); t0 = ny_a_utc_ms(fecha, "09:20")
        if fecha in ya or fecha < "2026-12-24" or ahora < t0 + 86400000 + 300000: continue
        f = dict.fromkeys(CAMPOS, ""); f.update(fecha=fecha, direccion=p["direccion"] if p else "no operar", disparo="no", R=0)
        if p:
            s = 1 if p["direccion"] == "largo" else -1; ter = b["rango_24h"]["tercio"]; fin = t0 + 86400000
            h1 = [x for x in velas("1h", 60, t0 - 1000 * 3600000, t0) if x[0] + 3600000 <= t0]
            Q = velas("15m", 15, t0 - 400 * 900000, fin); i0 = next(i for i, q in enumerate(Q) if q[0] >= t0)
            r = simular(s, ter, niveles(t0, h1, ter), Q, i0, velas("5m", 5, t0, fin))
            if r:
                f.update(disparo="si", hora_utc=dt.datetime.fromtimestamp(r["t"] / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M"), entrada=round(r["entrada"], 2),
                         stop=round(r["stop"], 2), zona=r["zona"], activa_trailing=round(r["activa"], 2), salida=f"{r['salida'][0]} a {r['salida'][1]:.2f}", R=round(r["R"], 2))
        F.append(f); n += 1
    if n:
        os.makedirs(os.path.dirname(CSV), exist_ok=True)
        with open(CSV, "w", newline="") as fh:
            w = csv.DictWriter(fh, CAMPOS); w.writeheader(); w.writerows(sorted(F, key=lambda x: x["fecha"]))
    return bool(n)
