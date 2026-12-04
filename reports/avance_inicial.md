# Avance inicial – Proyecto final de Algoritmos

**Nombre:** Optimización de rutas del transporte público de Guadalajara mediante Dijkstra  
**Integrantes:** [Integrante 1], [Integrante 2], [Integrante 3], [Integrante 4]  
**Coordinador/a:** [Nombre]  
**Algoritmo:** Dijkstra (grafos, rutas de costo mínimo)  
**Lenguaje:** Python

## Problema real
El sistema Mi Tren de Guadalajara conecta estaciones mediante distintas líneas. Elegir un recorrido entre origen y destino es un problema de caminos mínimos sobre una red de transporte. Para evaluar itinerarios necesitamos representar estaciones, conexiones y un costo (por ejemplo, minutos estimados). El prototipo usa las estaciones de L1, L2 y L3 como red real; los pesos iniciales se simulan y deben verificarse antes de afirmar resultados de movilidad real.

## Objetivo general
Implementar y evaluar un programa modular en Python que calcule el camino de menor costo entre dos estaciones usando Dijkstra y permita visualizar sus resultados.

## Alcance del primer avance (13 de noviembre de 2026)
- Selección del algoritmo y del problema real.
- Construcción inicial de un grafo bidireccional a partir de estaciones reales.
- Implementación funcional de Dijkstra con `heapq` y versión básica para futura comparación.
- Selección de origen y destino en una interfaz de texto.
- Casos de prueba automatizados.
- Notebook de demostración con representación del grafo y mediciones iniciales.

## Método
Cada estación es un nodo y cada enlace entre estaciones consecutivas es una arista. El peso es un tiempo simulado no negativo. Dijkstra calcula el costo mínimo desde el origen usando una cola de prioridad; guardamos predecesores para reconstruir la ruta. Para evaluar eficiencia comparamos el método con heap frente a otro que selecciona linealmente el siguiente nodo.

## Plan de próximas etapas
**20 de noviembre:** verificar los tramos y recopilar o medir tiempos; extender las pruebas; mejorar el modelado de transbordos y notebook.  
**27 de noviembre:** concluir análisis de complejidad, PDF de hasta 10 páginas, README, repositorio y exposición de 10–12 minutos con participación de los cuatro integrantes.

## Distribución sugerida de roles
1. **Líder técnico / coordinador:** estructura, integración y revisión de código.
2. **Especialista en algoritmo:** implementación de Dijkstra, análisis teórico y optimizaciones.
3. **Datos y visualización:** fuentes, CSV, dibujo de grafo y mapas esquemáticos.
4. **Pruebas y documentación:** validación, medición de rendimiento, informe y diapositivas.

## Limitaciones y fuentes
Los tiempos por tramo todavía no son reales; no incluyen espera, transbordos ni incidencias y no reflejan necesariamente la ruta más rápida en condiciones operativas. Fuentes de topología: https://www.siteur.gob.mx/index.php/sistemas-de-transporte/mi-tren y https://visitjalisco.mx/itb-americas-guadalajara/movilidad .

## Actualización (13 de noviembre de 2026)
- Se corrigió la topología: faltaba la correspondencia L2–L3 entre Plaza Universidad y Guadalajara Centro (transbordo gratuito según fuentes periodísticas citadas en el README); se agregó en `data/raw/conexiones_transbordo.csv` con 4 min de caminata **simulados**.
- Se implementó el modelo estación-línea con penalización por transbordo configurable (3 min simulados por defecto); la salida indica líneas usadas y transbordos.
- Se separaron los núcleos de Dijkstra (heap y búsqueda lineal), se ampliaron las pruebas de 7 a 44 y se agregó el análisis de rendimiento reproducible (`python main.py --benchmark`).
- El notebook usa ahora los módulos de `src/` en lugar de duplicar el código.

## Actualización final (22 de noviembre de 2026)
- Se agregó la Línea 4 (8 estaciones en operación, Las Juntas – Tlajomulco Centro). No se conecta por tren con L1–L3; el programa lo reporta como "no existe ruta".
- Nuevas funciones con el mismo Dijkstra: estaciones cerradas (`--cerrar`) y ranking de estaciones críticas (`--criticas`). Pruebas: 50.
- Presentación interactiva en `presentacion/` (motor en JavaScript verificado contra Python en 7,263 casos).

## Actualización (23 de noviembre de 2026)
- Se agregaron Mi Macro Calzada (27 estaciones) y Mi Macro Periférico (42 estaciones): la red tiene 118 estaciones y 10 puntos de transbordo; la Línea 4 queda conectada vía Fray Angélico – Las Juntas.
- Ranking de estaciones críticas con viajes imposibles y rodeos; 52 pruebas.
