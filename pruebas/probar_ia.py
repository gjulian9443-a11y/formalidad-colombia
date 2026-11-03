# Uso (en la carpeta pagina_formalidad):  python pruebas/probar_ia.py
"""Prueba la clave de la IA (OpenAI o Gemini) de .streamlit/secrets.toml. No muestra la clave."""
import json
import sys
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

ruta = Path(__file__).resolve().parent.parent / ".streamlit" / "secrets.toml"
cfg = tomllib.loads(ruta.read_text(encoding="utf-8"))
faltan = [k for k in ("IA_API_KEY", "IA_BASE_URL", "IA_MODEL") if not cfg.get(k)]
if faltan:
    sys.exit(f"Faltan en secrets.toml: {', '.join(faltan)}")
print(f"Modelo: {cfg['IA_MODEL']} | URL: {cfg['IA_BASE_URL']} | clave: {len(cfg['IA_API_KEY'])} caracteres")
mensajes = [{"role": "user", "content": "Responde solo con la palabra: funciona"}]
if "gemini" in cfg["IA_MODEL"]:
    cuerpo = {"model": cfg["IA_MODEL"], "messages": mensajes, "max_tokens": 50, "reasoning_effort": "low"}
else:
    cuerpo = {"model": cfg["IA_MODEL"], "messages": mensajes, "max_completion_tokens": 200,
              "reasoning_effort": cfg.get("IA_ESFUERZO", "none")}
req = urllib.request.Request(cfg["IA_BASE_URL"].rstrip("/") + "/chat/completions", json.dumps(cuerpo).encode("utf-8"),
                             {"Content-Type": "application/json", "Authorization": "Bearer " + cfg["IA_API_KEY"]})
try:
    with urllib.request.urlopen(req, timeout=40) as r:
        texto = json.loads(r.read().decode("utf-8"))["choices"][0]["message"].get("content")
    print("OK. Respuesta del modelo:", texto)
except urllib.error.HTTPError as e:
    print(f"ERROR HTTP {e.code}:", e.read().decode("utf-8", "replace")[:400])
except Exception as e:
    print("ERROR:", type(e).__name__, e)
