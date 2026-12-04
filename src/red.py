"""Modelo de la red de Mi Tren y cálculo de rutas con transbordos.

Se usan dos modelos de grafo sobre los mismos datos:

1. Modelo simple (``grafo_simple``): un nodo por estación. Cambiar de línea en
   Juárez o en Ávila Camacho cuesta 0 minutos. Es fácil de dibujar y explicar.

2. Modelo estación-línea (``grafo_por_linea``): cada nodo es una pareja
   ``(estación, línea)``. Así Juárez se divide en ("Juárez", "L1") y
   ("Juárez", "L2"), unidos por una arista que vale la *penalización por
   transbordo*. De esta forma el algoritmo "sabe" en qué línea va el usuario y
   puede cobrar cada cambio de línea.

Para no tener que elegir de antemano en qué línea empieza o termina el viaje
se agregan dos nodos virtuales dirigidos: INICIO -> (origen, cualquier línea)
y (destino, cualquier línea) -> FIN, ambos con costo 0. Como las aristas son
dirigidas, nadie puede "atravesar" INICIO o FIN para transbordar gratis.

El algoritmo de Dijkstra es exactamente el mismo en los dos modelos; solo
cambia la forma de construir el grafo.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import inf
from pathlib import Path

from .algoritmo import dijkstra, dijkstra_basico
from .utils import (buscar_estacion, cargar_transbordos, cargar_tramos,
                    estaciones_por_linea, nombre_linea)

DIRECTORIO_DATOS = Path(__file__).resolve().parent.parent / "data" / "raw"
ARCHIVO_TRAMOS = DIRECTORIO_DATOS / "tramos_demo.csv"
ARCHIVO_TRANSBORDOS = DIRECTORIO_DATOS / "conexiones_transbordo.csv"

PENALIZACION_TRANSBORDO_DEFECTO = 3.0   # minutos SIMULADOS por cambio de línea

INICIO = ("__INICIO__", "")
FIN = ("__FIN__", "")

_METODOS = {"heap": dijkstra, "basico": dijkstra_basico}


@dataclass
class Segmento:
    """Parte de la ruta recorrida sin cambiar de línea."""
    linea: str
    estaciones: list[str]
    minutos: float

    @property
    def paradas(self) -> int:
        return len(self.estaciones) - 1


@dataclass
class ResultadoRuta:
    origen: str
    destino: str
    costo_total: float
    nodos: list = field(default_factory=list)          # [(estación, línea), ...]
    segmentos: list[Segmento] = field(default_factory=list)
    transbordos: list[tuple[str, str, str, str]] = field(default_factory=list)
    minutos_en_tren: float = 0.0
    minutos_transbordo: float = 0.0
    penalizacion: float = 0.0

    @property
    def existe(self) -> bool:
        return self.costo_total != inf

    @property
    def estaciones(self) -> list[str]:
        """Secuencia de estaciones (sin repetir la estación del transbordo)."""
        salida: list[str] = []
        for estacion, _ in self.nodos:
            if not salida or salida[-1] != estacion:
                salida.append(estacion)
        return salida

    @property
    def lineas_usadas(self) -> list[str]:
        return [s.linea for s in self.segmentos]


class RedMiTren:
    """Datos de la red y operaciones de consulta."""

    def __init__(self, archivo_tramos=ARCHIVO_TRAMOS, archivo_transbordos=ARCHIVO_TRANSBORDOS,
                 columna_peso: str = "minutos_simulados"):
        self.tramos = cargar_tramos(archivo_tramos, columna_peso)
        self.transbordos = cargar_transbordos(archivo_transbordos) if archivo_transbordos else []
        self.lineas = estaciones_por_linea(self.tramos)
        self.lineas_de_estacion: dict[str, list[str]] = {}
        for linea, estaciones in self.lineas.items():
            for e in estaciones:
                self.lineas_de_estacion.setdefault(e, []).append(linea)
        self._validar_transbordos()

    # ------------------------------------------------------------------
    def _validar_transbordos(self):
        for c in self.transbordos:
            for est, lin in ((c.estacion_a, c.linea_a), (c.estacion_b, c.linea_b)):
                if lin not in self.lineas_de_estacion.get(est, []):
                    raise ValueError(f"Transbordo inválido: {est} no pertenece a {lin}")

    @property
    def estaciones(self) -> list[str]:
        return sorted(self.lineas_de_estacion, key=str.casefold)

    @property
    def estaciones_transbordo(self) -> set[str]:
        resultado = {e for e, ls in self.lineas_de_estacion.items() if len(ls) > 1}
        for c in self.transbordos:
            resultado.update((c.estacion_a, c.estacion_b))
        return resultado

    def buscar(self, nombre: str) -> str:
        return buscar_estacion(nombre, self.lineas_de_estacion)

    # ------------------------------------------------------------------
    # Construcción de grafos
    # ------------------------------------------------------------------
    def grafo_simple(self, incluir_caminatas: bool = True) -> dict:
        """Un nodo por estación; transbordos en la misma estación gratis."""
        grafo: dict[str, dict[str, float]] = {e: {} for e in self.lineas_de_estacion}

        def agregar(a, b, peso):
            grafo[a][b] = min(peso, grafo[a].get(b, inf))
            grafo[b][a] = min(peso, grafo[b].get(a, inf))

        for t in self.tramos:
            agregar(t.origen, t.destino, t.minutos)
        if incluir_caminatas:
            for c in self.transbordos:
                if c.estacion_a != c.estacion_b:
                    agregar(c.estacion_a, c.estacion_b, c.minutos_caminata)
        return grafo

    def grafo_por_linea(self, penalizacion: float = PENALIZACION_TRANSBORDO_DEFECTO) -> dict:
        """Nodos (estación, línea); cada transbordo cuesta caminata + penalización."""
        if penalizacion < 0:
            raise ValueError("La penalización por transbordo no puede ser negativa")
        grafo: dict[tuple, dict[tuple, float]] = {}
        for estacion, lineas in self.lineas_de_estacion.items():
            for linea in lineas:
                grafo[(estacion, linea)] = {}
        for t in self.tramos:
            a, b = (t.origen, t.linea), (t.destino, t.linea)
            grafo[a][b] = min(t.minutos, grafo[a].get(b, inf))
            grafo[b][a] = min(t.minutos, grafo[b].get(a, inf))
        for c in self.transbordos:
            a, b = (c.estacion_a, c.linea_a), (c.estacion_b, c.linea_b)
            costo = c.minutos_caminata + penalizacion
            grafo[a][b] = min(costo, grafo[a].get(b, inf))
            grafo[b][a] = min(costo, grafo[b].get(a, inf))
        return grafo

    def exportar_grafo_por_linea(self, ruta, penalizacion: float = PENALIZACION_TRANSBORDO_DEFECTO) -> Path:
        """Guarda el grafo estación-línea como lista de aristas dirigidas (CSV)."""
        import csv
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        grafo = self.grafo_por_linea(penalizacion)
        with ruta.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["estacion_origen", "linea_origen", "estacion_destino", "linea_destino",
                        "minutos_simulados", "tipo"])
            for (ea, la), vecinos in grafo.items():
                for (eb, lb), peso in vecinos.items():
                    w.writerow([ea, la, eb, lb, f"{peso:g}", "tramo" if la == lb else "transbordo"])
        return ruta

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def calcular_ruta(self, origen: str, destino: str,
                      penalizacion: float = PENALIZACION_TRANSBORDO_DEFECTO,
                      metodo: str = "heap", cerradas=()) -> ResultadoRuta:
        """Ruta de menor tiempo (simulado) usando el modelo estación-línea.

        ``cerradas``: estaciones fuera de servicio (por obras, eventos, etc.).
        Se eliminan del grafo antes de ejecutar Dijkstra.
        """
        if metodo not in _METODOS:
            raise ValueError(f"Método desconocido: {metodo!r}")
        origen, destino = self.buscar(origen), self.buscar(destino)
        cerradas = {self.buscar(e) for e in cerradas}
        if origen in cerradas or destino in cerradas:
            raise ValueError("El origen o el destino está cerrado")
        grafo = self.grafo_por_linea(penalizacion)
        if cerradas:
            grafo = _quitar_estaciones(grafo, cerradas)
        grafo[INICIO] = {(origen, l): 0.0 for l in self.lineas_de_estacion[origen]}
        grafo[FIN] = {}
        for l in self.lineas_de_estacion[destino]:
            grafo[(destino, l)][FIN] = 0.0

        costo, camino = _METODOS[metodo](grafo, INICIO, FIN)
        resultado = ResultadoRuta(origen, destino, costo, penalizacion=penalizacion)
        if not camino:
            return resultado
        nodos = camino[1:-1]                      # quitar INICIO y FIN
        resultado.nodos = nodos
        resultado.costo_total = costo
        self._resumir(resultado, grafo)
        return resultado

    def estaciones_criticas(self, penalizacion: float = PENALIZACION_TRANSBORDO_DEFECTO):
        """¿Qué pasa si cierra cada estación? Devuelve un ranking.

        Para cada estación E se cierra E y se recalculan los tiempos entre todos
        los pares de estaciones restantes que antes estaban conectados. Se mide:
        - ``pares_desconectados``: viajes que se vuelven imposibles.
        - ``minutos_extra``: suma de minutos adicionales en los viajes que
          siguen siendo posibles (rodeos).
        - ``viajes_con_rodeo`` y ``rodeo_promedio``: cuántos viajes se alargan y
          cuántos minutos en promedio.
        Se ordena primero por pares desconectados y luego por minutos extra.
        Usa Dijkstra completo desde cada estación: V ejecuciones por cierre.
        """
        from .algoritmo import distancias_desde
        base_grafo = self.grafo_por_linea(penalizacion)
        estaciones = self.estaciones

        def tiempos(grafo, cerradas=frozenset()):
            resultado = {}
            for o in estaciones:
                if o in cerradas:
                    continue
                g = dict(grafo)
                g[INICIO] = {(o, l): 0.0 for l in self.lineas_de_estacion[o]}
                dist, _ = distancias_desde(g, INICIO, validar=False)
                mejor: dict[str, float] = {}
                for (est, _lin), d in dist.items():
                    if est not in cerradas and est != INICIO[0]:
                        mejor[est] = min(d, mejor.get(est, inf))
                resultado[o] = mejor
            return resultado

        base = tiempos(base_grafo)
        ranking = []
        for e in estaciones:
            nuevo = tiempos(_quitar_estaciones(base_grafo, {e}), frozenset({e}))
            desconectados, extra, con_rodeo = 0, 0.0, 0
            for o, destinos in base.items():
                if o == e:
                    continue
                for d, t in destinos.items():
                    if d in (o, e):
                        continue
                    t2 = nuevo[o].get(d, inf)
                    if t2 == inf:
                        desconectados += 1
                    else:
                        extra += t2 - t
                        con_rodeo += t2 > t
            ranking.append({"estacion": e, "lineas": "/".join(self.lineas_de_estacion[e]),
                            "pares_desconectados": desconectados, "minutos_extra": round(extra, 1),
                            "viajes_con_rodeo": con_rodeo,
                            "rodeo_promedio": round(extra / con_rodeo, 1) if con_rodeo else 0.0})
        ranking.sort(key=lambda r: (-r["pares_desconectados"], -r["minutos_extra"], r["estacion"]))
        return ranking

    def _resumir(self, r: ResultadoRuta, grafo) -> None:
        """Agrupa la ruta en segmentos por línea y separa minutos de transbordo."""
        actual = Segmento(r.nodos[0][1], [r.nodos[0][0]], 0.0)
        for previo, siguiente in zip(r.nodos, r.nodos[1:]):
            peso = grafo[previo][siguiente]
            if previo[1] == siguiente[1]:                 # sigue en la misma línea
                actual.estaciones.append(siguiente[0])
                actual.minutos += peso
                r.minutos_en_tren += peso
            else:                                          # cambio de línea
                r.segmentos.append(actual)
                r.transbordos.append((previo[0], previo[1], siguiente[0], siguiente[1]))
                r.minutos_transbordo += peso
                actual = Segmento(siguiente[1], [siguiente[0]], 0.0)
        r.segmentos.append(actual)
        # Si origen == destino queda un segmento vacío de 0 paradas: se conserva
        # para que la salida muestre la estación.


def _quitar_estaciones(grafo, cerradas) -> dict:
    """Copia del grafo estación-línea sin los nodos de las estaciones cerradas."""
    return {n: {v: p for v, p in vecinos.items() if v[0] not in cerradas}
            for n, vecinos in grafo.items() if n[0] not in cerradas}


def formatear_resultado(r: ResultadoRuta) -> str:
    """Texto listo para imprimir en consola."""
    if not r.existe:
        return (f"No existe una ruta entre {r.origen} y {r.destino}: "
                "las estaciones cerradas dejaron la red partida en dos.")
    if r.origen == r.destino:
        return f"El origen y el destino son la misma estación ({r.origen}). Costo: 0 minutos."
    lineas = [f"Ruta de {r.origen} a {r.destino}", ""]
    for i, s in enumerate(r.segmentos):
        lineas.append(f"[{nombre_linea(s.linea)}] {s.paradas} parada(s), {s.minutos:g} min")
        lineas.append("   " + " → ".join(s.estaciones))
        if i < len(r.transbordos):
            ea, la, eb, lb = r.transbordos[i]
            lugar = ea if ea == eb else f"{ea} → {eb} (caminando)"
            lineas.append(f"   ⇄ Transbordo en {lugar}: {nombre_linea(la)} → {nombre_linea(lb)}")
    lineas += [
        "",
        f"Estaciones recorridas : {len(r.estaciones)}",
        f"Líneas utilizadas     : {', '.join(nombre_linea(l) for l in r.lineas_usadas)}",
        f"Tiempo a bordo        : {r.minutos_en_tren:g} min",
        f"Transbordos           : {len(r.transbordos)} "
        f"({r.minutos_transbordo:g} min, penalización {r.penalizacion:g} min c/u + caminata)",
        f"COSTO TOTAL           : {r.costo_total:g} minutos",
        "",
        "Nota: tiempos SIMULADOS con fines académicos; no son datos oficiales de SITEUR.",
        "No se consideran frecuencias, horarios ni tiempos de espera en andén o parada.",
    ]
    return "\n".join(lineas)
