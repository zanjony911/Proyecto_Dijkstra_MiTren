"""Punto de entrada: sistema de rutas de Mi Tren Guadalajara con Dijkstra.

Uso interactivo:
    python main.py

Uso directo (útil para la exposición):
    python main.py --origen "Periférico Norte" --destino "Tetlán"
    python main.py --origen "arcos de zapopan" --destino tetlan --penalizacion 0
    python main.py --origen Auditorio --destino CUCEI --grafica ruta.png
    python main.py --benchmark
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.red import PENALIZACION_TRANSBORDO_DEFECTO, RedMiTren, formatear_resultado

RAIZ = Path(__file__).resolve().parent
AVISO = ("Los minutos son SIMULADOS (no son tiempos oficiales de SITEUR); "
         "el programa es un prototipo académico.")


# --------------------------------------------------------------------------
# Entrada del usuario
# --------------------------------------------------------------------------
def pedir_estacion(red: RedMiTren, mensaje: str) -> str | None:
    """Acepta número de la lista o nombre (sin importar acentos/mayúsculas).

    Devuelve ``None`` si el usuario escribe vacío (cancelar).
    """
    estaciones = red.estaciones
    while True:
        texto = input(mensaje).strip()
        if not texto:
            return None
        if texto.isdigit():
            indice = int(texto)
            if 1 <= indice <= len(estaciones):
                return estaciones[indice - 1]
            print(f"  Número fuera de rango (1–{len(estaciones)}).")
            continue
        try:
            return red.buscar(texto)
        except ValueError as error:
            print("  ", error)


def pedir_numero(mensaje: str, defecto: float) -> float:
    texto = input(f"{mensaje} [{defecto:g}]: ").strip()
    if not texto:
        return defecto
    try:
        valor = float(texto)
    except ValueError:
        print("  Valor no numérico; se conserva", defecto)
        return defecto
    if valor < 0:
        print("  No se permiten valores negativos; se conserva", defecto)
        return defecto
    return valor


# --------------------------------------------------------------------------
# Acciones del menú
# --------------------------------------------------------------------------
def mostrar_estaciones(red: RedMiTren) -> None:
    print("\nEstaciones por línea (orden del recorrido):")
    for linea, estaciones in red.lineas.items():
        print(f"\n  {linea} ({len(estaciones)} estaciones)")
        print("   " + " – ".join(estaciones))
    print("\nListado alfabético (puedes usar el número):")
    est = red.estaciones
    mitad = (len(est) + 1) // 2
    for i in range(mitad):
        izq = f"{i + 1:2d}. {est[i]}"
        der = f"{i + 1 + mitad:2d}. {est[i + mitad]}" if i + mitad < len(est) else ""
        print(f"  {izq:<40}{der}")


def guardar_grafica(red: RedMiTren, resultado, archivo) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        from src.visualizacion import dibujar_mitren
    except ImportError:
        print("Para graficar instala las dependencias: pip install -r requirements.txt")
        return
    fig = dibujar_mitren(red, resultado)
    fig.savefig(archivo, dpi=150)
    print(f"Gráfica guardada en: {Path(archivo).resolve()}")


def consultar_ruta(red: RedMiTren, origen: str, destino: str, penalizacion: float,
                   metodo: str = "heap", cerradas=()):
    print("\nCalculando ruta óptima con Dijkstra...\n")
    if cerradas:
        print("Estaciones cerradas:", ", ".join(sorted(cerradas)), "\n")
    resultado = red.calcular_ruta(origen, destino, penalizacion=penalizacion, metodo=metodo,
                                  cerradas=cerradas)
    print(formatear_resultado(resultado))
    return resultado


def mostrar_criticas(red: RedMiTren, penalizacion: float, cuantas: int = 8) -> None:
    print("\nCerrando cada estación y recalculando todos los viajes con Dijkstra...\n")
    ranking = red.estaciones_criticas(penalizacion)
    print(f"{'#':>2}  {'Estación':<26} {'Líneas':<7} {'Viajes imposibles':>17} {'Viajes con rodeo':>16} {'Rodeo promedio':>15}")
    for i, r in enumerate(ranking[:cuantas], 1):
        print(f"{i:>2}  {r['estacion']:<26} {r['lineas']:<7} {r['pares_desconectados']:>17} "
              f"{r['viajes_con_rodeo']:>16} {r['rodeo_promedio']:>12g} min")
    print("\nMayores rodeos (nadie queda incomunicado, pero el viaje se alarga):")
    for r in sorted(ranking, key=lambda r: -r["minutos_extra"])[:5]:
        print(f"    {r['estacion']:<26} {r['viajes_con_rodeo']:>5} viajes, +{r['rodeo_promedio']:g} min en promedio")
    print("\nViajes = parejas origen→destino entre las demás estaciones (minutos SIMULADOS).")


def menu(red: RedMiTren) -> None:
    penalizacion = PENALIZACION_TRANSBORDO_DEFECTO
    cerradas: set[str] = set()
    ultimo = None
    opciones = """
=========== SISTEMA DE RUTAS — MI TREN GUADALAJARA ===========
 1. Ver estaciones disponibles
 2. Calcular ruta óptima (Dijkstra)
 3. Cambiar penalización por transbordo (actual: {p:g} min)
 4. Cerrar / abrir estaciones (actuales: {c})
 5. Ranking de estaciones críticas (¿qué pasa si cierra cada una?)
 6. Guardar gráfica de la última ruta (PNG)
 7. Comparar Dijkstra básico vs. optimizado (rápido)
 0. Salir
=============================================================="""
    while True:
        print(opciones.format(p=penalizacion, c=", ".join(sorted(cerradas)) or "ninguna"))
        opcion = input("Opción: ").strip()
        if opcion == "1":
            mostrar_estaciones(red)
        elif opcion == "2":
            print("(Escribe el nombre o el número de la lista; Enter vacío para cancelar)")
            origen = pedir_estacion(red, "Estación de origen: ")
            if origen is None:
                continue
            destino = pedir_estacion(red, "Estación de destino: ")
            if destino is None:
                continue
            try:
                ultimo = consultar_ruta(red, origen, destino, penalizacion, cerradas=cerradas)
            except ValueError as error:
                print("Error:", error)
        elif opcion == "3":
            penalizacion = pedir_numero("Minutos por cada cambio de línea", penalizacion)
        elif opcion == "4":
            estacion = pedir_estacion(red, "Estación a cerrar/abrir (Enter cancela): ")
            if estacion:
                cerradas ^= {estacion}
                print(f"{estacion} ahora está {'CERRADA' if estacion in cerradas else 'abierta'}.")
        elif opcion == "5":
            mostrar_criticas(red, penalizacion)
        elif opcion == "6":
            if ultimo is None or not ultimo.existe:
                print("Primero calcula una ruta (opción 2).")
            else:
                guardar_grafica(red, ultimo, RAIZ / "reports" / "figuras" / "ultima_ruta.png")
        elif opcion == "7":
            from src.rendimiento import grafo_disperso, medir
            medir((100, 500, 1000, 2000), grafo_disperso, repeticiones=3)
        elif opcion == "0":
            print("¡Hasta luego!")
            return
        else:
            print("Opción no válida.")


def generar_figuras_informe(red: RedMiTren) -> None:
    import matplotlib
    matplotlib.use("Agg")
    from src.visualizacion import comparar_penalizaciones
    carpeta = RAIZ / "reports" / "figuras"
    carpeta.mkdir(parents=True, exist_ok=True)
    guardar_grafica(red, red.calcular_ruta("Periférico Norte", "Tetlán"),
                    carpeta / "ruta_periferico_norte_tetlan.png")
    fig = comparar_penalizaciones(red, "Arcos de Zapopan", "Tetlán", (0, 3))
    fig.savefig(carpeta / "comparacion_penalizacion.png", dpi=130)
    print("Figura guardada en:", carpeta / "comparacion_penalizacion.png")


# --------------------------------------------------------------------------
def crear_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Rutas de menor tiempo (simulado) en Mi Tren con Dijkstra")
    p.add_argument("--origen", help="Estación de origen")
    p.add_argument("--destino", help="Estación de destino")
    p.add_argument("--penalizacion", type=float, default=PENALIZACION_TRANSBORDO_DEFECTO,
                   help="Minutos SIMULADOS por cada transbordo (por defecto %(default)s)")
    p.add_argument("--metodo", choices=("heap", "basico"), default="heap",
                   help="Versión de Dijkstra a usar")
    p.add_argument("--grafica", metavar="ARCHIVO.png", help="Guarda una imagen con la ruta")
    p.add_argument("--cerrar", action="append", default=[], metavar="ESTACION",
                   help="Estación fuera de servicio (se puede repetir)")
    p.add_argument("--criticas", action="store_true",
                   help="Ranking de estaciones críticas (qué pasa si cierra cada una)")
    p.add_argument("--figuras", action="store_true",
                   help="Genera las figuras de rutas usadas en el informe (reports/figuras)")
    p.add_argument("--benchmark", action="store_true",
                   help="Ejecuta el análisis de rendimiento completo y guarda resultados en reports/")
    return p


def main(argv=None) -> int:
    args = crear_parser().parse_args(argv)
    # En algunas consolas de Windows los símbolos → y ⇄ fallan; se reemplazan si no se pueden mostrar.
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")
    print(AVISO)
    try:
        red = RedMiTren()
    except (OSError, ValueError) as error:
        print("No se pudieron cargar los datos:", error)
        return 1

    if args.benchmark:
        from src.rendimiento import ejecutar_todo
        resumen = ejecutar_todo()
        print("\nExponentes empíricos (pendiente log-log):")
        for k, v in resumen.items():
            print(f"  {k}: {v if isinstance(v, str) else round(v, 2)}")
        return 0

    if args.figuras:
        generar_figuras_informe(red)
        return 0

    if args.criticas:
        mostrar_criticas(red, args.penalizacion)
        return 0

    if args.origen or args.destino:
        if not (args.origen and args.destino):
            print("Debes indicar --origen y --destino juntos.")
            return 2
        if args.penalizacion < 0:
            print("La penalización no puede ser negativa.")
            return 2
        try:
            resultado = consultar_ruta(red, args.origen, args.destino, args.penalizacion, args.metodo,
                                       cerradas=args.cerrar)
        except ValueError as error:
            print("Error:", error)
            return 2
        if args.grafica and resultado.existe:
            guardar_grafica(red, resultado, args.grafica)
        return 0

    try:
        menu(red)
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma terminado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
