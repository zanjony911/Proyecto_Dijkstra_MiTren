"""Genera presentacion.html (un solo archivo, funciona sin internet salvo la fuente).

Uso, desde la raíz del proyecto:
    python presentacion/construir.py

Toma los datos directamente del proyecto (CSV de la red, mediciones de
rendimiento y ranking de estaciones críticas calculado con nuestro Dijkstra)
y los incrusta junto con motor.js en plantilla.html.
"""
import json
import sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
RAIZ = CARPETA.parent
sys.path.insert(0, str(RAIZ))

from src.red import RedMiTren                       # noqa: E402
from src.utils import NOMBRES_LINEA                  # noqa: E402
from src.rendimiento import leer_csv                 # noqa: E402
from src.visualizacion import cargar_posiciones      # noqa: E402


def main() -> None:
    red = RedMiTren()
    datos = {
        "lineas": red.lineas,
        "nombres": NOMBRES_LINEA,
        "tramos": [[t.origen, t.destino, t.minutos, t.linea] for t in red.tramos],
        "transbordos": [[c.estacion_a, c.linea_a, c.estacion_b, c.linea_b, c.minutos_caminata]
                        for c in red.transbordos],
        "pos": cargar_posiciones(RAIZ / "data" / "raw" / "posiciones_esquematicas.csv"),
        "rendimiento": [{k: f[k] for k in ("tipo", "n", "aristas", "metodo", "mediana_ms")}
                        for f in leer_csv(RAIZ / "reports" / "resultados" / "rendimiento.csv")],
        "criticas": red.estaciones_criticas(),
    }
    html = (CARPETA / "plantilla.html").read_text(encoding="utf-8")
    motor = (CARPETA / "motor.js").read_text(encoding="utf-8")
    html = html.replace("/*__MOTOR__*/", motor).replace("/*__DATOS__*/", json.dumps(datos, ensure_ascii=False))
    salida = CARPETA / "presentacion.html"
    salida.write_text(html, encoding="utf-8")
    print("Presentación generada:", salida)


if __name__ == "__main__":
    main()
