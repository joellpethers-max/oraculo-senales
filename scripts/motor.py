"""Motor único de ejecución del plan: lo usan el vigilante en vivo y la evaluación.
Así lo que se notifica en vivo y lo que se anota en la bitácora salen exactamente de la misma regla."""
import datetime as dt


def _fin(v, minutos):
    return dt.datetime.strptime(v["datetime"], "%Y-%m-%d %H:%M:%S") + dt.timedelta(minutes=minutos)


def eventos(p, velas5, velas1, ahora=None, plano="15:55", limite_entrada="11:30", inicio="09:35", min1=1, min_gatillo=5, fin_validez=None):
    """Recorre velas CERRADAS y devuelve la lista de eventos del plan.
    p: plan con direccion, puerta, stop, objetivo1, objetivo2.
    velas5: velas del gatillo (min_gatillo minutos: 5 en NVDA, 60 en BTC). fin_validez: datetime tras el cual el plan caduca (BTC: 24 h). velas1: velas finas (gestión; min1 = su duración en minutos).
    ahora: datetime (hora NY, sin tz); velas que no hayan cerrado aún se ignoran. None = todas.
    Regla de gestión (Unidad 4.4): mitad en O1 y stop a break-even; resto en O2, stop o plano.
    Supuesto conservador: si en una misma vela se tocan stop y objetivo, cuenta primero el stop."""
    s = 1 if p["direccion"] == "largo" else -1
    ev = []
    entrada = None
    for v in velas5:
        t_fin = _fin(v, min_gatillo)
        if ahora and t_fin > ahora:
            break
        if fin_validez and t_fin > fin_validez:
            break
        if t_fin.strftime("%H:%M") < inicio or v["datetime"][11:16] >= limite_entrada:
            continue
        if s * (v["close"] - p["puerta"]) > 0:
            entrada = (t_fin, v["close"])
            ev.append({"tipo": "entrada", "hora": t_fin.strftime("%H:%M"), "ts": t_fin.strftime("%Y-%m-%d %H:%M"), "precio": round(v["close"], 2)})
            break
    if not entrada:
        caducado = fin_validez and ahora and ahora >= fin_validez
        if caducado or (not fin_validez and ((ahora and ahora.strftime("%H:%M") >= limite_entrada) or (not ahora and velas5))) \
                or (fin_validez and not ahora and velas5 and _fin(velas5[-1], min_gatillo) >= fin_validez):
            ev.append({"tipo": "sin_gatillo", "hora": limite_entrada})
        return ev
    t0, pe = entrada
    stop, mitad = p["stop"], False
    for v in velas1:
        t_ini = dt.datetime.strptime(v["datetime"], "%Y-%m-%d %H:%M:%S")
        if t_ini < t0:
            continue
        if ahora and _fin(v, min1) > ahora:
            break
        hora = v["datetime"][11:16]
        if (fin_validez and t_ini >= fin_validez) or (not fin_validez and hora >= plano):
            ev.append({"tipo": "plano", "hora": hora, "ts": v["datetime"][:16], "precio": round(v["open"], 2)}); return ev
        if s * (v["low" if s > 0 else "high"] - stop) <= 0:
            ev.append({"tipo": "breakeven" if mitad else "stop", "hora": hora, "ts": v["datetime"][:16], "precio": round(stop, 2)}); return ev
        if not mitad and s * (v["high" if s > 0 else "low"] - p["objetivo1"]) >= 0:
            mitad, stop = True, pe
            ev.append({"tipo": "objetivo1", "hora": hora, "ts": v["datetime"][:16], "precio": round(p["objetivo1"], 2)})
        if mitad and s * (v["high" if s > 0 else "low"] - p["objetivo2"]) >= 0:
            ev.append({"tipo": "objetivo2", "hora": hora, "ts": v["datetime"][:16], "precio": round(p["objetivo2"], 2)}); return ev
    return ev


def resultado(p, ev):
    """Convierte los eventos en resultado (R y USD) para la bitácora."""
    s = 1 if p["direccion"] == "largo" else -1
    if not ev or ev[0]["tipo"] != "entrada":
        return {"disparo": "no", "resultado_R": 0.0, "resultado_usd": 0.0, "salida": "sin gatillo",
                "nota": "El precio no cerró una vela de 5 min más allá de la puerta"}
    pe = ev[0]["precio"]
    riesgo = abs(pe - p["stop"])
    res, frac, salida = 0.0, 1.0, "abierta (fin de datos)"
    for e in ev[1:]:
        if e["tipo"] == "objetivo1":
            res += 0.5 * s * (e["precio"] - pe); frac = 0.5
        else:
            res += frac * s * (e["precio"] - pe); frac = 0
            salida = f"{e['tipo']} {e['hora']} a {e['precio']:.2f}"
    return {"disparo": "si", "hora_entrada": ev[0]["hora"], "precio_entrada": pe, "salida": salida,
            "resultado_R": round(res / riesgo, 2) if riesgo else 0.0,
            "resultado_usd": round(res * p.get("acciones", 0), 2),
            "nota": "Tocó O1: mitad cobrada" if any(e["tipo"] == "objetivo1" for e in ev) else ""}
