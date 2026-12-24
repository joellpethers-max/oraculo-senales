"""Tabla y tickets del Oráculo NVDA calculados con las fórmulas del propio autor. Funciones puras: las usan igual el proceso en vivo y la prueba histórica.
Hallazgo del 24-dic-2026: sus medias son EMA 20/50/200 de velas de 1 MINUTO (cierre de las 16:00 solo con sesión regular; pre-mercado con todas las horas).
Diferencia típica con 12 tablas publicadas: menos de 1 centavo. Su "campana 9:31" es la subasta de apertura (apertura de la vela de las 9:30)."""
from indicadores import sar as _sar


def ema(C, n):
    if len(C) < n:
        return None
    e = C[0]; k = 2 / (n + 1)
    for c in C:
        e += (c - e) * k
    return e


def bloque(V):
    """V: velas de 1 min [m,o,h,l,c] en orden. Medias, Bollinger y SAR de la última."""
    C = [v[4] for v in V[-1200:]]; W = C[-20:]; m = sum(W) / len(W); sd = (sum((x - m) ** 2 for x in W) / len(W)) ** .5; U = V[-400:]
    b = {"m20": ema(C, 20), "m50": ema(C, 50), "m200": ema(C, 200), "bs": m + 2 * sd, "bi": m - 2 * sd, "sar": _sar([v[2] for v in U], [v[3] for v in U])[-1]}
    if b["m200"] is None:
        return None
    b["iman"] = (b["m20"] + b["m50"] + b["m200"]) / 3
    b["orden"] = 1 if b["m20"] > b["m50"] > b["m200"] else -1 if b["m20"] < b["m50"] < b["m200"] else 0
    return b


def tabla(regular_ayer, post_ayer, noche, pre, apertura, seguidas_regular, seguidas_todas):
    """regular_ayer/post_ayer/noche/pre: velas de cada tramo. seguidas_*: velas de 1 min para las medias (hasta las 16:00 y hasta las 9:29)."""
    c4, pm = bloque(seguidas_regular), bloque(seguidas_todas)
    if not c4 or not pm or not pre or not regular_ayer:
        return None
    mx = lambda V: max(v[2] for v in V); mn = lambda V: min(v[3] for v in V)
    of = list(regular_ayer) + list(post_ayer or []); ext = list(noche or []) + list(pre); O = apertura
    T = {"apertura": O, "cierre_4pm": regular_ayer[-1][4], "corte_8pm": post_ayer[-1][4] if post_ayer else None, "max_ayer": mx(of), "min_ayer": mn(of),
         "max_pm": mx(pre), "min_pm": mn(pre), "cuatro_am": pre[0][1], "max_noche": mx(noche) if noche else None, "min_noche": mn(noche) if noche else None,
         "c4": c4, "pm": pm, "max_ext": mx(ext), "min_ext": mn(ext)}
    T.update(hitos7(pre)); T["tres_terminos"] = tres_terminos(pre, O)
    T["t_pm"], T["t_of"], T["t_ext"] = (.33 * (T["max_" + k] - T["min_" + k]) for k in ("pm", "ayer", "ext"))
    T["pb"] = (O - pm["bi"]) / (pm["bs"] - pm["bi"]) * 100 if pm["bs"] > pm["bi"] else 50.
    r = T["max_ext"] - T["min_ext"]; T["radar3"] = (O - T["min_ext"]) / r * 100 if r else 50.
    T["gap"] = O - T["cierre_4pm"]
    T["alerta95"] = 1 if abs(O - T["max_pm"]) <= .0015 * O else -1 if abs(O - T["min_pm"]) <= .0015 * O else 0
    return T


def tres_terminos(pre, apertura):
    """Ley de los 3 Términos de la Vela (21-dic-2026, «regla permanente»): si en la 1.ª etapa del pre-mercado sale un extremo adelantado
    y el precio vuelve y cruza la apertura de las 4:00, avisa reversión. 1 = al alza, -1 = a la baja, 0 = nada. 1.ª etapa: primer tercio, 4:00-5:50."""
    o4 = pre[0][1]; a, b = max(pre, key=lambda v: v[2]), min(pre, key=lambda v: v[3])
    if a[0] < 350 and a[2] > o4 and apertura < o4: return -1
    if b[0] < 350 and b[3] < o4 and apertura > o4: return 1
    return 0


def hitos7(pre):
    """Postal 1467: además de las 4:00, encuadran la apertura el precio de las 7:00 y los extremos de 7:00 a 9:30."""
    S = [v for v in pre if v[0] >= 420]
    return {"siete_am": S[0][1], "max_7": max(v[2] for v in S), "min_7": min(v[3] for v in S)} if S else {"siete_am": None, "max_7": None, "min_7": None}


def escalera(T):
    """Todos los escalones del mapa: nombre -> precio."""
    O, pm, c4 = T["apertura"], T["pm"], T["c4"]; N = {}
    for n, t, R in (("PM", T["t_pm"], T["max_pm"] - T["min_pm"]), ("oficial", T["t_of"], T["max_ayer"] - T["min_ayer"]), ("extendido", T["t_ext"], T["max_ext"] - T["min_ext"])):
        if n == "extendido" and T["max_noche"] is None:
            continue
        for k in (1, 2):
            N[f"+{33 * k}% {n}"] = O + k * t; N[f"-{33 * k}% {n}"] = O - k * t
        N[f"giro extremo superior {n}"] = O + R; N[f"giro extremo inferior {n}"] = O - R
    N["zona superior del tercio"] = T["max_ayer"] - T["t_of"]; N["zona inferior del tercio"] = T["min_ayer"] + T["t_of"]
    for k in (1, 2, 3):
        N[f"{k}/3 del gap"] = O - T["gap"] * k / 3
    for b, n in ((pm, "PM"), (c4, "4PM")):
        for k, q in (("m20", "Media 20"), ("m50", "Media 50"), ("m200", "Media 200"), ("iman", "Imán"), ("bs", "Banda superior"), ("bi", "Banda inferior"), ("sar", "SAR")):
            N[f"{q} {n}"] = b[k]
    for k, q in (("max_ayer", "Máximo de ayer"), ("min_ayer", "Mínimo de ayer"), ("corte_8pm", "Corte 8PM"), ("max_pm", "Lechuga (máximo pre-mercado)"), ("min_pm", "Barrido (mínimo pre-mercado)"),
                 ("cuatro_am", "Frontera 4AM"), ("max_noche", "Máximo nocturno"), ("min_noche", "Mínimo nocturno"),
                 ("siete_am", "Hito 7AM"), ("max_7", "Máximo 7:00-9:30"), ("min_7", "Mínimo 7:00-9:30")):
        if T.get(k) is not None:
            N[q] = T[k]
    return N


def direccion(T):
    """Sesgo del Ticket #1. Orden deducido de sus planes de diciembre: sincronía de los dos ecosistemas; si no, exceso fuera de banda; si no, Radar 3."""
    a, b = T["pm"]["orden"], T["c4"]["orden"]
    if a and a == b:
        return a, "sincronía " + ("alcista" if a > 0 else "bajista") + " de los dos ecosistemas"
    if T["radar3"] >= 66 and T["pb"] > 100:
        return -1, f"exceso fuera de banda (%B {T['pb']:.0f} %) sin sincronía"
    if T["radar3"] <= 34:
        return -1, f"Radar 3 en zona de venta ({T['radar3']:.0f} %)"
    if T["radar3"] >= 66:
        return 1, f"Radar 3 en zona de compra ({T['radar3']:.0f} %)"
    return 0, f"mitad del rango ({T['radar3']:.0f} %) y ecosistemas sin sincronía"


def alerta95(T, uno=.0015, par=.01):
    """Radar 4 (tablas del 8 al 24-dic-2026). +1 alcista, -1 bajista, 0 sin alerta. Solo informa: no fija la dirección.
    Individual: la campana casi toca un extremo del pre-mercado o de la noche (0,12 y 0,14 USD sí; 0,28 y 0,29 no). [fijado] 0,15 %.
    Doble («par del 95 %»): los dos máximos, o los dos mínimos, cerca (el más lejano que aceptó, 1,24; rechazó 1,49) y el Radar 3 en la zona de ese lado. [fijado] 1 %."""
    o = T["apertura"]; q = lambda k: abs(o - T[k]) / o if T.get(k) else 9
    for s, a, b in ((1, "max_pm", "max_noche"), (-1, "min_pm", "min_noche")):
        if max(q(a), q(b)) <= par and (T["radar3"] >= 200 / 3 if s > 0 else T["radar3"] <= 100 / 3): return s
    d, s = min((q(k), s) for k, s in (("max_pm", 1), ("max_noche", 1), ("min_pm", -1), ("min_noche", -1)))
    return s if d <= uno else 0


def ticket(T, s, N=None, min_stop=.0025, max_stop=.012, holgura=.0004):
    """Ruptura confirmada de la parada del pre-mercado. Stop detrás del primer escalón que deja aire; objetivos, los siguientes escalones."""
    N = N or escalera(T); p = T["max_pm"] if s > 0 else T["min_pm"]
    if s * (T["apertura"] - p) > 0:
        p = T["apertura"]
    atras = sorted((q for q in N.values() if s * (p - q) >= min_stop * p), key=lambda q: s * (p - q))
    st = atras[0] - s * holgura * p if atras and s * (p - atras[0]) <= max_stop * p else p - s * max_stop * p
    d = abs(p - st); ad = sorted((q for q in N.values() if s * (q - p) > 0), key=lambda q: s * q)
    o1 = next((q for q in ad if s * (q - p) >= d), p + s * 1.5 * d); o2 = next((q for q in ad if s * (q - p) >= 2 * d and s * (q - o1) >= .5 * d), p + s * 3 * d)
    return {"direccion": "largo" if s > 0 else "corto", "puerta": p, "stop": st, "objetivo1": o1, "objetivo2": o2}
