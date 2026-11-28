// quipu3d.js — Vitrina 3D de quipus con three.js. Lee los datos de <script id="datos">.
// Modos: "vitrina" (piezas del corpus), "taller" (el quipu del usuario) y "reto" (leer sin números).
const D = JSON.parse(document.getElementById('datos').textContent);
const $ = (id) => document.getElementById(id);
const lienzo = $('lienzo'), lectura = $('lectura');
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;

function avisar(t) { const a = $('aviso'); a.textContent = t; a.hidden = false; lienzo.hidden = true; }

let THREE;
try { THREE = await import(D.three); }
catch (e) { avisar('No se pudo cargar la vista 3D (sin conexión con el CDN). Usa la vista plana.'); throw e; }

let renderer;
try { renderer = new THREE.WebGLRenderer({ canvas: lienzo, antialias: devicePixelRatio < 2 }); }
catch (e) { avisar('Este navegador no puede mostrar 3D (WebGL). Usa la vista plana.'); throw e; }

const VIT = D.modo === 'vitrina', TALLER = D.modo === 'taller', RETO = D.modo === 'reto';
const R = VIT ? 0.075 : 0.12;            // radio de una colgante
const SP = VIT ? 0.46 : 2.0;             // separación entre colgantes
const GAP = VIT ? 0.5 : 0;               // espacio extra entre grupos
const KS = 2.6 * R;                      // separación entre nudos simples de una cifra
const BANDA = KS * 9.6;                  // alto de cada posición decimal
const TOPE = VIT ? 0.8 : 1.0, PIE = 0.6;
const COL = { collpa: 0xE3E2DA, hollin: 0x24201C, cochinilla: 0x9E2A3A, vellon: 0x8A8172, principal: 0x8A6A48, tinta2: '#57514A' };
const LUGAR = ['unidades', 'decenas', 'centenas', 'millares', 'decenas de millar', 'centenas de millar', 'millones',
  'decenas de millón', 'centenas de millón'];
const miles = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
const digitos = (v) => (v > 0 ? Math.floor(Math.log10(v) + 1e-9) + 1 : 1);
const cifra = (v, p) => Math.floor(v / 10 ** p) % 10;
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const V = (x, y, z) => new THREE.Vector3(x, y, z);

function nudoTexto(p, d) {
  if (!d) return `${LUGAR[p]}: 0, espacio sin nudos`;
  if (p > 0) return `${LUGAR[p]}: ${d} nudo${d > 1 ? 's' : ''} simple${d > 1 ? 's' : ''} = ${miles(d * 10 ** p)}`;
  return d === 1 ? 'unidades: 1, nudo en forma de ocho' : `unidades: ${d}, nudo largo de ${d} vueltas`;
}

// ------------------------------------------------------------------ escena
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const scene = new THREE.Scene();
scene.background = new THREE.Color(COL.collpa);
const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 4000);
scene.add(camera);
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8172, 1.3));
const luz = new THREE.DirectionalLight(0xffffff, 2.0);
luz.position.set(-0.6, 0.9, 0.5);
const mira = new THREE.Object3D(); mira.position.set(0, 0, -1);
camera.add(luz, mira); luz.target = mira;

const contar = (cs) => cs.reduce((n, c) => n + 1 + contar(c.s || []), 0);
const totalCuerdas = D.filas.reduce((n, f) => n + contar(f.cuerdas), 0);
const LOD = totalCuerdas > 1200 ? 2 : totalCuerdas > 300 ? 1 : 0;
const segR = [10, 7, 5][LOD], segT = [56, 32, 20][LOD], segRad = [8, 6, 4][LOD];

class Curva extends THREE.Curve {
  constructor(f) { super(); this.f = f; }
  getPoint(t, o = new THREE.Vector3()) { return o.copy(this.f(t)); }
}
const GEO = {
  cuerda: new THREE.CylinderGeometry(1, 1, 1, segR, 1),
  simple: new THREE.TorusKnotGeometry(1, 0.42, segT, segRad, 2, 3).rotateX(Math.PI / 2).scale(0.85, 1, 0.85),
  ocho: new THREE.TubeGeometry(new Curva((t) => {
    const a = t * 2 * Math.PI, r = 2 + Math.cos(2 * a);
    return V(0.5 * r * Math.cos(3 * a), 0.5 * r * Math.sin(3 * a), 1.5 * Math.sin(4 * a));
  }), segT * 2, 0.42, segRad, true).rotateX(Math.PI / 2),
};
const geo = (k) => GEO[k] || (GEO[k] = new THREE.TubeGeometry(new Curva((t) => {
  const n = +k.slice(1), a = t * n * 2 * Math.PI;
  return V(1.3 * Math.cos(a), (t - 0.5) * n * 1.05, 1.3 * Math.sin(a));
}), Math.max(24, +k.slice(1) * [20, 12, 8][LOD]), 0.45, segRad, false));

// ------------------------------------------------------------------ armado
const cuerdas = [], segs = [], nudos = {}, vacios = [], textos = [];
const COLLPA_L = new THREE.Color(COL.collpa);
const tono = (c, off) => (off ? c.clone().lerp(COLLPA_L, 0.55) : c);
const lum = (c) => 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
const Y = V(0, 1, 0);

function anudar(o) {
  const v = Math.round(o.c.v), nd = digitos(v);
  for (let p = nd - 1; p >= 0; p--) {
    const d = cifra(v, p);
    if (!d) continue;
    const centro = o.inicio + (o.P - 1 - p) * o.band + o.band / 2;
    if (p > 0) for (let j = 0; j < d; j++) poner('simple', centro + (j - (d - 1) / 2) * o.ks, p, o);
    else poner(d === 1 ? 'ocho' : 'L' + d, centro, p, o);
  }
}

function poner(tipo, s, p, o) {
  const kind = tipo + (o.off ? '~' : '');
  const lista = nudos[kind] || (nudos[kind] = []);
  const k = Math.floor((s / o.L) * o.nseg) % o.cols.length;
  lista.push({ pos: o.top.clone().addScaledVector(o.dir, s), quat: new THREE.Quaternion().setFromUnitVectors(Y, o.dir),
    sc: o.r, col: o.cols[k], off: o.off, p, ref: o.ref });
  o.nudos.push({ kind, idx: lista.length - 1, p });
}

function cuerda(c, fila, i, top, dir, L, P, band, ks, inicio, nivel, padre) {
  const ref = cuerdas.length;
  const cols = (c.c && c.c.length ? c.c : ['#9a958c']).map((h) => new THREE.Color(h));
  const vacio = c.v === null || c.v === undefined;
  const nseg = vacio ? 12 : cols.length > 1 ? 8 : 1;
  const o = { c, fila, i, top, dir, L, P, band, ks, inicio, nivel, padre, ref, cols, nseg, off: c.on === false,
    r: R * (nivel > 1 ? 0.8 : 1), nudos: [] };
  cuerdas.push(o);
  for (let s = 0; s < nseg; s++) {
    if (vacio && s % 2) continue;
    segs.push({ a: top.clone().addScaledVector(dir, (L * s) / nseg), b: top.clone().addScaledVector(dir, (L * (s + 1)) / nseg),
      r: o.r, col: cols[s % cols.length], off: o.off });
  }
  if (vacio) vacios.push({ p: top.clone().addScaledVector(dir, L + 0.3), r: o.r, off: o.off });
  else anudar(o);
  (c.s || []).forEach((h, m) => {
    const t2 = top.clone().addScaledVector(dir, L * Math.min(0.12 + 0.1 * m, 0.72));
    const d2 = V(dir.x + 0.2, dir.y, dir.z + 0.6 * (m % 2 ? -1 : 1)).normalize();
    const Ls = Math.max(1.6, L * (nivel === 1 ? 0.55 : 0.62));
    const Ps = h.v == null ? 1 : digitos(Math.round(h.v));
    const bs = (Ls - 0.5) / Ps;
    cuerda(h, fila, i, t2, d2, Ls, Ps, bs, Math.min(KS, bs / 9.6), 0.3, nivel + 1, ref);
  });
  return o;
}

const maxDig = (cs) => cs.reduce((m, c) => Math.max(m, c.v == null ? 1 : digitos(Math.round(c.v)), maxDig(c.s || [])), 1);
const filas = [];
let yFila = 0, anclaX0 = null;
D.filas.forEach((f, r) => {
  let x = 0;
  const xs = f.cuerdas.map((c, i) => {
    if (i > 0) x += SP + (c.g !== f.cuerdas[i - 1].g ? GAP : 0);
    return x;
  });
  const ancla = f.cuerdas.findIndex((c) => c.on);
  const ax = ancla >= 0 ? xs[ancla] : 0;
  if (anclaX0 === null) anclaX0 = ax;
  const dx = anclaX0 - ax;
  const P = Math.max(maxDig(f.cuerdas), TALLER || RETO ? 2 : 1);
  const L = TOPE + P * BANDA + PIE;
  const fila = { f, r, y: yFila, P, L, xs: xs.map((v) => v + dx), pend: [] };
  fila.xs.forEach((xi, i) => {
    const dir = VIT ? V(0.035 * Math.sin(i * 2.1 + r), -1, 0.08 * Math.sin(i * 1.3 + 0.7 * r)).normalize() : V(0, -1, 0);
    fila.pend.push(cuerda(f.cuerdas[i], r, i, V(xi, yFila, 0), dir, L, P, BANDA, KS, TOPE, 1, null));
  });
  filas.push(fila);
  yFila -= L + (VIT ? 3.4 : 3.8);
});

// ------------------------------------------------------------------ mallas
const mat = new THREE.MeshStandardMaterial({ roughness: 0.86, metalness: 0 });
const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), S3 = new THREE.Vector3();
function matSeg(a, b, r, out = M4, extra = 0) {
  const d = b.clone().sub(a), len = d.length() + extra;
  Q.setFromUnitVectors(Y, d.normalize());
  S3.set(r, len, r);
  return out.compose(a.clone().add(b).multiplyScalar(0.5), Q, S3);
}
function instancias(g, m, lista, fm, fc) {
  const im = new THREE.InstancedMesh(g, m, Math.max(1, lista.length));
  im.count = lista.length;
  im.frustumCulled = false;
  lista.forEach((x, k) => { im.setMatrixAt(k, fm(x)); if (fc) im.setColorAt(k, fc(x)); });
  scene.add(im);
  return im;
}
const matOff = new THREE.MeshStandardMaterial({ roughness: 0.86, metalness: 0, transparent: true, opacity: 0.3,
  depthWrite: false });
for (const off of [false, true]) {
  instancias(GEO.cuerda, off ? matOff : mat, segs.filter((s) => s.off === off), (s) => matSeg(s.a, s.b, s.r),
    (s) => tono(s.col, s.off));
}
const claras = segs.filter((s) => !s.off && lum(s.col) > 0.5);
instancias(GEO.cuerda, new THREE.MeshBasicMaterial({ color: COL.hollin, side: THREE.BackSide, transparent: true,
  opacity: 0.45, depthWrite: false }), claras, (s) => matSeg(s.a, s.b, s.r * 1.55, M4, 0.01));
const mNudos = {};
for (const [k, lista] of Object.entries(nudos)) {
  mNudos[k] = instancias(geo(k.replace('~', '')), k.endsWith('~') ? matOff : mat, lista, (n) => M4.compose(n.pos, n.quat, S3.setScalar(n.sc)), (n) => tono(n.col, n.off));
}
const matTinta = new THREE.MeshBasicMaterial({ color: COL.hollin });
const matTintaOff = new THREE.MeshBasicMaterial({ color: COL.hollin, transparent: true, opacity: 0.25, depthWrite: false });
const aro = new THREE.TorusGeometry(2.1, 0.36, 6, 20), barra = new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), Math.PI / 4);
for (const off of [false, true]) {
  const vs = vacios.filter((v) => v.off === off), m = off ? matTintaOff : matTinta;
  if (!vs.length) continue;
  instancias(aro, m, vs, (v) => M4.compose(v.p, Q.identity(), S3.setScalar(v.r)));
  instancias(GEO.cuerda, m, vs, (v) => M4.compose(v.p, barra, S3.set(v.r * 0.3, v.r * 6.4, v.r * 0.3)));
}
const pick = instancias(GEO.cuerda, new THREE.MeshBasicMaterial({ visible: false }), cuerdas,
  (o) => matSeg(o.top, o.top.clone().addScaledVector(o.dir, o.L), Math.min(SP * 0.48, o.r * 3.4)));

const fuente = (px, w = 600) => `${w} ${px}px Archivo, sans-serif`;
await Promise.race([document.fonts.load(fuente(48)), new Promise((r) => setTimeout(r, 1500))]);
function partir(texto, max = 11) {
  const out = [];
  for (const p of String(texto).split(/\s+/)) {
    if (out.length && (out[out.length - 1] + ' ' + p).length <= max) out[out.length - 1] += ' ' + p;
    else out.push(p);
  }
  return out;
}
function rotulo(lineas, { alto = 0.42, color = '#24201C', ancla = 0.5, peso = 600, ancho = Infinity, vert = 0.5 } = {}) {
  const px = 56, cv = document.createElement('canvas'), cx = cv.getContext('2d');
  lineas = [].concat(lineas);
  cx.font = fuente(px, peso);
  const w = Math.ceil(Math.max(...lineas.map((l) => cx.measureText(l).width))) + 12;
  cv.width = w; cv.height = Math.ceil(px * 1.25 * lineas.length) + 8;
  cx.font = fuente(px, peso); cx.fillStyle = color; cx.textBaseline = 'top';
  cx.textAlign = ancla === 1 ? 'right' : ancla === 0 ? 'left' : 'center';
  const tx = ancla === 1 ? w - 6 : ancla === 0 ? 6 : w / 2;
  lineas.forEach((l, k) => cx.fillText(l, tx, 4 + k * px * 1.25));
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  const h = alto * lineas.length * 1.25;
  sp.scale.set((h * cv.width) / cv.height, h, 1);
  if (sp.scale.x > ancho) sp.scale.multiplyScalar(ancho / sp.scale.x);
  sp.center.set(ancla, vert);
  scene.add(sp);
  textos.push(sp);
  return sp;
}
function caja(x0, x1, y, z, h, color, opac = 1) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(Math.abs(x1 - x0), h, h),
    opac < 1 ? new THREE.MeshBasicMaterial({ color, transparent: true, opacity: opac }) : new THREE.MeshBasicMaterial({ color }));
  m.position.set((x0 + x1) / 2, y, z);
  scene.add(m);
  return m;
}
for (const fl of filas) {
  const x0 = Math.min(...fl.xs) - 0.9, x1 = Math.max(...fl.xs) + 0.9;
  const pc = new THREE.Mesh(GEO.cuerda, new THREE.MeshStandardMaterial({ color: COL.principal, roughness: 0.9 }));
  pc.scale.set(R * 2.3, x1 - x0, R * 2.3); pc.rotation.z = Math.PI / 2; pc.position.set((x0 + x1) / 2, fl.y, 0);
  scene.add(pc);
  if (fl.f.id) rotulo(fl.f.id, { ancla: 1, alto: VIT ? 0.5 : 0.6 }).position.set(x0 - 0.3, fl.y, 0);
  for (const m of fl.f.marcas || []) {
    const a = fl.xs[m.a] - SP * 0.42, b = fl.xs[m.b] + SP * 0.42, y = fl.y + 0.6;
    caja(a, b, y, 0, 0.06, COL.hollin);
    for (const xe of [a, b]) { const t = caja(xe, xe + 0.06, y - 0.15, 0, 0.06, COL.hollin); t.scale.y = 5; }
    rotulo(m.t, { alto: 0.46 }).position.set((a + b) / 2, y + 0.5, 0);
  }
  if (!VIT) {
    for (let p = 0; p < fl.P; p++) {
      const y = fl.y - (TOPE + (fl.P - 1 - p) * BANDA + BANDA / 2);
      caja(x0 + 0.3, x1, y, -0.4, 0.03, COL.vellon, 0.6);
      rotulo(LUGAR[p], { ancla: 1, alto: 0.46, color: COL.tinta2, peso: 500 }).position.set(x0 + 0.1, y, -0.4);
    }
    fl.pend.forEach((o, i) => {
      const c = o.c, val = RETO ? '?' : miles(Math.round(c.v ?? 0));
      rotulo([...partir((c.t ? 'Σ ' : '') + c.e), val], { alto: 0.46, ancho: SP * 0.92, vert: 1 })
        .position.set(fl.xs[i], fl.y - fl.L - 0.35, 0);
    });
  }
}
const anillo = new THREE.Mesh(new THREE.TorusGeometry(1, 0.2, 8, 28), new THREE.MeshBasicMaterial({ color: COL.cochinilla }));
anillo.visible = false;
scene.add(anillo);

// ------------------------------------------------------------------ cámara y controles
const st = { theta: VIT ? -0.2 : -0.14, phi: 1.42, r: 20, target: V(0, 0, 0) };
let inicial = null;
const PHI = [0.3, 2.75];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
function aplicar() {
  st.phi = clamp(st.phi, PHI[0], PHI[1]);
  camera.position.setFromSphericalCoords(st.r, st.phi, st.theta).add(st.target);
  camera.lookAt(st.target);
  pedir();
}
function encuadre() {
  const on = cuerdas.filter((o) => o.nivel === 1 && o.c.on);
  const base = on.length ? on : cuerdas.filter((o) => o.nivel === 1);
  const m = VIT ? 2 * SP : 0.8;
  let xa = Math.min(...base.map((o) => o.top.x)) - m, xb = Math.max(...base.map((o) => o.top.x)) + m;
  const maxAncho = (camera.aspect < 1 ? 30 : 90) * SP;
  if (xb - xa > maxAncho) xb = xa + maxAncho;
  if (!VIT) xa -= 2.6;
  const yTop = 1.6, last = filas[filas.length - 1], yBot = last.y - last.L - (VIT ? 0.8 : 2.4);
  st.target.set((xa + xb) / 2, (yTop + yBot) / 2, 0);
  const t = Math.tan((camera.fov * Math.PI) / 360);
  st.r = Math.max((yTop - yBot) / 2 / t, (xb - xa) / 2 / (t * camera.aspect)) * 1.12;
  inicial = { theta: st.theta, phi: st.phi, r: st.r, target: st.target.clone() };
  aplicar();
}
function reiniciar() { Object.assign(st, { ...inicial, target: inicial.target.clone() }); aplicar(); }
const zoom = (f) => { st.r = clamp(st.r * f, 1.5, (inicial?.r || 50) * 4); aplicar(); };
const girar = (a) => { st.theta += a; aplicar(); };
function desplazar(dx) {
  const der = V(1, 0, 0).applyQuaternion(camera.quaternion);
  st.target.addScaledVector(der, -dx * st.r * 0.0017);
  aplicar();
}

const punteros = new Map();
let hover = null;
lienzo.addEventListener('contextmenu', (e) => e.preventDefault());
lienzo.addEventListener('pointerdown', (e) => {
  lienzo.setPointerCapture(e.pointerId);
  punteros.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now() });
  lienzo.style.cursor = 'grabbing';
});
lienzo.addEventListener('pointermove', (e) => {
  const p = punteros.get(e.pointerId);
  if (!p) { if (e.pointerType === 'mouse') { hover = { x: e.clientX, y: e.clientY }; pedir(); } return; }
  const dx = e.clientX - p.x, dy = e.clientY - p.y;
  if (punteros.size === 1) {
    if (e.pointerType === 'mouse' && (e.buttons & 2 || e.shiftKey)) desplazar(dx);
    else { st.theta -= dx * 0.0075; if (e.pointerType === 'mouse') st.phi -= dy * 0.006; aplicar(); }
  } else if (punteros.size === 2) {
    const [a, b] = [...punteros.values()];
    const antes = Math.hypot(a.x - b.x, a.y - b.y);
    p.x = e.clientX; p.y = e.clientY;
    const ahora = Math.hypot(a.x - b.x, a.y - b.y);
    if (antes > 0 && ahora > 0) zoom(antes / ahora);
    st.phi -= dy * 0.003; aplicar();
    return;
  }
  p.x = e.clientX; p.y = e.clientY;
});
function soltar(e) {
  const p = punteros.get(e.pointerId);
  punteros.delete(e.pointerId);
  lienzo.style.cursor = '';
  if (p && e.type === 'pointerup' && Math.hypot(e.clientX - p.x0, e.clientY - p.y0) < 6 && performance.now() - p.t < 500) {
    const h = elegir(e.clientX, e.clientY);
    if (h) seleccionar(h.o, h.s);
  }
}
lienzo.addEventListener('pointerup', soltar);
lienzo.addEventListener('pointercancel', soltar);
lienzo.addEventListener('pointerleave', () => { hover = null; });
lienzo.addEventListener('wheel', (e) => {
  if (!(e.ctrlKey || document.activeElement === lienzo)) return;
  e.preventDefault();
  zoom(Math.exp(e.deltaY * 0.0012));
}, { passive: false });
lienzo.addEventListener('keydown', (e) => {
  const k = e.key;
  if (k === 'ArrowLeft' || k === 'ArrowRight') { e.preventDefault(); if (e.shiftKey) girar(k === 'ArrowLeft' ? 0.12 : -0.12); else mover(k === 'ArrowLeft' ? -1 : 1); }
  else if (k === 'ArrowUp' || k === 'ArrowDown') { e.preventDefault(); if (e.shiftKey) { st.phi += k === 'ArrowUp' ? 0.08 : -0.08; aplicar(); } else cambiarFila(k === 'ArrowUp' ? -1 : 1); }
  else if (k === '+' || k === '=') zoom(0.85);
  else if (k === '-' || k === '_') zoom(1 / 0.85);
  else if (k === '0') reiniciar();
  else if (k === 'Escape') { anillo.visible = false; pedir(); }
});
const boton = (id, f) => { const b = $(id); if (b) b.addEventListener('click', f); };
boton('b-izq', () => girar(0.25));
boton('b-der', () => girar(-0.25));
boton('b-mas', () => zoom(0.8));
boton('b-menos', () => zoom(1.25));
boton('b-reset', reiniciar);
boton('b-prev', () => mover(-1));
boton('b-next', () => mover(1));

// ------------------------------------------------------------------ lectura
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
function elegir(cx, cy) {
  const b = lienzo.getBoundingClientRect();
  ndc.set(((cx - b.left) / b.width) * 2 - 1, -((cy - b.top) / b.height) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const hit = ray.intersectObject(pick, false)[0];
  if (!hit) return null;
  const o = cuerdas[hit.instanceId];
  return { o, s: hit.point.clone().sub(o.top).dot(o.dir) };
}
const raiz = (o) => (o.padre === null ? o : raiz(cuerdas[o.padre]));
function describir(o, s) {
  const c = o.c;
  const quien = o.nivel > 1 ? `Subsidiaria de la colgante ${esc(raiz(o).c.n)}`
    : VIT ? `${esc(D.filas[o.fila].id)}, colgante ${esc(c.n)}` : esc((c.t ? 'Σ ' : '') + c.e);
  if (RETO) return `<strong>${quien}</strong>: cuenta sus nudos de arriba hacia abajo.`;
  if (c.v == null) return `<strong>${quien}: sin dato</strong> (vacío, no es cero). Color ${esc(c.cn)}.`;
  const v = Math.round(c.v), nd = digitos(v);
  let foco = -1;
  if (s !== undefined) foco = o.P - 1 - Math.floor((s - o.inicio) / o.band);
  const partes = [];
  for (let p = nd - 1; p >= 0; p--) {
    const t = esc(nudoTexto(p, cifra(v, p)));
    partes.push(p === foco ? `<mark>${t}</mark>` : t);
  }
  const nudosTxt = v === 0 ? 'la cuerda queda sin nudos' : partes.join('; ');
  return `<strong>${quien} = ${miles(v)}</strong>. Color ${esc(c.cn)}.<br>Nudos: ${nudosTxt}.`;
}
let sel = null;
function marcar(o, s) {
  const d = s === undefined ? 0.35 : s;
  anillo.position.copy(o.top).addScaledVector(o.dir, d);
  anillo.quaternion.setFromUnitVectors(V(0, 0, 1), o.dir);
  anillo.scale.setScalar(o.r * (VIT ? 2.8 : 2.3));
  anillo.visible = true;
  pedir();
}
function seleccionar(o, s, centrar = false) {
  sel = o;
  marcar(o, TALLER ? undefined : s);
  lectura.innerHTML = describir(o, s);
  if (centrar) {
    const v = o.top.clone().project(camera);
    if (Math.abs(v.x) > 0.8) { st.target.x = o.top.x; aplicar(); }
  }
  if (TALLER) prepararPaso(o);
}
function mover(d) {
  const fl = filas[sel ? sel.fila : 0];
  const i = sel && sel.nivel === 1 ? clamp(sel.i + d, 0, fl.pend.length - 1) : (d > 0 ? 0 : fl.pend.length - 1);
  seleccionar(fl.pend[i], undefined, true);
}
function cambiarFila(d) {
  if (filas.length < 2) return;
  const r = clamp((sel ? sel.fila : 0) + d, 0, filas.length - 1), fl = filas[r];
  seleccionar(fl.pend[Math.min(sel ? sel.i : 0, fl.pend.length - 1)], undefined, true);
}

// ------------------------------------------------------------------ paso a paso (taller)
let paso = null;
const anim = [];
function verNudo(n, visible, animar) {
  const x = nudos[n.kind][n.idx];
  if (visible && animar && !reducido) { anim.push({ m: mNudos[n.kind], x, idx: n.idx, t0: performance.now() }); return; }
  mNudos[n.kind].setMatrixAt(n.idx, M4.compose(x.pos, x.quat, S3.setScalar(visible ? x.sc : 0)));
  mNudos[n.kind].instanceMatrix.needsUpdate = true;
}
function prepararPaso(o) {
  if (!$('paso')) return;
  if (paso && paso.o !== o) paso.o.nudos.forEach((n) => verNudo(n, true, false));
  const v = Math.round(o.c.v ?? 0);
  paso = { o, v, nd: digitos(v), k: digitos(v) };
  $('paso').hidden = false;
  pintarPaso('Pulsa «Empezar de cero» para anudar esta cuerda cifra por cifra.');
}
function pintarPaso(txt) {
  const { v, nd, k } = paso;
  const ds = String(v).padStart(nd, '0').split('');
  $('pasoNum').innerHTML = `${esc(paso.o.c.e)} = ` + ds.map((d, j) => {
    const sep = j > 0 && (nd - j) % 3 === 0 ? '.' : '';
    return `${sep}<span class="${j === k - 1 ? 'activa' : j < k ? 'hecha' : ''}">${d}</span>`;
  }).join('');
  $('pasoTxt').textContent = txt;
  $('p-ant').disabled = k === 0;
  $('p-sig').disabled = k >= nd;
}
function irPaso(k) {
  const { o, v, nd } = paso;
  const antes = paso.k;
  paso.k = clamp(k, 0, nd);
  const limite = nd - paso.k;
  o.nudos.forEach((n) => verNudo(n, n.p >= limite, n.p >= limite && n.p < nd - antes));
  pedir();
  if (paso.k === 0) { anillo.visible = false; pintarPaso('La cuerda empieza sin nudos. Cada cifra irá a su altura: arriba las más grandes, abajo las unidades.'); return; }
  const p = nd - paso.k, d = cifra(v, p);
  marcar(o, o.inicio + (o.P - 1 - p) * o.band + o.band / 2);
  const fin = paso.k === nd ? ` Listo: ${miles(v)} queda anudado.` : '';
  pintarPaso((v === 0 ? 'El cero no lleva nudos: la cuerda queda vacía.' : nudoTexto(p, d).replace(/^./, (c) => c.toUpperCase()) + '.') + fin);
}
boton('p-cero', () => paso && irPaso(0));
boton('p-ant', () => paso && irPaso(paso.k - 1));
boton('p-sig', () => paso && irPaso(paso.k + 1));
boton('p-todo', () => paso && irPaso(paso.nd));

// ------------------------------------------------------------------ dibujo a pedido
let pendiente = false, listo = false;
function pedir() { if (!pendiente) { pendiente = true; requestAnimationFrame(dibujar); } }
function dibujar(t) {
  pendiente = false;
  if (hover && !punteros.size) {
    const h = elegir(hover.x, hover.y);
    if (h && !TALLER) { lectura.innerHTML = describir(h.o, h.s); marcar(h.o, h.s); }
    lienzo.style.cursor = h ? 'pointer' : '';
    hover = null;
  }
  for (let j = anim.length - 1; j >= 0; j--) {
    const a = anim[j], u = Math.min(1, (t - a.t0) / 320), e = 1 - (1 - u) ** 3;
    a.m.setMatrixAt(a.idx, M4.compose(a.x.pos, a.x.quat, S3.setScalar(a.x.sc * Math.max(0.001, e))));
    a.m.instanceMatrix.needsUpdate = true;
    if (u >= 1) anim.splice(j, 1);
  }
  renderer.render(scene, camera);
  if (anim.length) pedir();
}
new ResizeObserver(() => {
  const w = lienzo.clientWidth, h = lienzo.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  if (!listo) { listo = true; encuadre(); if (TALLER && filas[0].pend.length) seleccionar(filas[0].pend[0]); }
  pedir();
}).observe(lienzo);
