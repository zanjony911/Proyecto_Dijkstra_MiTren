"""Gráficas del proyecto: red de Mi Tren, ruta encontrada y rendimiento.

Requiere ``networkx`` (solo para el acomodo de nodos y el dibujo) y
``matplotlib``. NetworkX NO se usa para calcular rutas.
"""
from __future__ import annotations

# Colores elegidos para distinguir las líneas en las figuras
# (no pretenden reproducir la identidad gráfica oficial).
COLORES_LINEA = {"L1": "#1f6fd1", "L2": "#e08a00", "L3": "#b5179e", "L4": "#0d9488",
                 "MC": "#65a30d", "MP": "#475569"}
COLOR_RUTA = "#7c3aed"


def _posiciones(grafo, semilla=42):
    import networkx as nx
    G = nx.Graph()
    for a, vecinos in grafo.items():
        for b in vecinos:
            G.add_edge(a, b)
    try:
        return nx.kamada_kawai_layout(G)
    except Exception:  # p. ej., si falta scipy
        return nx.spring_layout(G, seed=semilla)


def cargar_posiciones(ruta):
    """Lee coordenadas esquemáticas (x, y) dibujadas a mano para la red.

    No son coordenadas geográficas: solo acomodan las líneas de forma parecida
    al plano (L1 norte-sur, L2 hacia el oriente, L3 de Zapopan a Tlaquepaque).
    """
    import csv
    from pathlib import Path
    with Path(ruta).open(encoding="utf-8-sig", newline="") as f:
        return {fila["estacion"]: (float(fila["x"]), float(fila["y"])) for fila in csv.DictReader(f)}


def _orientar(pos, sur, norte, oeste, este):
    """Gira/refleja el acomodo para que ``norte`` quede arriba y ``este`` a la derecha.

    Es solo estético: el acomodo automático sale en una orientación arbitraria
    y así se parece más al plano de la ciudad.
    """
    import math
    if not all(k in pos for k in (sur, norte, oeste, este)):
        return pos
    dx, dy = pos[norte][0] - pos[sur][0], pos[norte][1] - pos[sur][1]
    giro = math.pi / 2 - math.atan2(dy, dx)
    c, s = math.cos(giro), math.sin(giro)
    nuevo = {k: (c * x - s * y, s * x + c * y) for k, (x, y) in pos.items()}
    if nuevo[este][0] < nuevo[oeste][0]:
        nuevo = {k: (-x, y) for k, (x, y) in nuevo.items()}
    return nuevo


def dibujar_red(grafo, ruta=None, titulo=None, ax=None):
    """Dibujo genérico de un grafo simple con una ruta resaltada (versión inicial)."""
    import matplotlib.pyplot as plt
    import networkx as nx
    G = nx.Graph()
    for a, vecinos in grafo.items():
        G.add_node(a)
        for b, peso in vecinos.items():
            G.add_edge(a, b, weight=peso)
    pos = _posiciones(grafo)
    ruta = ruta or []
    en_ruta = {frozenset(p) for p in zip(ruta, ruta[1:])}
    if ax is None:
        fig, ax = plt.subplots(figsize=(14, 10))
    else:
        fig = ax.figure
    nx.draw_networkx(G, pos=pos, ax=ax, node_size=180, font_size=7,
                     edge_color=[COLOR_RUTA if frozenset(e) in en_ruta else "#bcc4cb" for e in G.edges],
                     width=[3.2 if frozenset(e) in en_ruta else 1 for e in G.edges],
                     node_color=["#86efac" if n in ruta else "#cbd5e1" for n in G.nodes])
    ax.set_title(titulo or "Red topológica – tiempos SIMULADOS")
    ax.axis("off")
    fig.tight_layout()
    return fig


def dibujar_mitren(red, resultado=None, ax=None, mostrar_pesos=False):
    """Dibuja la red de Mi Tren con un color por línea y la ruta resaltada.

    ``red`` es un :class:`src.red.RedMiTren` y ``resultado`` un
    :class:`src.red.ResultadoRuta` (opcional). El acomodo es topológico, no
    geográfico.
    """
    import matplotlib.pyplot as plt
    import networkx as nx
    from matplotlib.lines import Line2D

    from pathlib import Path
    grafo = red.grafo_simple()
    archivo_pos = Path(__file__).resolve().parent.parent / "data" / "raw" / "posiciones_esquematicas.csv"
    pos = cargar_posiciones(archivo_pos) if archivo_pos.exists() else {}
    if set(pos) != set(grafo):          # si faltan estaciones, acomodo automático
        pos = _orientar(_posiciones(grafo), sur="Periférico Sur", norte="Auditorio",
                        oeste="Arcos de Zapopan", este="Tetlán")
    G = nx.Graph()
    G.add_nodes_from(grafo)
    if ax is None:
        fig, ax = plt.subplots(figsize=(15, 13))
    else:
        fig = ax.figure

    ruta = resultado.estaciones if resultado is not None and resultado.existe else []
    aristas_ruta = list(zip(ruta, ruta[1:]))

    # 1) ruta debajo, gruesa y verde
    if aristas_ruta:
        nx.draw_networkx_edges(G, pos, edgelist=aristas_ruta, ax=ax, width=9,
                               edge_color=COLOR_RUTA, alpha=0.45)
    # 2) tramos, un color por línea
    for linea, color in COLORES_LINEA.items():
        aristas = [(t.origen, t.destino) for t in red.tramos if t.linea == linea]
        nx.draw_networkx_edges(G, pos, edgelist=aristas, ax=ax, width=2.6, edge_color=color)
    # 3) correspondencias peatonales (estaciones de distinto nombre)
    caminatas = [(c.estacion_a, c.estacion_b) for c in red.transbordos if c.estacion_a != c.estacion_b]
    if caminatas:
        nx.draw_networkx_edges(G, pos, edgelist=caminatas, ax=ax, width=2,
                               style="dashed", edge_color="#444")
    # 4) nodos: amarillo = origen/destino, verde = en la ruta, borde grueso = transbordo
    transbordo = red.estaciones_transbordo
    nodos = list(G.nodes)
    extremos = {ruta[0], ruta[-1]} if ruta else set()
    colores = ["#facc15" if n in extremos else "#c4b5fd" if n in ruta else "white" for n in nodos]
    brt = {n for n, ls in red.lineas_de_estacion.items() if all(l.startswith("M") for l in ls)}
    nx.draw_networkx_nodes(G, pos, nodelist=nodos, ax=ax, node_color=colores,
                           node_size=[260 if n in transbordo else 55 if n in brt else 120 for n in nodos],
                           edgecolors=["black" if n in transbordo else "#555" for n in nodos],
                           linewidths=[2 if n in transbordo else 1 for n in nodos])
    # Etiquetas: L1 a la izquierda, el resto a la derecha
    for n, (x, y) in pos.items():
        lineas = red.lineas_de_estacion.get(n, [])
        if n in brt:                                      # Mi Macro: etiqueta chica
            if lineas == ["MP"] and y > -1 and x > -6:   # tramo norte
                ax.annotate(n, (x, y), xytext=(3, 5), textcoords="offset points", rotation=35, fontsize=5.5)
            elif lineas == ["MP"] and y < -18.3:         # tramo sur
                ax.annotate(n, (x, y), xytext=(3, -5), textcoords="offset points", rotation=-35,
                            ha="left", va="top", fontsize=5.5)
            elif (lineas == ["MP"] and x < -7) or (lineas == ["MC"] and y < -8.8):  # oeste / Calzada sur
                ax.annotate(n, (x, y), xytext=(-5, 0), textcoords="offset points", ha="right",
                            va="center", fontsize=5.5)
            else:
                ax.annotate(n, (x, y), xytext=(5, 0), textcoords="offset points", va="center", fontsize=5.5)
            continue
        if n == "Independencia":                           # evita chocar con Bicentenario
            ax.annotate(n, (x, y), xytext=(-6, -8), textcoords="offset points",
                        ha="right", va="top", fontsize=7.5, fontweight="bold")
            continue
        if n == "Plaza Universidad":                       # evita chocar con L3
            ax.annotate(n, (x, y), xytext=(-2, -9), textcoords="offset points",
                        ha="right", va="top", fontsize=7.5, fontweight="bold")
            continue
        if n == "Guadalajara Centro":
            ax.annotate(n, (x, y), xytext=(-6, 7), textcoords="offset points",
                        ha="right", va="bottom", fontsize=7.5, fontweight="bold")
            continue
        if lineas == ["L3"] and x < 0:                     # tramo L3 Zapopan
            ax.annotate(n, (x, y), xytext=(-4, -6), textcoords="offset points",
                        rotation=35, ha="right", va="top", fontsize=7.5)
            continue
        if lineas == ["L2"]:                               # tramo horizontal
            ax.annotate(n, (x, y), xytext=(4, 6), textcoords="offset points",
                        rotation=35, ha="left", va="bottom", fontsize=7.5)
            continue
        izquierda = "L1" in lineas and n != "Ávila Camacho"
        ax.annotate(n, (x, y), xytext=(-8 if izquierda else 8, 0), textcoords="offset points",
                    ha="right" if izquierda else "left", va="center", fontsize=7.5,
                    fontweight="bold" if n in transbordo else "normal")
    if mostrar_pesos:
        pesos = {(t.origen, t.destino): f"{t.minutos:g}" for t in red.tramos}
        nx.draw_networkx_edge_labels(G, pos, edge_labels=pesos, font_size=6, ax=ax)

    from .utils import nombre_linea
    leyenda = [Line2D([0], [0], color=c, lw=3, label=nombre_linea(l)) for l, c in COLORES_LINEA.items()]
    leyenda.append(Line2D([0], [0], color="#444", lw=2, ls="--", label="Correspondencia peatonal"))
    leyenda.append(Line2D([0], [0], marker="o", color="w", markeredgecolor="black", markersize=10,
                          markeredgewidth=2, label="Estación de transbordo"))
    if ruta:
        leyenda.append(Line2D([0], [0], color=COLOR_RUTA, lw=8, alpha=0.45, label="Ruta óptima"))
    ax.legend(handles=leyenda, loc="lower left", fontsize=9)

    if ruta:
        titulo = (f"{resultado.origen} → {resultado.destino}: {resultado.costo_total:g} min "
                  f"({len(resultado.transbordos)} transbordo(s)) – tiempos SIMULADOS")
    else:
        titulo = "Mi Tren (L1–L4) y Mi Macro (Calzada y Periférico) – esquema, tiempos SIMULADOS"
    ax.set_title(titulo, fontsize=12)
    ax.axis("off")
    fig.tight_layout()
    return fig


def graficar_rendimiento(filas, titulo="Dijkstra: heap vs. búsqueda lineal", escala_log=False, ax=None):
    """Grafica tiempo mediano (ms) contra número de nodos.

    ``filas`` es una lista de diccionarios con llaves ``n``, ``metodo`` y
    ``mediana_ms`` (formato que produce ``src.rendimiento.medir``).
    """
    import matplotlib.pyplot as plt
    if ax is None:
        fig, ax = plt.subplots(figsize=(7.5, 4.8))
    else:
        fig = ax.figure
    estilos = {"heap": ("Optimizado (heap)", "#16a34a", "o"),
               "basico": ("Básico (búsqueda lineal)", "#dc2626", "s")}
    for metodo, (etiqueta, color, marca) in estilos.items():
        puntos = sorted((f["n"], f["mediana_ms"]) for f in filas if f["metodo"] == metodo)
        if puntos:
            ax.plot(*zip(*puntos), marker=marca, color=color, label=etiqueta)
    ax.set_xlabel("Número de nodos (V)")
    ax.set_ylabel("Tiempo mediano (ms)")
    if escala_log:
        ax.set_xscale("log")
        ax.set_yscale("log")
    ax.set_title(titulo)
    ax.grid(alpha=0.3, which="both")
    ax.legend()
    fig.tight_layout()
    return fig


def comparar_penalizaciones(red, origen, destino, penalizaciones=(0, 3)):
    """Dibuja lado a lado la ruta óptima para distintas penalizaciones por transbordo."""
    import matplotlib.pyplot as plt
    fig, ejes = plt.subplots(1, len(penalizaciones), figsize=(10 * len(penalizaciones), 9))
    for ax, p in zip(ejes, penalizaciones):
        r = red.calcular_ruta(origen, destino, penalizacion=p)
        dibujar_mitren(red, r, ax=ax)
        ax.set_title(f"Penalización {p:g} min: {' → '.join(r.lineas_usadas)} "
                     f"({r.costo_total:g} min, {len(r.transbordos)} transbordo(s))", fontsize=13)
    fig.tight_layout()
    return fig
