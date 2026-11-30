"""
extraer_recursos.py — copia a assets/ los recursos gráficos de la app del compañero.

Lee APP/Trabajo_grado_USA-main/app.py COMO TEXTO (no lo importa ni lo modifica) y guarda:
  - assets/departamentos.geojson   (MAPA_DEP_B64: zlib + base64, 33 departamentos, propiedad "n")
  - assets/mapa_colombia.svg       (MAPA_SVG, versión clara)
  - assets/mapa_colombia_oscuro.svg (MAPA_OSCURO = mismas sustituciones de color que en su app.py)
  - assets/robot.svg               (ROBOT_SVG, ícono del asistente)
  - assets/mapa_{bogota,medellin,cartagena}.svg (MAPAS_CIUDAD: fondos de la portada con un departamento destacado)

Uso:  python extraer_recursos.py  [--app RUTA_APP_PY] [--salida CARPETA]
"""

import argparse
import ast
import base64
import json
import zlib
from pathlib import Path

AQUI = Path(__file__).resolve().parent
APP_DEFECTO = AQUI.parent / "Trabajo_grado_USA-main" / "app.py"
SALIDA_DEFECTO = AQUI / "assets"
NOMBRES = ("MAPA_SVG", "ROBOT_SVG", "MAPA_DEP_B64", "MAPAS_CIUDAD")


def constantes(ruta):
    arbol = ast.parse(Path(ruta).read_text(encoding="utf-8"))
    out = {}
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign) and len(nodo.targets) == 1 and isinstance(nodo.targets[0], ast.Name):
            nombre = nodo.targets[0].id
            if nombre in NOMBRES:
                out[nombre] = ast.literal_eval(nodo.value)   # solo literales de texto; no ejecuta código
    faltan = set(NOMBRES) - set(out)
    if faltan:
        raise ValueError(f"No se encontraron en app.py: {sorted(faltan)}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", type=Path, default=APP_DEFECTO)
    ap.add_argument("--salida", type=Path, default=SALIDA_DEFECTO)
    a = ap.parse_args()
    a.salida.mkdir(parents=True, exist_ok=True)

    c = constantes(a.app)
    geo = json.loads(zlib.decompress(base64.b64decode(c["MAPA_DEP_B64"])).decode())
    nombres = sorted(f["properties"]["n"] for f in geo["features"])
    (a.salida / "departamentos.geojson").write_text(json.dumps(geo, ensure_ascii=False), encoding="utf-8")

    oscuro = c["MAPA_SVG"].replace("#164E63", "#FFFFFF").replace("#64748B", "#CBD5E1")   # igual que MAPA_OSCURO
    (a.salida / "mapa_colombia.svg").write_text(c["MAPA_SVG"], encoding="utf-8")
    (a.salida / "mapa_colombia_oscuro.svg").write_text(oscuro, encoding="utf-8")
    (a.salida / "robot.svg").write_text(c["ROBOT_SVG"], encoding="utf-8")
    for k, svg in c["MAPAS_CIUDAD"].items():
        (a.salida / f"mapa_{k}.svg").write_text(svg, encoding="utf-8")

    print(f"GeoJSON: {len(geo['features'])} departamentos -> {', '.join(nombres)}")
    for f in sorted(a.salida.iterdir()):
        print(f"  {f.name}: {f.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
