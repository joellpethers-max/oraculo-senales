"""Indicadores técnicos del reglamento (Unidad 1): EMAs 3/9/20/50/200, Bollinger, SAR, MACD."""
import math


def ema(vals, n):
    out, k, e = [], 2 / (n + 1), None
    for i, v in enumerate(vals):
        if e is None:
            if i + 1 < n:
                out.append(None)
                continue
            e = sum(vals[i + 1 - n:i + 1]) / n
        else:
            e = v * k + e * (1 - k)
        out.append(e)
    return out


def sma(vals, n):
    return [None if i + 1 < n else sum(vals[i + 1 - n:i + 1]) / n for i in range(len(vals))]


def bollinger(closes, n=20, k=2.0):
    mid = sma(closes, n)
    up, lo = [], []
    for i, m in enumerate(mid):
        if m is None:
            up.append(None); lo.append(None); continue
        w = closes[i + 1 - n:i + 1]
        sd = math.sqrt(sum((x - m) ** 2 for x in w) / n)
        up.append(m + k * sd); lo.append(m - k * sd)
    return up, mid, lo


def sar(highs, lows, step=0.02, maxaf=0.2):
    """Parabólica SAR de Wilder. Devuelve lista con el SAR de cada vela."""
    n = len(highs)
    if n < 2:
        return [None] * n
    out = [None] * n
    up = highs[1] >= highs[0]
    ep = highs[1] if up else lows[1]
    s = lows[0] if up else highs[0]
    af = step
    out[1] = s
    for i in range(2, n):
        s = s + af * (ep - s)
        if up:
            s = min(s, lows[i - 1], lows[i - 2])
            if lows[i] < s:
                up, s, ep, af = False, ep, lows[i], step
            elif highs[i] > ep:
                ep, af = highs[i], min(af + step, maxaf)
        else:
            s = max(s, highs[i - 1], highs[i - 2])
            if highs[i] > s:
                up, s, ep, af = True, ep, highs[i], step
            elif lows[i] < ep:
                ep, af = lows[i], min(af + step, maxaf)
        out[i] = s
    return out


def macd(closes, f=12, s=26, sig=9):
    ef, es = ema(closes, f), ema(closes, s)
    line = [None if a is None or b is None else a - b for a, b in zip(ef, es)]
    start = next(i for i, v in enumerate(line) if v is not None)
    sg = [None] * start + ema(line[start:], sig)
    return line, sg


def doji_t(o, h, l, c):
    """Unidad 3.2: Libélula (T, largo) o Lápida (T invertida, corto)."""
    rng = h - l
    if rng <= 0:
        return None
    cuerpo = abs(c - o)
    if cuerpo > 0.1 * rng:
        return None
    if (min(o, c) - l) >= 0.6 * rng and (h - max(o, c)) <= 0.15 * rng:
        return "libelula"
    if (h - max(o, c)) >= 0.6 * rng and (min(o, c) - l) <= 0.15 * rng:
        return "lapida"
    return None
