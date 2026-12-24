"""Comprueba que cada clave responde. No muestra claves, no avisa y no toca órdenes."""
import datetime as dt, os, sys, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ia_gratis, nocturna
from yahoo import NY, velas
E = os.environ; mal = 0
def prueba(nombre, f):
    global mal
    try: print(nombre, "-> BIEN:", f())
    except urllib.error.HTTPError as e: mal += 1; print(nombre, "-> FALLA: HTTP", e.code)
    except Exception as e: mal += 1; print(nombre, "-> FALLA:", type(e).__name__, str(e)[:120])
def alpaca(feed, minutos):
    z = dt.datetime.now(NY) - dt.timedelta(minutes=minutos); b = nocturna.barras(z - dt.timedelta(days=1), z, feed)
    return f"{len(b)} velas, última {b[-1]['t'] if b else 'ninguna'}"
print("secretos presentes:", {k: bool(E.get(k)) for k in ("ALPACA_ID", "ALPACA_SECRETO", "GROQ_API_KEY", "GEMINI_API_KEY", "NTFY_TEMA")})
prueba("Alpaca sip", lambda: alpaca("sip", 16)); prueba("Alpaca iex", lambda: alpaca("iex", 0))
prueba("Groq", lambda: ia_gratis._chat("https://api.groq.com/openai/v1/chat/completions", E.get("GROQ_API_KEY", ""), "openai/gpt-oss-20b", "Responde solo: hola")[:20])
prueba("Gemini", lambda: ia_gratis._gemini(E.get("GEMINI_API_KEY", ""), "gemini-3.5-flash-lite", 'Responde solo JSON: {"ok":true}')[:30])
prueba("Velas de NVDA para el bot", lambda: velas("NVDA", "1m", "5d", True)[-1]["datetime"])
sys.exit(1 if mal else 0)
