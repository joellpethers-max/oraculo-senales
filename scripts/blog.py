"""Mantiene el archivo completo del blog y extrae lo nuevo.

    python scripts/blog.py            # descarga entradas nuevas y escribe data/blog/nuevas.md
    python scripts/blog.py --todo     # vuelve a descargar las 3.851+ entradas

Archivo: data/blog/posts.jsonl.gz (una entrada por línea: fecha, titulo, url, etiquetas, texto).
Planes del Oráculo publicados: data/blog/oraculos.jsonl (para comparar con nuestra tabla).
"""
import gzip, html, json, os, re, sys, time, urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CFG = json.load(open(os.path.join(RAIZ, "config.json")))
# El archivo completo del blog vive en el repositorio PRIVADO oraculo-blog (no se publica)
ARCH = os.path.normpath(os.path.join(RAIZ, _CFG.get("archivo_blog", "data/blog/posts.jsonl.gz")))
ORAC = os.path.join(RAIZ, "data/blog/oraculos.jsonl")
NUEVAS = os.path.join(RAIZ, "data/blog/nuevas.md")  # local, ignorado por git
FEED = "https://invertirenamerica.blogspot.com/feeds/posts/default?alt=json&max-results=25&start-index={}"
RUIDO = re.compile(r"[{}]|;\s*$|=>|function|const |rgba|^\s*(//|/\*|\*)|googleapis|promiseId")  # ";" solo al final (código), no en el texto


def limpiar(b):
    b = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", b)
    b = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>|</tr>", "\n", b)
    t = html.unescape(re.sub(r"<[^>]+>", "", b))
    lineas = [l.strip() for l in t.splitlines() if l.strip() and not RUIDO.search(l)]
    return "\n".join(lineas)


def pagina(idx, intentos=4, timeout=60):
    for intento in range(intentos):
        try:
            with urllib.request.urlopen(FEED.format(idx), timeout=timeout) as r:
                return json.load(r)["feed"]
        except Exception as e:
            print("reintento", idx, e)
            if intento < intentos - 1:
                time.sleep(5 * (intento + 1))
    raise RuntimeError(f"No se pudo leer el feed en start-index={idx}")


def entrada(e):
    body = e.get("content", e.get("summary", {})).get("$t", "")
    return {"fecha": e["published"]["$t"][:10], "publicado": e["published"]["$t"], "titulo": e["title"]["$t"],
            "url": next((l["href"] for l in e["link"] if l["rel"] == "alternate"), ""),
            "etiquetas": [c["term"] for c in e.get("category", [])], "texto": limpiar(body)}


def cargar():
    if not os.path.exists(ARCH):
        return []
    with gzip.open(ARCH, "rt") as f:
        return [json.loads(l) for l in f]


def guardar(posts):
    os.makedirs(os.path.dirname(ARCH), exist_ok=True)
    posts = sorted({p["url"]: p for p in posts}.values(), key=lambda p: p.get("publicado", p["fecha"]))
    with gzip.open(ARCH, "wt") as f:
        for p in posts:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    return posts


def plan_oraculo(p):
    """Extrae las líneas de plan (Plan #1/#2, objetivos, límite de protección) de una entrada del Oráculo."""
    L = p["texto"].splitlines()
    out = [l for l in L if re.search(r"PLAN #|Objetivo de Ganancia|Límite de Protección|Gatillo|Entrada|CAMPANA|HÉRCULES|ALERTA 95", l, re.I)]
    return out[:40]


def main(todo=False):
    posts = [] if todo else cargar()
    sin_archivo = not todo and not posts
    conocidas = {p["url"] for p in posts}
    if os.path.exists(ORAC):
        orac_vistos = {json.loads(l)["url"] for l in open(ORAC)}
    else:
        orac_vistos = set()
    nuevas, idx, total = [], 1, None
    while total is None or idx <= total:
        f = pagina(idx)
        total = int(f["openSearch$totalResults"]["$t"])
        es = f.get("entry", [])
        if not es:
            break
        lote = [entrada(e) for e in es]
        frescas = [p for p in lote if p["url"] not in conocidas]
        nuevas += frescas
        if sin_archivo or (not todo and len(frescas) < len(lote)):
            break  # sin el archivo privado solo se mira la portada (25 entradas)
        idx += len(es)
    if sin_archivo:
        print("Archivo privado no disponible: solo se revisa la portada y no se guarda texto.")
        posts = nuevas
    else:
        posts = guardar(posts + nuevas)
    print(f"Archivo: {len(posts)} entradas ({posts[0]['fecha']} a {posts[-1]['fecha']}); nuevas: {len(nuevas)}")
    with open(ORAC, "a") as f:
        for p in nuevas:
            if "Oráculo" in p["titulo"] and p["url"] not in orac_vistos:
                f.write(json.dumps({"titulo": p["titulo"], "url": p["url"], "publicado": p["publicado"]}, ensure_ascii=False) + "\n")
    L = [f"# Entradas nuevas del blog ({len(nuevas)})", ""]
    for p in sorted(nuevas, key=lambda p: p["publicado"]):
        L += [f"## {p['fecha']} · {p['titulo']}", f"{p['url']} · {', '.join(p['etiquetas'])}", "", p["texto"][:6000], ""]
    open(NUEVAS, "w").write("\n".join(L))


if __name__ == "__main__":
    main("--todo" in sys.argv)
