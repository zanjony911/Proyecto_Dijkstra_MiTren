// Motor de la demo en vivo: traducción a JavaScript de src/algoritmo.py y src/red.py
// (la implementación oficial del proyecto es la de Python; esta copia solo sirve
// para que la presentación sea interactiva en el navegador).

// ---------- Montículo binario mínimo (equivalente a heapq) ----------
class Monticulo {
  constructor() { this.a = []; }
  get size() { return this.a.length; }
  menor(i, j) { const x = this.a[i], y = this.a[j]; return x[0] < y[0] || (x[0] === y[0] && x[1] < y[1]); }
  push(e) {
    const a = this.a; a.push(e); let i = a.length - 1;
    while (i > 0) { const p = (i - 1) >> 1; if (!this.menor(i, p)) break; [a[i], a[p]] = [a[p], a[i]]; i = p; }
  }
  pop() {
    const a = this.a, top = a[0], last = a.pop();
    if (a.length) {
      a[0] = last; let i = 0;
      for (;;) {
        const l = 2 * i + 1, r = l + 1; let m = i;
        if (l < a.length && this.menor(l, m)) m = l;
        if (r < a.length && this.menor(r, m)) m = r;
        if (m === i) break; [a[i], a[m]] = [a[m], a[i]]; i = m;
      }
    }
    return top;
  }
}

// ---------- Dijkstra con heap (núcleo) ----------
// grafo: Map<nodo, Map<vecino, peso>>; registra en `pasos` cada nodo fijado.
function dijkstraHeap(grafo, origen, destino, pasos) {
  const dist = new Map([[origen, 0]]), previo = new Map([[origen, null]]), vis = new Set();
  const cola = new Monticulo(); let orden = 0;
  cola.push([0, orden++, origen]);
  while (cola.size) {
    const [d, , u] = cola.pop();
    if (vis.has(u)) continue;
    vis.add(u);
    if (pasos) pasos.push([u, d]);
    if (u === destino) break;
    for (const [v, w] of grafo.get(u) || []) {
      const nd = d + w;
      if (nd < (dist.has(v) ? dist.get(v) : Infinity)) { dist.set(v, nd); previo.set(v, u); cola.push([nd, orden++, v]); }
    }
  }
  if (!dist.has(destino)) return { costo: Infinity, ruta: [] };
  const ruta = []; for (let x = destino; x !== null; x = previo.get(x)) ruta.push(x);
  return { costo: dist.get(destino), ruta: ruta.reverse() };
}

// ---------- Modelo estación-línea ----------
const SEP = "|";
const clave = (est, lin) => est + SEP + lin;
const separar = k => k.split(SEP);

function crearRed(datos) {
  const lineasDe = new Map();
  for (const [lin, ests] of Object.entries(datos.lineas))
    for (const e of ests) { if (!lineasDe.has(e)) lineasDe.set(e, []); lineasDe.get(e).push(lin); }
  return { datos, lineasDe };
}

function grafoPorLinea(red, penalizacion, cerradas) {
  const g = new Map(), ok = e => !cerradas.has(e);
  const arista = (a, b, w) => {
    if (!g.has(a)) g.set(a, new Map());
    const m = g.get(a); m.set(b, Math.min(w, m.has(b) ? m.get(b) : Infinity));
  };
  for (const [e, ls] of red.lineasDe) if (ok(e)) for (const l of ls) g.set(clave(e, l), new Map());
  for (const [a, b, w, l] of red.datos.tramos) if (ok(a) && ok(b)) { arista(clave(a, l), clave(b, l), w); arista(clave(b, l), clave(a, l), w); }
  for (const [ea, la, eb, lb, cam] of red.datos.transbordos) if (ok(ea) && ok(eb)) {
    arista(clave(ea, la), clave(eb, lb), cam + penalizacion); arista(clave(eb, lb), clave(ea, la), cam + penalizacion);
  }
  return g;
}

// Devuelve {existe, costo, nodos:[[est,lin]], segmentos, transbordos, enTren, enTransbordo, pasos}
function calcularRuta(red, origen, destino, penalizacion = 3, cerradas = new Set()) {
  if (cerradas.has(origen) || cerradas.has(destino)) throw new Error("El origen o el destino está cerrado");
  const g = grafoPorLinea(red, penalizacion, cerradas);
  const INI = "__INICIO__", FIN = "__FIN__";
  g.set(INI, new Map(red.lineasDe.get(origen).map(l => [clave(origen, l), 0])));
  g.set(FIN, new Map());
  for (const l of red.lineasDe.get(destino)) g.get(clave(destino, l)).set(FIN, 0);
  const pasos = [];
  const { costo, ruta } = dijkstraHeap(g, INI, FIN, pasos);
  const r = { existe: costo !== Infinity, costo, nodos: [], segmentos: [], transbordos: [], enTren: 0, enTransbordo: 0,
              pasos: pasos.filter(([n]) => n !== INI && n !== FIN).map(([n, d]) => [...separar(n), d]) };
  if (!r.existe) return r;
  const nodos = ruta.slice(1, -1); r.nodos = nodos.map(separar);
  let seg = { linea: r.nodos[0][1], estaciones: [r.nodos[0][0]], minutos: 0 };
  for (let i = 1; i < nodos.length; i++) {
    const w = g.get(nodos[i - 1]).get(nodos[i]), [ea, la] = r.nodos[i - 1], [eb, lb] = r.nodos[i];
    if (la === lb) { seg.estaciones.push(eb); seg.minutos += w; r.enTren += w; }
    else { r.segmentos.push(seg); r.transbordos.push([ea, la, eb, lb]); r.enTransbordo += w; seg = { linea: lb, estaciones: [eb], minutos: 0 }; }
  }
  r.segmentos.push(seg);
  return r;
}

// ---------- Paso a paso para el grafo de ejemplo (eventos para animar) ----------
function* dijkstraEventos(grafo, origen, destino = null) {
  const dist = {}, previo = {}, fijo = {};
  for (const n of Object.keys(grafo)) { dist[n] = Infinity; previo[n] = null; }
  dist[origen] = 0;
  const cola = new Monticulo(); let orden = 0; cola.push([0, orden++, origen]);
  yield { tipo: "inicio", dist: { ...dist }, cola: [[0, origen]] };
  while (cola.size) {
    const [d, , u] = cola.pop();
    if (fijo[u]) { yield { tipo: "descartar", nodo: u, d, dist: { ...dist }, previo: { ...previo }, cola: cola.a.map(x => [x[0], x[2]]) }; continue; }
    fijo[u] = true;
    yield { tipo: "fijar", nodo: u, d, dist: { ...dist }, previo: { ...previo }, cola: cola.a.map(x => [x[0], x[2]]) };
    if (u === destino) break;                       // parada temprana: el destino ya es seguro
    for (const [v, w] of Object.entries(grafo[u])) {
      if (fijo[v]) continue;
      const mejora = d + w < dist[v];
      if (mejora) { dist[v] = d + w; previo[v] = u; cola.push([dist[v], orden++, v]); }
      yield { tipo: "relajar", desde: u, hacia: v, peso: w, mejora, dist: { ...dist }, previo: { ...previo }, cola: cola.a.map(x => [x[0], x[2]]) };
    }
  }
  yield { tipo: "fin", dist: { ...dist }, previo: { ...previo }, cola: cola.a.map(x => [x[0], x[2]]) };
}

if (typeof module !== "undefined") module.exports = { Monticulo, dijkstraHeap, crearRed, calcularRuta, dijkstraEventos };
