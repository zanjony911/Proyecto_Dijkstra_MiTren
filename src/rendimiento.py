"""Medición empírica del rendimiento de las dos versiones de Dijkstra.

Metodología (reproducible):
- Se generan grafos sintéticos con semilla fija (``random.Random(semilla)``).
- Para cada tamaño se ejecuta 1 corrida de calentamiento y luego
  ``repeticiones`` corridas medidas con ``time.perf_counter()``.
- Se reporta la MEDIANA (menos sensible a interrupciones del sistema).
- Se calcula el árbol completo de caminos mínimos desde el nodo 0
  (sin parada temprana) para que el tiempo dependa solo de V y E.
- Antes de medir se comprueba que ambas versiones dan las mismas distancias.

Los grafos sintéticos sirven solo para el análisis de escalabilidad; la
aplicación principal sigue siendo la red de Mi Tren.

Uso desde la terminal::

    python -m src.rendimiento            # genera reports/resultados y reports/figuras
"""
from __future__ import annotations

import csv
import math
import platform
import random
import statistics
import time
from pathlib import Path

from .algoritmo import distancias_desde

RAIZ = Path(__file__).resolve().parent.parent
TAMANOS_DISPERSOS = (50, 100, 250, 500, 1000, 2000, 4000)
TAMANOS_DENSOS = (50, 100, 200, 400, 800)


# --------------------------------------------------------------------------
# Generadores de grafos
# --------------------------------------------------------------------------
def grafo_disperso(n: int, grado_extra: float = 1.0, semilla: int = 0,
                   peso_min: int = 1, peso_max: int = 10) -> dict:
    """Grafo no dirigido, conexo y disperso (parecido a una red de transporte).

    Primero se arma un "camino" 0-1-2-...-(n-1) para garantizar conexidad y
    después se agregan ``grado_extra * n`` aristas aleatorias. Resultado:
    E ≈ (1 + grado_extra)·n, es decir, E = O(V).
    """
    if n < 2:
        raise ValueError("Se necesitan al menos 2 nodos")
    rng = random.Random(semilla)
    g = {i: {} for i in range(n)}

    def unir(a, b):
        p = rng.randint(peso_min, peso_max)
        g[a][b] = g[b][a] = p

    for i in range(n - 1):
        unir(i, i + 1)
    for _ in range(int(grado_extra * n)):
        a, b = rng.randrange(n), rng.randrange(n)
        if a != b:
            unir(a, b)
    return g


def grafo_denso(n: int, probabilidad: float = 0.5, semilla: int = 0,
                peso_min: int = 1, peso_max: int = 10) -> dict:
    """Grafo no dirigido con cada arista presente con ``probabilidad``: E = O(V²)."""
    rng = random.Random(semilla)
    g = {i: {} for i in range(n)}
    for i in range(n - 1):                        # camino base para conexidad
        g[i][i + 1] = g[i + 1][i] = rng.randint(peso_min, peso_max)
    for a in range(n):
        for b in range(a + 2, n):
            if rng.random() < probabilidad:
                g[a][b] = g[b][a] = rng.randint(peso_min, peso_max)
    return g


def contar_aristas(g) -> int:
    """Aristas no dirigidas (cada una está guardada en dos sentidos)."""
    return sum(len(v) for v in g.values()) // 2


# --------------------------------------------------------------------------
# Medición
# --------------------------------------------------------------------------
def _cronometrar(funcion, repeticiones: int) -> list[float]:
    funcion()                                    # calentamiento
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        funcion()
        tiempos.append((time.perf_counter() - inicio) * 1000)
    return tiempos


def medir(tamanos=TAMANOS_DISPERSOS, generador=grafo_disperso, repeticiones: int = 5,
          semilla: int = 2026, tipo: str = "disperso", verbose: bool = True) -> list[dict]:
    """Mide ambas versiones para cada tamaño y devuelve una fila por (n, método)."""
    filas = []
    for n in tamanos:
        g = generador(n, semilla=semilla)
        e = contar_aristas(g)
        d_heap, _ = distancias_desde(g, 0, "heap")
        d_basico, _ = distancias_desde(g, 0, "basico")
        if d_heap != d_basico:
            raise AssertionError(f"Las versiones difieren con n={n}")
        for metodo in ("heap", "basico"):
            tiempos = _cronometrar(lambda: distancias_desde(g, 0, metodo, validar=False), repeticiones)
            fila = {"tipo": tipo, "n": n, "aristas": e, "metodo": metodo,
                    "repeticiones": repeticiones,
                    "mediana_ms": round(statistics.median(tiempos), 4),
                    "min_ms": round(min(tiempos), 4),
                    "max_ms": round(max(tiempos), 4)}
            filas.append(fila)
            if verbose:
                print(f"{tipo:9s} n={n:5d} E={e:7d} {metodo:6s} mediana={fila['mediana_ms']:10.3f} ms")
    return filas


def pendiente_loglog(filas, metodo: str, n_minimo: int = 0) -> float:
    """Pendiente de la recta log(t) vs log(n) por mínimos cuadrados.

    Si t ≈ c·n^k, la pendiente estima k (exponente empírico).
    """
    puntos = [(math.log(f["n"]), math.log(f["mediana_ms"]))
              for f in filas if f["metodo"] == metodo and f["n"] >= n_minimo and f["mediana_ms"] > 0]
    if len(puntos) < 2:
        raise ValueError("Se necesitan al menos 2 puntos")
    mx = statistics.fmean(x for x, _ in puntos)
    my = statistics.fmean(y for _, y in puntos)
    num = sum((x - mx) * (y - my) for x, y in puntos)
    den = sum((x - mx) ** 2 for x, _ in puntos)
    return num / den


def guardar_csv(filas, ruta) -> Path:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    return ruta


def leer_csv(ruta) -> list[dict]:
    with Path(ruta).open(encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    for fila in filas:
        for k in ("n", "aristas", "repeticiones"):
            fila[k] = int(fila[k])
        for k in ("mediana_ms", "min_ms", "max_ms"):
            fila[k] = float(fila[k])
    return filas


def info_equipo() -> str:
    return f"Python {platform.python_version()} · {platform.system()} {platform.machine()}"


def ejecutar_todo(repeticiones: int = 5, carpeta=RAIZ / "reports") -> dict:
    """Corre ambos experimentos, guarda CSV y figuras y devuelve un resumen."""
    import matplotlib
    matplotlib.use("Agg")
    from .visualizacion import graficar_rendimiento

    carpeta = Path(carpeta)
    dispersos = medir(TAMANOS_DISPERSOS, grafo_disperso, repeticiones, tipo="disperso")
    densos = medir(TAMANOS_DENSOS, grafo_denso, repeticiones, tipo="denso")
    guardar_csv(dispersos + densos, carpeta / "resultados" / "rendimiento.csv")

    figuras = carpeta / "figuras"
    figuras.mkdir(parents=True, exist_ok=True)
    graficar_rendimiento(dispersos, "Grafos dispersos (E ≈ 2V)").savefig(figuras / "rendimiento_disperso.png", dpi=150)
    graficar_rendimiento(dispersos, "Grafos dispersos – escala log-log", escala_log=True).savefig(
        figuras / "rendimiento_disperso_loglog.png", dpi=150)
    import matplotlib.pyplot as plt
    fig, ejes = plt.subplots(1, 2, figsize=(13, 4.6))
    graficar_rendimiento(dispersos, "Grafos dispersos (E ≈ 2V)", ax=ejes[0])
    graficar_rendimiento(dispersos, "Escala log-log", escala_log=True, ax=ejes[1])
    fig.savefig(figuras / "rendimiento_disperso_combinado.png", dpi=150)
    plt.close("all")
    graficar_rendimiento(densos, "Grafos densos (p = 0.5, E ≈ V²/4)").savefig(figuras / "rendimiento_denso.png", dpi=150)

    resumen = {
        "equipo": info_equipo(),
        "pendiente_heap_disperso": pendiente_loglog(dispersos, "heap", 250),
        "pendiente_basico_disperso": pendiente_loglog(dispersos, "basico", 250),
        "pendiente_heap_denso": pendiente_loglog(densos, "heap", 100),
        "pendiente_basico_denso": pendiente_loglog(densos, "basico", 100),
    }
    with (carpeta / "resultados" / "resumen.txt").open("w", encoding="utf-8") as f:
        for k, v in resumen.items():
            f.write(f"{k}: {v if isinstance(v, str) else round(v, 3)}\n")
    return resumen


if __name__ == "__main__":
    for clave, valor in ejecutar_todo().items():
        print(clave, "=", valor if isinstance(valor, str) else round(valor, 3))
