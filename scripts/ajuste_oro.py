"""Diferencia real entre el oro al contado (XAU/USD) y el futuro de Yahoo (GC=F).

    python scripts/ajuste_oro.py AAAA-MM-DD < velas.csv     # velas de 15 min de Twelve Data (datetime;open;high;low;close)

Guarda "ajuste" en data/diario/FECHA/noticias_multi.json; multi.py lo usa en vez de la fórmula. Twelve Data da la hora de Sídney:
se busca el desfase de horas enteras con el que las dos series se mueven igual."""
import datetime as dt, json, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yahoo


def medir(filas, futuro):
    """filas: [(datetime, cierre)]; futuro: {datetime: cierre}. Devuelve (ajuste, dispersión, horas, velas)."""
    O = []
    for h in range(-24, 25):
        d = [c - futuro[t + dt.timedelta(hours=h)] for t, c in filas if t + dt.timedelta(hours=h) in futuro]
        if len(d) >= 8: m = st.median(d); O.append((st.median(abs(x - m) for x in d), h, m, len(d)))
    if not O: raise SystemExit("Pocas velas comunes: se queda la fórmula")
    e, h, m, n = min(O); return round(m, 2), round(e, 2), h, n


if __name__ == "__main__":
    fecha = sys.argv[1]; F = [l.strip().split(";") for l in sys.stdin.read().replace("\\n", "\n").splitlines() if l[:2] == "20"]
    fut = {dt.datetime.fromisoformat(v["datetime"]): v["close"] for v in yahoo.velas("GC=F", "15m", "5d", True)}
    m, e, h, n = medir([(dt.datetime.fromisoformat(f[0]), float(f[4])) for f in F], fut); print(f"ajuste {m} USD · dispersión {e} · desfase {h} h · {n} velas")
    if e > 2 or abs(m) > .012 * float(F[0][4]): raise SystemExit("Medida poco fiable: se queda la fórmula")
    r = os.path.join(yahoo.RAIZ, "data/diario", fecha, "noticias_multi.json"); d = json.load(open(r)); d["XAUUSD"]["ajuste"] = m
    json.dump(d, open(r, "w"), ensure_ascii=False, indent=1)
