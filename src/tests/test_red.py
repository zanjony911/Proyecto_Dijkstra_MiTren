"""Pruebas del modelo de Mi Tren con transbordos (estación-línea)."""
import unittest
from math import inf

from src.algoritmo import dijkstra
from src.red import RedMiTren, formatear_resultado
from src.rendimiento import contar_aristas, grafo_denso, grafo_disperso, pendiente_loglog


class TestRedMiTren(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.red = RedMiTren()

    def test_estaciones_de_transbordo(self):
        self.assertEqual(self.red.lineas_de_estacion["Juárez"], ["L1", "L2"])
        self.assertEqual(self.red.lineas_de_estacion["Ávila Camacho"], ["L1", "L3"])
        self.assertEqual(self.red.lineas_de_estacion["San Juan de Dios"], ["L2", "MC"])
        self.assertEqual(self.red.lineas_de_estacion["Periférico Norte"], ["L1", "MP"])
        self.assertEqual(self.red.estaciones_transbordo,
                         {"Juárez", "Ávila Camacho", "Plaza Universidad", "Guadalajara Centro",
                          "San Juan de Dios", "Bicentenario", "Independencia", "Fray Angélico",
                          "Las Juntas", "Independencia Norte", "Periférico Norte",
                          "Periférico Belenes", "Periférico Sur"})

    def test_toda_estacion_compartida_tiene_transbordo(self):
        pares = {(c.estacion_a, frozenset((c.linea_a, c.linea_b))) for c in self.red.transbordos}
        for estacion, lineas in self.red.lineas_de_estacion.items():
            if len(lineas) > 1:
                self.assertIn((estacion, frozenset(lineas)), pares)

    def test_red_conexa(self):
        """Con Mi Macro, desde cualquier estación se llega a todas las demás."""
        g = self.red.grafo_simple()
        for destino in g:
            self.assertNotEqual(dijkstra(g, "Auditorio", destino)[0], inf, destino)

    def test_tamano_de_la_red(self):
        self.assertEqual({k: len(v) for k, v in self.red.lineas.items()},
                         {"L1": 20, "L2": 10, "L3": 18, "L4": 8, "MC": 27, "MP": 42})
        self.assertEqual(len(self.red.estaciones), 118)

    def test_linea_4_conectada_por_mi_macro(self):
        self.assertEqual(len(self.red.lineas["L4"]), 8)
        r = self.red.calcular_ruta("Tlajomulco Centro", "Las Juntas")
        self.assertEqual((r.costo_total, r.lineas_usadas, r.transbordos), (35, ["L4"], []))
        r = self.red.calcular_ruta("Tetlán", "Las Juntas")
        self.assertEqual(r.lineas_usadas, ["L2", "MC", "L4"])
        self.assertEqual(r.transbordos[-1][:3], ("Fray Angélico", "MC", "Las Juntas"))

    def test_estacion_cerrada_obliga_a_rodear(self):
        normal = self.red.calcular_ruta("Periférico Norte", "Tetlán")
        cerrada = self.red.calcular_ruta("Periférico Norte", "Tetlán", cerradas=["juarez"])
        self.assertNotIn("Juárez", cerrada.estaciones)
        self.assertEqual(cerrada.lineas_usadas, ["L1", "L3", "L2"])
        self.assertGreater(cerrada.costo_total, normal.costo_total)

    def test_estacion_cerrada_parte_la_red(self):
        r = self.red.calcular_ruta("Las Juntas", "Tlajomulco Centro", cerradas=["Concepción del Valle"])
        self.assertFalse(r.existe)
        self.assertIn("No existe una ruta", formatear_resultado(r))

    def test_mi_macro_da_rodeo(self):
        """Si cierra Mexicaltzingo, se rodea por Mi Macro Periférico."""
        r = self.red.calcular_ruta("Auditorio", "Periférico Sur", cerradas=["Mexicaltzingo"])
        self.assertTrue(r.existe)
        self.assertIn("MP", r.lineas_usadas)

    def test_no_se_puede_cerrar_origen(self):
        with self.assertRaises(ValueError):
            self.red.calcular_ruta("Juárez", "Tetlán", cerradas=["Juárez"])

    def test_estaciones_criticas(self):
        ranking = self.red.estaciones_criticas()
        self.assertEqual(len(ranking), len(self.red.estaciones))
        self.assertEqual(ranking[0]["estacion"], "Bicentenario")      # único enlace hacia la L4
        juarez = next(r for r in ranking if r["estacion"] == "Juárez")
        self.assertEqual(juarez["pares_desconectados"], 0)              # hay rodeo por Mi Macro
        self.assertGreater(juarez["viajes_con_rodeo"], 0)
        # cerrar una terminal no desconecta a nadie más
        terminal = next(r for r in ranking if r["estacion"] == "Tetlán")
        self.assertEqual(terminal["pares_desconectados"], 0)

    def test_pasos_de_dijkstra(self):
        g = self.red.grafo_simple()
        pasos = []
        costo, _ = dijkstra(g, "Juárez", "Tetlán", pasos=pasos)
        distancias = [d for _, d in pasos]
        self.assertEqual(pasos[0], ("Juárez", 0.0))
        self.assertEqual(pasos[-1], ("Tetlán", costo))
        self.assertEqual(distancias, sorted(distancias))   # se fijan en orden creciente

    def test_ejemplo_reportado_sin_penalizacion(self):
        r = self.red.calcular_ruta("Periférico Norte", "Tetlán", penalizacion=0)
        self.assertEqual(r.costo_total, 40)
        self.assertEqual(r.lineas_usadas, ["L1", "L2"])
        self.assertEqual(r.transbordos[0][0], "Juárez")

    def test_penalizacion_se_suma(self):
        r = self.red.calcular_ruta("Periférico Norte", "Tetlán", penalizacion=3)
        self.assertEqual(r.costo_total, 43)
        self.assertEqual(r.minutos_en_tren + r.minutos_transbordo, r.costo_total)

    def test_penalizacion_cambia_la_ruta(self):
        """Con transbordos gratis conviene ir por L1 (2 cambios); si cuestan, por la caminata L3–L2."""
        gratis = self.red.calcular_ruta("Arcos de Zapopan", "Tetlán", penalizacion=0)
        cara = self.red.calcular_ruta("Arcos de Zapopan", "Tetlán", penalizacion=3)
        self.assertEqual(gratis.lineas_usadas, ["L3", "L1", "L2"])
        self.assertEqual(gratis.costo_total, 45)
        self.assertEqual(cara.lineas_usadas, ["L3", "L2"])
        self.assertEqual(cara.costo_total, 49)

    def test_modelo_linea_igual_a_simple_sin_penalizacion(self):
        """Con penalización 0 ambos modelos deben dar el mismo costo para todo par."""
        simple = self.red.grafo_simple()
        estaciones = self.red.estaciones
        for o in estaciones[::5]:
            for d in estaciones:
                esperado = dijkstra(simple, o, d)[0]
                self.assertEqual(self.red.calcular_ruta(o, d, penalizacion=0).costo_total, esperado)

    def test_heap_y_basico_coinciden_en_toda_la_red(self):
        for o in self.red.estaciones[::3]:
            for d in self.red.estaciones[::2]:
                a = self.red.calcular_ruta(o, d, metodo="heap").costo_total
                b = self.red.calcular_ruta(o, d, metodo="basico").costo_total
                self.assertEqual(a, b)

    def test_mismo_origen_destino(self):
        r = self.red.calcular_ruta("Juárez", "juarez")
        self.assertEqual(r.costo_total, 0)
        self.assertEqual(r.transbordos, [])
        self.assertIn("misma estación", formatear_resultado(r))

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            self.red.calcular_ruta("Narnia", "Tetlán")
        with self.assertRaises(ValueError):
            self.red.calcular_ruta("Tetlán", "Juárez", penalizacion=-1)
        with self.assertRaises(ValueError):
            self.red.calcular_ruta("Tetlán", "Juárez", metodo="otro")

    def test_ruta_sin_saltos_invalidos(self):
        """Cada paso de la ruta es un tramo real o un transbordo declarado."""
        r = self.red.calcular_ruta("Central de Autobuses", "Auditorio")
        g = self.red.grafo_por_linea()
        for a, b in zip(r.nodos, r.nodos[1:]):
            self.assertIn(b, g[a])


class TestRendimientoUtilidades(unittest.TestCase):
    def test_generadores(self):
        g = grafo_disperso(100, semilla=1)
        self.assertEqual(len(g), 100)
        self.assertGreaterEqual(contar_aristas(g), 99)
        self.assertEqual(grafo_disperso(100, semilla=1), g)   # reproducible
        self.assertGreater(contar_aristas(grafo_denso(60)), 600)
        with self.assertRaises(ValueError):
            grafo_disperso(1)

    def test_pendiente(self):
        filas = [{"n": n, "metodo": "x", "mediana_ms": n ** 2} for n in (10, 100, 1000)]
        self.assertAlmostEqual(pendiente_loglog(filas, "x"), 2.0)


if __name__ == "__main__":
    unittest.main()
