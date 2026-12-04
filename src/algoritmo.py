"""Implementaciones propias del algoritmo de Dijkstra.

El grafo se representa como lista de adyacencia con diccionarios::

    grafo = {"A": {"B": 5, "C": 1}, "B": {...}, ...}

Los nodos pueden ser cualquier valor "hasheable" (texto, tuplas, números).
Las aristas pueden ser dirigidas; para un grafo no dirigido se guardan en
ambos sentidos.

Versiones:
- ``dijkstra`` (optimizada): cola de prioridad con ``heapq`` (montículo binario).
  Complejidad O((V + E) log V).
- ``dijkstra_basico`` (referencia): elige el siguiente nodo con una búsqueda
  lineal entre los pendientes. Complejidad O(V² + E).

Ninguna de las dos usa funciones de caminos mínimos de bibliotecas externas.
"""
from __future__ import annotations

import heapq
from itertools import count
from math import inf


# --------------------------------------------------------------------------
# Validación y reconstrucción de rutas
# --------------------------------------------------------------------------
def validar_pesos(grafo) -> None:
    """Lanza ``ValueError`` si alguna arista tiene peso negativo o no numérico.

    Dijkstra solo es correcto con pesos >= 0: cuando un nodo sale de la cola
    se asume que su distancia ya no puede mejorar, lo cual falla si existen
    aristas negativas.
    """
    for nodo, vecinos in grafo.items():
        for vecino, peso in vecinos.items():
            if not isinstance(peso, (int, float)) or peso != peso:  # NaN
                raise ValueError(f"Peso no numérico en la arista {nodo} -> {vecino}")
            if peso < 0:
                raise ValueError("Dijkstra no acepta pesos negativos "
                                 f"({nodo} -> {vecino} = {peso})")
            if vecino not in grafo:
                raise ValueError(f"La arista {nodo} -> {vecino} apunta a un nodo inexistente")


def _validar_nodos(grafo, *nodos) -> None:
    for nodo in nodos:
        if nodo not in grafo:
            raise ValueError(f"Estación no encontrada: {nodo}")


def reconstruir_ruta(previo: dict, origen, destino) -> list:
    """Sigue los predecesores desde el destino hasta el origen."""
    if destino not in previo:
        return []
    camino = []
    actual = destino
    while actual is not None:
        camino.append(actual)
        actual = previo[actual]
    camino.reverse()
    return camino if camino[0] == origen else []


# --------------------------------------------------------------------------
# Núcleos (devuelven todas las distancias y predecesores)
# --------------------------------------------------------------------------
def _nucleo_heap(grafo, origen, destino=None, pasos=None):
    """Dijkstra con montículo binario y "eliminación perezosa".

    En lugar de disminuir la prioridad de un nodo (decrease-key), se inserta
    una nueva entrada y las entradas viejas se descartan al salir de la cola.
    El contador ``orden`` desempata costos iguales para no comparar nodos.
    """
    distancia = {origen: 0.0}
    previo = {origen: None}
    visitados = set()
    orden = count()
    cola = [(0.0, next(orden), origen)]
    while cola:
        costo, _, actual = heapq.heappop(cola)          # O(log V)
        if actual in visitados:                         # entrada vieja
            continue
        visitados.add(actual)
        if pasos is not None:                           # registro para animaciones
            pasos.append((actual, costo))
        if actual == destino:                           # parada temprana
            break
        for vecino, peso in grafo[actual].items():      # relajación de aristas
            nuevo = costo + peso
            if nuevo < distancia.get(vecino, inf):
                distancia[vecino] = nuevo
                previo[vecino] = actual
                heapq.heappush(cola, (nuevo, next(orden), vecino))  # O(log V)
    return distancia, previo


def _nucleo_lineal(grafo, origen, destino=None, pasos=None):
    """Dijkstra clásico: búsqueda lineal del pendiente con menor distancia."""
    distancia = {n: inf for n in grafo}
    distancia[origen] = 0.0
    previo = {origen: None}
    pendientes = set(grafo)
    while pendientes:
        actual = min(pendientes, key=distancia.__getitem__)   # O(V)
        if distancia[actual] == inf:          # lo que queda es inalcanzable
            break
        pendientes.remove(actual)
        if pasos is not None:
            pasos.append((actual, distancia[actual]))
        if actual == destino:
            break
        for vecino, peso in grafo[actual].items():
            alternativa = distancia[actual] + peso
            if alternativa < distancia[vecino]:
                distancia[vecino] = alternativa
                previo[vecino] = actual
    return {n: d for n, d in distancia.items() if d != inf}, previo


_NUCLEOS = {"heap": _nucleo_heap, "basico": _nucleo_lineal}


# --------------------------------------------------------------------------
# API pública
# --------------------------------------------------------------------------
def _resolver(nucleo, grafo, origen, destino, validar, pasos=None):
    _validar_nodos(grafo, origen, destino)
    if validar:
        validar_pesos(grafo)
    distancia, previo = nucleo(grafo, origen, destino, pasos)
    if destino not in distancia:
        return inf, []
    return distancia[destino], reconstruir_ruta(previo, origen, destino)


def dijkstra(grafo, origen, destino, validar: bool = True, pasos=None):
    """Ruta de costo mínimo con cola de prioridad. O((V + E) log V).

    Devuelve ``(costo, ruta)``; si no hay camino devuelve ``(inf, [])``.
    Si se pasa una lista en ``pasos``, se le agrega ``(nodo, distancia)`` cada
    vez que un nodo queda "fijo" (sirve para animar el algoritmo).
    """
    return _resolver(_nucleo_heap, grafo, origen, destino, validar, pasos)


def dijkstra_basico(grafo, origen, destino, validar: bool = True, pasos=None):
    """Versión sin heap para comparar rendimiento. O(V² + E)."""
    return _resolver(_nucleo_lineal, grafo, origen, destino, validar, pasos)


def distancias_desde(grafo, origen, metodo: str = "heap", validar: bool = True):
    """Calcula el árbol completo de caminos mínimos desde ``origen``.

    Devuelve ``(distancias, previos)``. Se usa en el análisis de rendimiento,
    porque procesa todo el grafo (sin parada temprana) y así el tiempo depende
    solo de V y E, no de dónde esté el destino.
    """
    if metodo not in _NUCLEOS:
        raise ValueError(f"Método desconocido: {metodo!r}. Usa 'heap' o 'basico'.")
    _validar_nodos(grafo, origen)
    if validar:
        validar_pesos(grafo)
    return _NUCLEOS[metodo](grafo, origen)
