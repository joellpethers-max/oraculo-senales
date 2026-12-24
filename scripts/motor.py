"""Motor único de ejecución del plan: lo usan el vigilante en vivo y la evaluación.
Así lo que se notifica en vivo y lo que se anota en la bitácora salen exactamente de la misma regla."""
import datetime as dt


def _fin(v, minutos):
    return dt.datetime.strptime(v["datetime"], "%Y-%m-%d %H:%M:%S") + dt.timedelta(minutes=minutos)


def _ema_por_cierre(velas, n, minutos, semilla=None):
    """EMA n de los cierres, indexada por la hora de cierre de cada vela.
    semilla: cierres previos de 5 min (pre-mercado o sesión anterior) para que la EMA no arranque en frío."""
    out, e, k = {}, None, 2 / (n + 1)
    for c in semilla or []:
        e = c if e is None else c * k + e * (1 - k)
    for v in velas:
        e = v["close"] if e is None else v["close"] * k + e * (1 - k)
        out[_fin(v, minutos)] = e
    return out


def tamano_real(x, pe, stop):
    """Acciones con el riesgo REAL (entrada - stop): pérdida al stop estrictamente por debajo del 1 % y
    sin superar el techo por disparo (fraccionar: no agotar el capital en un solo disparo)."""
    r = abs(pe - stop)
    if not r:
        return 0
    n = int(x["riesgo_max_usd"] // r)
    if n * r >= x["riesgo_max_usd"]:
        n -= 1
    return max(0, min(n, int(x["techo_disparo_usd"] // pe)))


def eventos(p, velas5, velas1, ahora=None, plano="15:55", limite_entrada="11:30", inicio="09:35", min1=1, min_gatillo=5, fin_validez=None, ema_previas=None, pausa=None):
    """Recorre velas CERRADAS y devuelve la lista de eventos del plan.
    p: plan con direccion, puerta, stop, objetivo1, objetivo2 y, opcional, "ejecucion" (reglas aprobadas el 14-dic-2026):
       no_perseguir_R: no entrar si la vela del gatillo cierra más allá del O1 o a más de N R de la puerta (se espera retroceso);
       stop_por_cierre_min: el stop salta por CIERRE de vela de N min (como el blog), no por toque;
       trailing_ema: tras O1, el resto sale si una vela de 5 min cierra al otro lado de esa EMA (U4.4);
       riesgo_max_usd / techo_disparo_usd: tamaño con el riesgo real de la entrada.
       Sin "ejecucion" se aplica la regla anterior (toque del stop, break-even y O2).
    velas5: velas del gatillo (min_gatillo minutos: 5 en NVDA, 60 en BTC). fin_validez: datetime tras el cual el plan caduca (BTC: 24 h). velas1: velas finas (gestión; min1 = su duración en minutos).
    pausa: función(cierre de la vela) -> True si no se puede entrar (BTC: fin de semana).
    ahora: datetime (hora NY, sin tz); velas que no hayan cerrado aún se ignoran. None = todas.
    Regla de gestión (Unidad 4.4): mitad en O1 y stop a break-even; resto en O2, trailing, stop o plano.
    Supuesto conservador: si en una misma vela se tocan stop y objetivo, cuenta primero el stop."""
    s = 1 if p["direccion"] == "largo" else -1
    x = p.get("ejecucion") or {}
    ev = []
    entrada = None
    d = abs(p["puerta"] - p["stop"])
    for v in velas5:
        t_fin = _fin(v, min_gatillo)
        if ahora and t_fin > ahora:
            break
        if fin_validez and t_fin > fin_validez:
            break
        if t_fin.strftime("%H:%M") < inicio or v["datetime"][11:16] >= limite_entrada:
            continue
        if pausa and pausa(t_fin):
            continue
        if s * (v["close"] - p["puerta"]) > 0:
            c = v["close"]
            lim = x.get("no_perseguir_R")
            if lim is not None and (s * (c - p["objetivo1"]) >= 0 or abs(c - p["puerta"]) > lim * d):
                if not any(e["tipo"] == "no_persigue" for e in ev):
                    ev.append({"tipo": "no_persigue", "hora": t_fin.strftime("%H:%M"), "ts": t_fin.strftime("%Y-%m-%d %H:%M"), "precio": round(c, 2)})
                continue
            entrada = (t_fin, c)
            e = {"tipo": "entrada", "hora": t_fin.strftime("%H:%M"), "ts": t_fin.strftime("%Y-%m-%d %H:%M"), "precio": round(c, 2)}
            if "riesgo_max_usd" in x:
                n = tamano_real(x, c, p["stop"])
                e.update(acciones=n, riesgo_usd=round(n * abs(c - p["stop"]), 2))
            ev.append(e)
            break
    if not entrada:
        caducado = fin_validez and ahora and ahora >= fin_validez
        if caducado or (not fin_validez and ((ahora and ahora.strftime("%H:%M") >= limite_entrada) or (not ahora and velas5))) \
                or (fin_validez and not ahora and velas5 and _fin(velas5[-1], min_gatillo) >= fin_validez):
            ev.append({"tipo": "sin_gatillo", "hora": limite_entrada})
        return ev
    t0, pe = entrada
    stop, mitad = p["stop"], False
    cierre = x.get("stop_por_cierre_min")
    tr = x.get("trailing_ema")
    ema_tr = _ema_por_cierre(velas5, tr, min_gatillo, ema_previas) if tr else {}
    for k, v in enumerate(velas1):
        t_ini = dt.datetime.strptime(v["datetime"], "%Y-%m-%d %H:%M:%S")
        if t_ini < t0:
            continue
        t_f = _fin(v, min1)
        if ahora and t_f > ahora:
            break
        hora = v["datetime"][11:16]
        ts = v["datetime"][:16]
        if (fin_validez and t_ini >= fin_validez) or (not fin_validez and hora >= plano):
            ev.append({"tipo": "plano", "hora": hora, "ts": ts, "precio": round(v["open"], 2)}); return ev
        fin_bloque, fin_b = False, None
        if cierre:  # ¿esta vela cierra un bloque de N min? (también si a Yahoo le falta el último minuto del bloque)
            fin_b = t_ini.replace(minute=t_ini.minute // cierre * cierre) + dt.timedelta(minutes=cierre)
            sig = dt.datetime.strptime(velas1[k + 1]["datetime"], "%Y-%m-%d %H:%M:%S") if k + 1 < len(velas1) else None
            fin_bloque = t_f >= fin_b or (sig is not None and sig >= fin_b)
            if fin_bloque and s * (v["close"] - stop) <= 0:  # la vela de N min cerró al otro lado del stop
                ev.append({"tipo": "breakeven" if mitad else "stop", "hora": fin_b.strftime("%H:%M"), "ts": fin_b.strftime("%Y-%m-%d %H:%M"), "precio": round(v["close"], 2)}); return ev
        elif s * (v["low" if s > 0 else "high"] - stop) <= 0:
            ev.append({"tipo": "breakeven" if mitad else "stop", "hora": hora, "ts": ts, "precio": round(stop, 2)}); return ev
        if not mitad and s * (v["high" if s > 0 else "low"] - p["objetivo1"]) >= 0:
            mitad, stop = True, pe
            ev.append({"tipo": "objetivo1", "hora": hora, "ts": ts, "precio": round(p["objetivo1"], 2)})
        if mitad and s * (v["high" if s > 0 else "low"] - p["objetivo2"]) >= 0:
            ev.append({"tipo": "objetivo2", "hora": hora, "ts": ts, "precio": round(p["objetivo2"], 2)}); return ev
        if mitad and tr and fin_bloque:
            m = ema_tr.get(fin_b)
            if m is not None and s * (v["close"] - m) < 0 and s * (v["close"] - pe) > 0:
                ev.append({"tipo": "trailing", "hora": fin_b.strftime("%H:%M"), "ts": fin_b.strftime("%Y-%m-%d %H:%M"), "precio": round(v["close"], 2)}); return ev
    return ev


def resultado(p, ev, ultimo_precio=None):
    """Convierte los eventos en resultado (R y USD) para la bitácora."""
    s = 1 if p["direccion"] == "largo" else -1
    i = next((k for k, e in enumerate(ev) if e["tipo"] == "entrada"), None)
    if i is None:
        nota = ("La vela del gatillo cerró demasiado lejos (no se persigue) y no hubo retroceso"
                if any(e["tipo"] == "no_persigue" for e in ev) else "El precio no cerró una vela de 5 min más allá de la puerta")
        return {"disparo": "no", "resultado_R": 0.0, "resultado_usd": 0.0, "salida": "sin gatillo", "nota": nota}
    ev = ev[i:]
    pe = ev[0]["precio"]
    acciones = ev[0].get("acciones", p.get("acciones", 0))
    riesgo = abs(pe - p["stop"])
    res, frac, salida = 0.0, 1.0, "abierta (fin de datos)"
    for e in ev[1:]:
        if e["tipo"] == "objetivo1":
            res += 0.5 * s * (e["precio"] - pe); frac = 0.5
        else:
            res += frac * s * (e["precio"] - pe); frac = 0
            salida = f"{e['tipo']} {e['hora']} a {e['precio']:.2f}"
    if frac and ultimo_precio is not None:  # datos acabados con posición abierta: se valora al último cierre
        res += frac * s * (ultimo_precio - pe)
        salida = f"INCOMPLETA: valorada al último cierre {ultimo_precio:.2f}"
    return {"disparo": "si", "hora_entrada": ev[0]["hora"], "precio_entrada": pe, "salida": salida,
            "resultado_R": round(res / riesgo, 2) if riesgo else 0.0,
            "resultado_usd": round(res * acciones, 2), "acciones_reales": acciones,
            "nota": "Tocó O1: mitad cobrada" if any(e["tipo"] == "objetivo1" for e in ev) else ""}
