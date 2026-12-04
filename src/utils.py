"""Carga, validación y manejo de los datos de la red.

Responsabilidades de este módulo:
- Leer los archivos CSV de tramos y de conexiones de transbordo.
- Validar que los datos sean coherentes (columnas, pesos no negativos, etc.).
- Normalizar nombres de estaciones para que el usuario pueda escribir
  "periferico norte" en lugar de "Periférico Norte".

Los pesos de los tramos son minutos SIMULADOS (ver README).
"""
from __future__ import annotations

import csv
import difflib
import unicodedata
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

COLUMNAS_TRAMOS = {"origen", "destino", "linea"}

# Nombre legible de cada línea (tren ligero Mi Tren y BRT Mi Macro)
NOMBRES_LINEA = {"L1": "Línea 1", "L2": "Línea 2", "L3": "Línea 3", "L4": "Línea 4",
                 "MC": "Mi Macro Calzada", "MP": "Mi Macro Periférico"}


def nombre_linea(codigo: str) -> str:
    return NOMBRES_LINEA.get(codigo, codigo)
COLUMNAS_TRANSBORDOS = {"estacion_a", "linea_a", "estacion_b", "linea_b",
                        "minutos_caminata_simulados"}


@dataclass(frozen=True)
class Tramo:
    """Conexión directa entre dos estaciones consecutivas de una misma línea."""
    origen: str
    destino: str
    minutos: float
    linea: str


@dataclass(frozen=True)
class Transbordo:
    """Conexión para cambiar de línea (misma estación o pasillo peatonal)."""
    estacion_a: str
    linea_a: str
    estacion_b: str
    linea_b: str
    minutos_caminata: float


# --------------------------------------------------------------------------
# Utilidades de texto
# --------------------------------------------------------------------------
def normalizar_nombre(texto: str) -> str:
    """Quita acentos, mayúsculas y espacios repetidos.

    >>> normalizar_nombre("  Periférico   NORTE ")
    'periferico norte'
    """
    sin_acentos = unicodedata.normalize("NFKD", texto)
    sin_acentos = "".join(c for c in sin_acentos if not unicodedata.combining(c))
    return " ".join(sin_acentos.casefold().split())


def buscar_estacion(nombre: str, estaciones) -> str:
    """Devuelve el nombre oficial de la estación que coincide con ``nombre``.

    La comparación ignora acentos y mayúsculas. Si no hay coincidencia exacta
    se lanza ``ValueError`` con sugerencias parecidas.
    """
    if not isinstance(nombre, str) or not nombre.strip():
        raise ValueError("Debes escribir el nombre de una estación")
    indice = {normalizar_nombre(e): e for e in estaciones}
    clave = normalizar_nombre(nombre)
    if clave in indice:
        return indice[clave]
    parecidas = difflib.get_close_matches(clave, list(indice), n=3, cutoff=0.6)
    mensaje = f"Estación no encontrada: {nombre!r}"
    if parecidas:
        mensaje += ". ¿Quisiste decir: " + ", ".join(indice[p] for p in parecidas) + "?"
    raise ValueError(mensaje)


def _leer_peso(valor, fila: int) -> float:
    try:
        peso = float(valor)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Peso inválido en fila {fila}: {valor!r}") from exc
    if not isfinite(peso) or peso < 0:
        raise ValueError(f"Peso inválido en fila {fila}: debe ser finito y no negativo")
    return peso


# --------------------------------------------------------------------------
# Lectura de archivos
# --------------------------------------------------------------------------
def cargar_tramos(ruta, columna_peso: str = "minutos_simulados") -> list[Tramo]:
    """Lee el CSV de tramos y devuelve una lista de :class:`Tramo` validados.

    ``columna_peso`` permite usar en el futuro otra columna, por ejemplo
    ``minutos_medidos``, sin cambiar el código.
    """
    tramos: list[Tramo] = []
    vistos = set()
    with Path(ruta).open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        columnas = set(lector.fieldnames or [])
        faltan = (COLUMNAS_TRAMOS | {columna_peso}) - columnas
        if faltan:
            raise ValueError(f"Faltan columnas obligatorias del CSV: {sorted(faltan)}")
        for n, fila in enumerate(lector, start=2):
            a = (fila["origen"] or "").strip()
            b = (fila["destino"] or "").strip()
            linea = (fila["linea"] or "").strip()
            if not a or not b or not linea:
                raise ValueError(f"Tramo inválido en fila {n}: faltan datos")
            if a == b:
                raise ValueError(f"Tramo inválido en fila {n}: origen y destino iguales")
            clave = (frozenset((a, b)), linea)
            if clave in vistos:
                raise ValueError(f"Tramo duplicado en fila {n}: {a} – {b} ({linea})")
            vistos.add(clave)
            tramos.append(Tramo(a, b, _leer_peso(fila[columna_peso], n), linea))
    if not tramos:
        raise ValueError("El archivo de tramos está vacío")
    return tramos


def cargar_transbordos(ruta) -> list[Transbordo]:
    """Lee el CSV de conexiones de transbordo."""
    transbordos: list[Transbordo] = []
    with Path(ruta).open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        faltan = COLUMNAS_TRANSBORDOS - set(lector.fieldnames or [])
        if faltan:
            raise ValueError(f"Faltan columnas obligatorias del CSV: {sorted(faltan)}")
        for n, fila in enumerate(lector, start=2):
            datos = [(fila[c] or "").strip() for c in ("estacion_a", "linea_a", "estacion_b", "linea_b")]
            if not all(datos):
                raise ValueError(f"Transbordo inválido en fila {n}: faltan datos")
            if datos[1] == datos[3]:
                raise ValueError(f"Transbordo inválido en fila {n}: debe unir líneas distintas")
            transbordos.append(Transbordo(*datos, _leer_peso(fila["minutos_caminata_simulados"], n)))
    return transbordos


def cargar_grafo(ruta, ruta_transbordos=None, columna_peso: str = "minutos_simulados") -> dict:
    """Modelo SIMPLE: un nodo por estación (función de la versión inicial).

    Las estaciones que comparten nombre en varias líneas son un único nodo,
    así que cambiar de línea ahí cuesta 0 minutos. Si se indica
    ``ruta_transbordos``, las conexiones peatonales entre estaciones de
    distinto nombre se agregan como aristas con su tiempo de caminata.

    Devuelve una lista de adyacencia: ``{estacion: {vecino: minutos}}``.
    """
    grafo: dict[str, dict[str, float]] = {}

    def agregar(a, b, peso):
        for x, y in ((a, b), (b, a)):
            vecinos = grafo.setdefault(x, {})
            vecinos[y] = min(peso, vecinos.get(y, float("inf")))

    for t in cargar_tramos(ruta, columna_peso):
        agregar(t.origen, t.destino, t.minutos)
    if ruta_transbordos is not None:
        for c in cargar_transbordos(ruta_transbordos):
            if c.estacion_a != c.estacion_b:
                agregar(c.estacion_a, c.estacion_b, c.minutos_caminata)
    return grafo


def estaciones_por_linea(tramos) -> dict[str, list[str]]:
    """Devuelve, por línea, las estaciones en el orden en que aparecen en el CSV."""
    resultado: dict[str, list[str]] = {}
    for t in tramos:
        lista = resultado.setdefault(t.linea, [])
        for estacion in (t.origen, t.destino):
            if estacion not in lista:
                lista.append(estacion)
    return resultado
