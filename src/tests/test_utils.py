"""Pruebas de lectura, validación y normalización de datos."""
import tempfile
import unittest
from pathlib import Path

from src.utils import (buscar_estacion, cargar_grafo, cargar_transbordos,
                       cargar_tramos, estaciones_por_linea, normalizar_nombre)

DATOS = Path(__file__).resolve().parents[2] / "data" / "raw"
CABECERA = "origen,destino,minutos_simulados,linea\n"


class TestUtils(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def csv(self, contenido, nombre="t.csv"):
        ruta = Path(self.tmp.name) / nombre
        ruta.write_text(contenido, encoding="utf-8")
        return ruta

    # --- normalización y búsqueda ---------------------------------------
    def test_normalizar(self):
        self.assertEqual(normalizar_nombre("  Periférico   NORTE "), "periferico norte")
        self.assertEqual(normalizar_nombre("Ávila Camacho"), "avila camacho")

    def test_buscar_sin_acentos(self):
        estaciones = ["Ávila Camacho", "Tetlán"]
        self.assertEqual(buscar_estacion("avila camacho", estaciones), "Ávila Camacho")
        self.assertEqual(buscar_estacion("TETLAN", estaciones), "Tetlán")

    def test_buscar_sugerencias(self):
        with self.assertRaises(ValueError) as ctx:
            buscar_estacion("Tetlam", ["Tetlán", "Juárez"])
        self.assertIn("Tetlán", str(ctx.exception))

    def test_buscar_vacio(self):
        for valor in ("", "   ", None):
            with self.assertRaises(ValueError):
                buscar_estacion(valor, ["Tetlán"])

    # --- lectura de tramos ---------------------------------------------------
    def test_csv_correcto(self):
        tramos = cargar_tramos(self.csv(CABECERA + "A,B,2,L1\nB,C,3.5,L1\n"))
        self.assertEqual(len(tramos), 2)
        self.assertEqual(tramos[1].minutos, 3.5)

    def test_faltan_columnas(self):
        with self.assertRaises(ValueError):
            cargar_tramos(self.csv("origen,destino\nA,B\n"))

    def test_peso_negativo_o_texto(self):
        for fila in ("A,B,-1,L1\n", "A,B,abc,L1\n", "A,B,,L1\n", "A,B,inf,L1\n"):
            with self.assertRaises(ValueError, msg=fila):
                cargar_tramos(self.csv(CABECERA + fila))

    def test_autolazo_y_campos_vacios(self):
        for fila in ("A,A,2,L1\n", ",B,2,L1\n", "A,B,2,\n"):
            with self.assertRaises(ValueError, msg=fila):
                cargar_tramos(self.csv(CABECERA + fila))

    def test_duplicado(self):
        with self.assertRaises(ValueError):
            cargar_tramos(self.csv(CABECERA + "A,B,2,L1\nB,A,3,L1\n"))

    def test_archivo_vacio_o_inexistente(self):
        with self.assertRaises(ValueError):
            cargar_tramos(self.csv(CABECERA))
        with self.assertRaises(OSError):
            cargar_tramos(Path(self.tmp.name) / "no_existe.csv")

    def test_columna_peso_alternativa(self):
        ruta = self.csv("origen,destino,minutos_medidos,linea\nA,B,4,L1\n")
        self.assertEqual(cargar_tramos(ruta, "minutos_medidos")[0].minutos, 4)

    def test_grafo_bidireccional(self):
        g = cargar_grafo(self.csv(CABECERA + "A,B,2,L1\n"))
        self.assertEqual(g, {"A": {"B": 2}, "B": {"A": 2}})

    def test_estaciones_por_linea(self):
        tramos = cargar_tramos(self.csv(CABECERA + "A,B,1,L1\nB,C,1,L1\nB,X,1,L2\n"))
        self.assertEqual(estaciones_por_linea(tramos), {"L1": ["A", "B", "C"], "L2": ["B", "X"]})

    # --- transbordos ----------------------------------------------------------
    def test_transbordo_misma_linea_invalido(self):
        ruta = self.csv("estacion_a,linea_a,estacion_b,linea_b,minutos_caminata_simulados\n"
                        "A,L1,B,L1,2\n", "c.csv")
        with self.assertRaises(ValueError):
            cargar_transbordos(ruta)

    # --- datos reales del proyecto ----------------------------------------
    def test_dataset_mitren(self):
        tramos = cargar_tramos(DATOS / "tramos_demo.csv")
        lineas = estaciones_por_linea(tramos)
        self.assertEqual(len(tramos), 119)
        self.assertEqual({k: len(v) for k, v in lineas.items()},
                         {"L1": 20, "L2": 10, "L3": 18, "L4": 8, "MC": 27, "MP": 42})
        self.assertEqual(len(cargar_grafo(DATOS / "tramos_demo.csv")), 118)
        self.assertEqual(len(cargar_transbordos(DATOS / "conexiones_transbordo.csv")), 10)


if __name__ == "__main__":
    unittest.main()
