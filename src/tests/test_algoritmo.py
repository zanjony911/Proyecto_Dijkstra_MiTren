"""Pruebas de las dos implementaciones de Dijkstra."""
import random
import unittest
from math import inf
from pathlib import Path

from src.algoritmo import (dijkstra, dijkstra_basico, distancias_desde,
                           reconstruir_ruta, validar_pesos)
from src.utils import cargar_grafo

DATOS = Path(__file__).resolve().parents[2] / "data" / "raw"


def bellman_ford(grafo, origen):
    """Oráculo independiente (O(V·E)) para validar las distancias de Dijkstra."""
    dist = {n: inf for n in grafo}
    dist[origen] = 0
    for _ in range(len(grafo) - 1):
        cambio = False
        for a, vecinos in grafo.items():
            for b, p in vecinos.items():
                if dist[a] + p < dist[b]:
                    dist[b] = dist[a] + p
                    cambio = True
        if not cambio:
            break
    return {n: d for n, d in dist.items() if d != inf}


def grafo_aleatorio(rng, n, m, dirigido):
    g = {i: {} for i in range(n)}
    for _ in range(m):
        a, b, p = rng.randrange(n), rng.randrange(n), rng.randint(0, 20)
        if a != b:
            g[a][b] = p
            if not dirigido:
                g[b][a] = p
    return g


def costo_de_ruta(grafo, ruta):
    return sum(grafo[a][b] for a, b in zip(ruta, ruta[1:]))


class TestDijkstraCasosBasicos(unittest.TestCase):
    """Pruebas de la versión inicial (se conservan) y casos límite nuevos."""

    def setUp(self):
        self.g = {'A': {'B': 5, 'C': 1}, 'B': {'A': 5, 'C': 1}, 'C': {'A': 1, 'B': 1}, 'D': {}}

    def test_ruta_mas_corta(self):
        self.assertEqual(dijkstra(self.g, 'A', 'B'), (2.0, ['A', 'C', 'B']))

    def test_mismo_origen_destino(self):
        self.assertEqual(dijkstra(self.g, 'A', 'A'), (0, ['A']))
        self.assertEqual(dijkstra_basico(self.g, 'A', 'A'), (0, ['A']))

    def test_no_conectado(self):
        self.assertEqual(dijkstra(self.g, 'A', 'D'), (inf, []))
        self.assertEqual(dijkstra_basico(self.g, 'A', 'D'), (inf, []))

    def test_estacion_inexistente(self):
        for funcion in (dijkstra, dijkstra_basico):
            with self.assertRaises(ValueError):
                funcion(self.g, 'A', 'X')
            with self.assertRaises(ValueError):
                funcion(self.g, 'X', 'A')

    def test_peso_negativo(self):
        for funcion in (dijkstra, dijkstra_basico):
            with self.assertRaises(ValueError):
                funcion({'A': {'B': -1}, 'B': {}}, 'A', 'B')

    def test_peso_no_numerico_y_nodo_fantasma(self):
        with self.assertRaises(ValueError):
            validar_pesos({'A': {'B': 'tres'}, 'B': {}})
        with self.assertRaises(ValueError):
            validar_pesos({'A': {'Z': 1}})

    def test_ambas_versiones(self):
        self.assertEqual(dijkstra(self.g, 'A', 'B'), dijkstra_basico(self.g, 'A', 'B'))

    def test_grafo_dirigido(self):
        g = {'A': {'B': 1}, 'B': {'C': 1}, 'C': {}}
        self.assertEqual(dijkstra(g, 'A', 'C'), (2, ['A', 'B', 'C']))
        self.assertEqual(dijkstra(g, 'C', 'A'), (inf, []))

    def test_peso_cero(self):
        g = {'A': {'B': 0}, 'B': {'C': 0}, 'C': {}}
        self.assertEqual(dijkstra(g, 'A', 'C'), (0, ['A', 'B', 'C']))

    def test_nodos_tupla(self):
        g = {('X', 'L1'): {('Y', 'L1'): 2}, ('Y', 'L1'): {}}
        self.assertEqual(dijkstra(g, ('X', 'L1'), ('Y', 'L1'))[0], 2)

    def test_reconstruir_ruta_sin_camino(self):
        self.assertEqual(reconstruir_ruta({'A': None}, 'A', 'Z'), [])

    def test_metodo_desconocido(self):
        with self.assertRaises(ValueError):
            distancias_desde(self.g, 'A', metodo='magia')

    def test_red_mitren(self):
        g = cargar_grafo(DATOS / 'tramos_demo.csv')
        costo, ruta = dijkstra(g, 'Periférico Norte', 'Tetlán')
        self.assertEqual(ruta[0], 'Periférico Norte')
        self.assertEqual(ruta[-1], 'Tetlán')
        self.assertIn('Juárez', ruta)
        self.assertEqual(costo, 40)   # resultado reportado de la versión inicial


class TestValidacionAleatoria(unittest.TestCase):
    """Compara heap, básico y Bellman-Ford en cientos de grafos aleatorios."""

    def test_contra_bellman_ford(self):
        rng = random.Random(123)
        for caso in range(300):
            n = rng.randint(1, 30)
            g = grafo_aleatorio(rng, n, rng.randint(0, 3 * n), dirigido=caso % 2 == 0)
            origen = rng.randrange(n)
            esperado = bellman_ford(g, origen)
            d_heap, _ = distancias_desde(g, origen, 'heap')
            d_basico, _ = distancias_desde(g, origen, 'basico')
            self.assertEqual(d_heap, esperado, f"heap, caso {caso}")
            self.assertEqual(d_basico, esperado, f"básico, caso {caso}")

    def test_ruta_devuelta_es_valida(self):
        """El costo reportado coincide con la suma de las aristas de la ruta."""
        rng = random.Random(7)
        for _ in range(200):
            n = rng.randint(2, 25)
            g = grafo_aleatorio(rng, n, 3 * n, dirigido=False)
            a, b = rng.randrange(n), rng.randrange(n)
            for funcion in (dijkstra, dijkstra_basico):
                costo, ruta = funcion(g, a, b)
                if ruta:
                    self.assertEqual((ruta[0], ruta[-1]), (a, b))
                    self.assertEqual(costo_de_ruta(g, ruta), costo)
                else:
                    self.assertEqual(costo, inf)

    def test_contra_networkx(self):
        """Validación externa (NetworkX solo como referencia, no como implementación)."""
        try:
            import networkx as nx
        except ImportError:
            self.skipTest("networkx no instalado")
        rng = random.Random(99)
        for _ in range(50):
            n = rng.randint(2, 40)
            g = grafo_aleatorio(rng, n, 4 * n, dirigido=True)
            G = nx.DiGraph()
            G.add_nodes_from(g)
            G.add_weighted_edges_from((a, b, p) for a, v in g.items() for b, p in v.items())
            esperado = nx.single_source_dijkstra_path_length(G, 0)
            self.assertEqual(distancias_desde(g, 0)[0], esperado)


if __name__ == '__main__':
    unittest.main()
