# Sistema de cálculo de rutas óptimas del Tren Ligero y Mi Macro de Guadalajara mediante el algoritmo de Dijkstra

**Proyecto final – Algoritmos · Ingeniería en Informática · Universidad de Guadalajara**

| | |
|---|---|
| **Integrantes** | Jonathan · Paulina · Eduardo · Yaneli |
| **Coordinador** | Jonathan |
| **Centro** | CUTlaquepaque (Centro Universitario de Tlaquepaque), Universidad de Guadalajara · Ingeniería Informática |
| **Algoritmo** | Dijkstra (categoría: grafos) — versión básica O(V² + E) y versión optimizada con `heapq` O((V + E) log V) |
| **Lenguaje** | Python 3.10 o superior (probado con 3.13) |

> ⚠️ **Sobre los datos.** Las estaciones, el orden de cada línea y las conexiones entre líneas son **reales**. Los **minutos por tramo y por transbordo son SIMULADOS**: sirven para demostrar el algoritmo y **no** son tiempos oficiales de SITEUR. No uses este programa para planear viajes reales.

## Problema real
La red modelada tiene **6 líneas y 118 estaciones**: Mi Tren (Líneas 1 a 4) y Mi Macro (Calzada y Periférico), con 10 puntos de transbordo (Juárez, Ávila Camacho, Guadalajara Centro – Plaza Universidad, San Juan de Dios, Bicentenario – Independencia, Fray Angélico – Las Juntas, Independencia Norte, Periférico Norte, Periférico Belenes y Periférico Sur). El sistema modela la red como un **grafo ponderado** y usa Dijkstra para encontrar el recorrido de **menor tiempo estimado** (no de menor distancia), e indica las líneas usadas y los transbordos. La Línea 4 no toca a las otras líneas de tren: se llega a ella por Mi Macro Calzada (Fray Angélico → Las Juntas caminando).

## Instalación
```bash
# 1) (opcional) entorno virtual
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux / macOS

# 2) dependencias (solo hacen falta para gráficas y el notebook)
pip install -r requirements.txt
```
El cálculo de rutas y las pruebas funcionan **sin** instalar nada (solo biblioteca estándar).

## Ejecución
```bash
python main.py                                                 # menú interactivo
python main.py --origen "Periférico Norte" --destino "Tetlán"  # consulta directa
python main.py --origen "arcos de zapopan" --destino tetlan --penalizacion 0
python main.py --origen Auditorio --destino CUCEI --grafica ruta.png
python main.py --origen Auditorio --destino CUCEI --metodo basico
python main.py --origen "Periférico Norte" --destino Tetlán --cerrar Juárez   # estación cerrada
python main.py --criticas                                      # ranking de estaciones críticas
python main.py --benchmark                                     # análisis de rendimiento → reports/
python main.py --figuras                                       # figuras de rutas del informe
python -m unittest discover -s src/tests -v                    # 52 pruebas
python presentacion/construir.py                               # regenera la presentación interactiva
```
En Windows puedes usar `py` en lugar de `python`. En el menú, las estaciones se escriben sin importar acentos ni mayúsculas, o por su número en la lista; si hay un error de escritura el programa sugiere nombres parecidos.

### Ejemplo de uso y salida esperada
```
$ python main.py --origen "Periférico Norte" --destino "Tetlán"
Calculando ruta óptima con Dijkstra...

Ruta de Periférico Norte a Tetlán

[Línea 1] 7 parada(s), 17 min
   Periférico Norte → Dermatológico → Atemajac → División del Norte → Ávila Camacho → Mezquitán → Refugio → Juárez
   ⇄ Transbordo en Juárez: Línea 1 → Línea 2
[Línea 2] 9 parada(s), 23 min
   Juárez → Plaza Universidad → San Juan de Dios → Belisario Domínguez → Oblatos → Cristóbal de Oñate → San Andrés → San Jacinto → La Aurora → Tetlán

Estaciones recorridas : 17
Líneas utilizadas     : Línea 1, Línea 2
Tiempo a bordo        : 40 min
Transbordos           : 1 (3 min, penalización 3 min c/u + caminata)
COSTO TOTAL           : 43 minutos

Nota: tiempos SIMULADOS con fines académicos; no son datos oficiales de SITEUR.
No se consideran frecuencias, horarios ni tiempos de espera en andén o parada.
```
Con `--penalizacion 0` se obtiene 40 min, el mismo resultado que la primera versión del prototipo.

## Estructura del proyecto
```
Proyecto_Dijkstra_MiTren/
├── main.py                     # entrada: menú y argumentos de línea de comandos
├── requirements.txt
├── README.md
├── src/
│   ├── algoritmo.py            # Dijkstra básico y con heap (implementación propia)
│   ├── red.py                  # modelo de Mi Tren: grafo simple y grafo estación-línea, transbordos
│   ├── utils.py                # lectura/validación de CSV, normalización de nombres
│   ├── visualizacion.py        # dibujo de la red, ruta y gráficas de rendimiento
│   ├── rendimiento.py          # generadores de grafos, cronometraje y análisis log-log
│   └── tests/
│       ├── test_algoritmo.py   # casos límite + validación contra Bellman-Ford y NetworkX
│       ├── test_utils.py       # lectura y validación de datos
│       └── test_red.py         # modelo con transbordos y utilidades de rendimiento
├── data/
│   ├── raw/
│   │   ├── tramos_demo.csv               # 119 tramos de L1–L4, Mi Macro Calzada y Periférico (minutos SIMULADOS)
│   │   ├── conexiones_transbordo.csv     # 10 puntos de transbordo entre líneas
│   │   └── posiciones_esquematicas.csv   # coordenadas para dibujar (no geográficas)
│   └── processed/
│       └── grafo_estacion_linea.csv      # grafo expandido (125 nodos, 258 aristas dirigidas)
├── presentacion/
│   ├── presentacion.html       # presentación interactiva (abrir con doble clic, funciona sin internet)
│   ├── plantilla.html, motor.js # fuente: diapositivas + Dijkstra traducido a JavaScript
│   └── construir.py            # incrusta los datos del proyecto en la presentación
├── notebooks/
│   └── demo.ipynb              # demostración ejecutable con resultados
└── reports/
    ├── informe_final.pdf       # informe técnico (≤ 10 páginas)
    ├── informe_final.html      # fuente editable del informe
    ├── generar_pdf.py          # convierte el HTML a PDF
    ├── guion_presentacion.md   # reparto de la exposición de 10–12 min
    ├── avance_inicial.md       # descripción del proyecto (6 de noviembre)
    ├── autoevaluacion.md       # plantilla de contribución individual
    ├── figuras/                # gráficas generadas por el programa
    └── resultados/             # rendimiento.csv y resumen.txt (mediciones reales)
```

## Diseño en breve
* **Lista de adyacencia** con diccionarios: `grafo[u][v] = minutos`.
* **Modelo estación-línea:** cada nodo es `(estación, línea)`; cambiar de línea en la misma estación cuesta la *penalización por transbordo* (3 min simulados por defecto; configurable). Dos nodos virtuales dirigidos (INICIO y FIN) permiten empezar o terminar en cualquier línea de la estación sin crear transbordos gratuitos.
* **Dijkstra optimizado:** montículo binario (`heapq`) con eliminación perezosa y contador de desempate.
* **Dijkstra básico:** selección lineal del mínimo; sirve de referencia para comparar.
* **NetworkX** se usa solo para dibujar y como referencia externa en las pruebas; **no** calcula las rutas.

## Resultados de rendimiento (ejemplo de una ejecución)
Árbol completo de caminos mínimos, mediana de 5 corridas (`reports/resultados/rendimiento.csv`; Python 3.13, Linux x86_64):

| V (grafo disperso, E ≈ 2V) | Heap (ms) | Básico (ms) | Básico / Heap |
|---:|---:|---:|---:|
| 500 | 0.52 | 3.10 | 5.9× |
| 1000 | 1.01 | 11.89 | 11.7× |
| 2000 | 2.21 | 46.25 | 20.9× |
| 4000 | 5.49 | 191.59 | 34.9× |

Exponente empírico (pendiente log-log): heap ≈ 1.18 (teórico O(V log V)), básico ≈ 1.96 (teórico O(V²)). En grafos densos ambas versiones se acercan a O(V²). Los tiempos varían de una computadora a otra: vuelve a ejecutar `python main.py --benchmark`.

## Presentación interactiva
`presentacion/presentacion.html`: 15 diapositivas animadas con la red real, Dijkstra paso a paso, carrera heap vs. básica con tiempos medidos y una **demo en vivo** (elegir origen/destino, penalización por transbordo, cerrar estaciones con un clic). Teclas: ← → avanzar, F pantalla completa. El texto de cada integrante está en el guion compartido. El motor en JavaScript es una traducción de `src/` y se verificó contra Python en 36,935 casos (0 diferencias).

## Notebook
`notebooks/demo.ipynb` (incluido con resultados). En Jupyter: ábrelo desde la carpeta del proyecto. En Google Colab: sube el notebook y el ZIP del proyecto; la primera celda lo descomprime.

## Fuentes de la topología
* SITEUR – Mi Tren: https://www.siteur.gob.mx/index.php/sistemas-de-transporte/mi-tren
* Guía de movilidad de Jalisco: https://visitjalisco.mx/itb-americas-guadalajara/movilidad
* Línea 4 (inauguración, 8 estaciones en operación): Publimetro (15/12/2025) https://www.publimetro.com.mx/jalisco/2025/12/15/lemus-inaugura-la-linea-4-del-tren-ligero-para-el-area-metropolitana-de-guadalajara/ · orden de estaciones: ADN40 https://www.adn40.mx/mexico/primer-recorrido-linea-4-tren-ligero-en-guadalajara-cuando-sera-y-que-zonas-conectara/ · conexión con Mi Macro: ADN40 https://www.adn40.mx/mexico/2025-02-13/linea-4-del-tren-ligero-en-guadalajara-cuando-se-espera-que-concluyan-las-obras/
* Mi Macro Calzada (27 estaciones): México Desconocido https://www.mexicodesconocido.com.mx/mi-macro-guadalajara-rutas-horarios-costo.html · Mi Macro Periférico (42 estaciones, 1 h 23 min): Milenio https://www.milenio.com/politica/comunidad/macro-periferico-estaciones-recorrido-costos-debes
* Transbordos gratuitos de L3 con L1 (Ávila Camacho) y L2 (Guadalajara Centro): Publimetro (11/09/2024) https://www.publimetro.com.mx/jalisco/2024/09/11/cuantos-anos-de-servicio-tiene-la-linea-3-de-mi-tren/ y Milenio https://www.milenio.com/politica/comunidad/linea-3-tren-guadalajara-cuesta-transbordo
* Plaza Universidad (L2) conecta con Guadalajara Centro (L3): Telediario https://www.telediario.mx/comunidad/linea-2-del-tren-ligero-guadalajara-estaciones-y-guia-de-transbordos

## Limitaciones y trabajo futuro
* Minutos por tramo, caminatas (3 a 5 min) y penalización (3 min) **simulados**; en L4, 5 min por tramo repartiendo los ~35 min de recorrido total anunciados; en Mi Macro, 2 min por tramo (Mi Macro Periférico: 1 h 23 min anunciados ÷ 41 tramos). Plan: medir cada tramo con cronómetro (≥ 3 viajes, mediana) y llenar una columna `minutos_medidos`; el programa ya acepta otra columna de peso (`cargar_tramos(..., columna_peso="minutos_medidos")`).
* No se modelan frecuencias, espera en andén, horarios ni incidencias.
* La conexión planeada de Mi Macro Periférico con la L4 y Mi Macro Aeropuerto no están modelados; camiones y tramos a pie quedan como trabajo futuro (por ejemplo, con los datos abiertos GTFS del gobierno de Jalisco).

## Regenerar el informe PDF
El informe se edita en `reports/informe_final.html` (por ejemplo, para poner los nombres) y se convierte a PDF con:
```bash
pip install pypdf reportlab        # opcional: agrega números de página
python reports/generar_pdf.py      # usa Chrome o Edge instalado
```
Alternativa manual: abrir el HTML en Chrome → Imprimir → Guardar como PDF (márgenes predeterminados y "Gráficos de fondo" activado).
