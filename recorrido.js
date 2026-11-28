// recorrido.js — Recorrido guiado en cinco pasos. Lee los datos de <script id="datos">; los textos con cifras
// vienen armados desde Python (resultados/*.csv), aquí sólo se dibuja y se responde a la interacción.
const D = JSON.parse(document.getElementById('datos').textContent);
const $ = (id) => document.getElementById(id);
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;
const NS = 'http://www.w3.org/2000/svg';
const C = { hollin: '#24201C', cochinilla: '#9E2A3A', anil: '#1F3B5C', vellon: '#8A8172', tinta2: '#57514A',
  claro: '#D3D1C8', algodon: '#F4F4F0', principal: '#8A6A48' };
const LUGAR = ['unidades', 'decenas', 'centenas', 'millares'];
const visual = $('visual'), tip = $('tip');
let paso = 0;

function num(x, n = 0) {
  const [e, d] = Number(x).toFixed(n).split('.');
  return e.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (d ? ',' + d : '');
}
function el(tag, attrs, padre) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (padre) padre.appendChild(e);
  return e;
}
function txt(padre, x, y, t, attrs = {}) {
  const e = el('text', { x, y, 'font-size': 13, fill: C.tinta2, ...attrs }, padre);
  e.textContent = t;
  return e;
}
function lienzo(H, etiqueta) {
  visual.innerHTML = '';
  const W = Math.max(300, visual.clientWidth);
  const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'img', 'aria-label': etiqueta }, visual);
  return { svg, W };
}
function decir(html) { tip.innerHTML = html; }
function activar(nodo, f) {
  nodo.addEventListener('pointerenter', f);
  nodo.addEventListener('click', f);
  nodo.addEventListener('focus', f);
  nodo.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); f(); } });
}
function leer(v) {
  const partes = [];
  for (let p = 3; p >= 0; p--) {
    if (v < 10 ** p && !(p === 0 && v === 0)) continue;
    const d = Math.floor(v / 10 ** p) % 10;
    if (!d) partes.push(`nada en las ${LUGAR[p]}`);
    else if (p) partes.push(`${d} nudo${d > 1 ? 's' : ''} en las ${LUGAR[p]}`);
    else partes.push(d === 1 ? 'un nudo en ocho en las unidades' : `un nudo largo de ${d} vueltas en las unidades`);
  }
  return partes.join(', ');
}

// ------------------------------------------------------------------ pasos 1 y 2: las cuerdas de Huánuco
function cuerdas(svg, W, y0, alto, onCuerda) {
  const cs = D.cuerdas, x0 = 82, sp = (W - x0 - 12) / cs.length;
  const grosor = Math.min(7, sp * 0.34), rk = Math.min(5.5, sp * 0.24);
  el('line', { x1: x0 - 18, y1: y0, x2: W - 6, y2: y0, stroke: C.principal, 'stroke-width': 8, 'stroke-linecap': 'round' }, svg);
  const banda = (alto - 40) / 3;
  const ys = { 2: y0 + 30 + banda * 0.5, 1: y0 + 30 + banda * 1.5, 0: y0 + 30 + banda * 2.5 };
  for (const p of [2, 1, 0]) {
    el('line', { x1: x0 - 6, x2: W - 8, y1: ys[p], y2: ys[p], stroke: C.claro }, svg);
    txt(svg, x0 - 10, ys[p] + 4, LUGAR[p], { 'text-anchor': 'end', 'font-size': 12 });
  }
  return cs.map((c, i) => {
    const x = x0 + sp * (i + 0.5);
    const g = el('g', { class: 'cuerda', tabindex: 0, role: 'button', 'aria-label': `Cuerda ${c.n}: ${c.v}` }, svg);
    el('rect', { x: x - sp / 2, y: y0, width: sp, height: alto + 22, fill: 'transparent' }, g);
    if (c.claro) el('line', { x1: x, x2: x, y1: y0 + 4, y2: y0 + alto, stroke: C.vellon, 'stroke-width': grosor + 2, 'stroke-linecap': 'round' }, g);
    el('line', { x1: x, x2: x, y1: y0 + 4, y2: y0 + alto, stroke: c.hex, 'stroke-width': grosor, 'stroke-linecap': 'round' }, g);
    for (const p of [2, 1]) {
      const d = Math.floor(c.v / 10 ** p) % 10;
      for (let j = 0; j < d; j++) {
        el('circle', { cx: x, cy: ys[p] + (j - (d - 1) / 2) * rk * 2.15, r: rk, fill: c.hex, stroke: C.hollin, 'stroke-width': 1.1 }, g);
      }
    }
    txt(g, x, y0 + alto + 17, c.n, { 'text-anchor': 'middle', 'font-size': 11 });
    activar(g, () => onCuerda(c, g));
    return { c, g, x, sp };
  });
}
function resaltar(svg, grupos) {
  svg.classList.toggle('atenuar', grupos.length > 0);
  svg.querySelectorAll('.cuerda').forEach((g) => g.classList.toggle('activa', grupos.includes(g)));
}
const leerCuerda = (svg) => (c, g) => {
  resaltar(svg, [g]);
  decir(`<strong>Cuerda ${c.n} = ${num(c.v)}</strong>: ${leer(c.v)}.`);
};

function paso1() {
  const { svg, W } = lienzo(400, 'Las quince cuerdas del tramo local de Huánuco, con sus nudos');
  cuerdas(svg, W, 30, 330, leerCuerda(svg));
  decir('Toca o pasa el cursor sobre una cuerda para leer su número.');
}

function paso2() {
  const { svg, W } = lienzo(440, 'Las seis categorías del tramo local de Huánuco y sus proporciones');
  const y0 = 58, alto = 300;
  const cs = cuerdas(svg, W, y0, alto, leerCuerda(svg));
  const total = D.categorias.reduce((s, k) => s + k.sub, 0);
  let xb = 82;
  const barW = W - 82 - 12, yb = y0 + alto + 34;
  D.categorias.forEach((k, m) => {
    const mias = cs.filter((o) => o.c.n >= k.a && o.c.n <= k.b);
    const a = mias[0].x - mias[0].sp * 0.42, b = mias[mias.length - 1].x + mias[0].sp * 0.42;
    const g = el('g', { class: 'grupo', tabindex: 0, role: 'button', 'aria-label': `${k.nombre}: ${k.sub}` }, svg);
    el('path', { d: `M${a} ${y0 - 8}V${y0 - 18}H${b}V${y0 - 8}`, fill: 'none', stroke: C.hollin, 'stroke-width': 1.6 }, g);
    txt(g, (a + b) / 2, y0 - 25, String(m + 1), { 'text-anchor': 'middle', 'font-weight': 600, fill: C.hollin });
    const w = (barW * k.sub) / total;
    el('rect', { x: xb + 1, y: yb, width: Math.max(1, w - 2), height: 24, fill: k.hex, stroke: k.claro ? C.vellon : 'none' }, g);
    if (w > 38) txt(g, xb + w / 2, yb + 16, `${num((100 * k.sub) / total)} %`, { 'text-anchor': 'middle', 'font-weight': 600, fill: k.claro ? C.hollin : '#fff' });
    el('rect', { x: a, y: y0 - 38, width: b - a, height: 32, fill: 'transparent' }, g);
    xb += w;
    activar(g, () => {
      resaltar(svg, mias.map((o) => o.g));
      decir(`<strong>${m + 1}. ${k.nombre}</strong>: cuerdas ${k.a}–${k.b}, suman ${num(k.sub)}, el ${num((100 * k.sub) / total, 1)} % del tramo.`);
    });
  });
  decir('Toca un número (1 a 6) o una parte de la barra para ver qué cuerdas forman cada grupo.');
}

// ------------------------------------------------------------------ paso 3: la búsqueda
function paso3() {
  const H = 360, { svg, W } = lienzo(H, 'Distancia de cada ficha comparable a la huella de Huánuco');
  const F = D.fichas, dmax = Math.ceil(Math.max(...F.map((f) => f.D)) * 10) / 10;
  const x0 = 24, x1 = W - 24, sx = (d) => x0 + ((x1 - x0) * d) / dmax, base = H - 64;
  const tot = D.embudo.total, ok = D.embudo.comparables;
  const xc = x0 + ((x1 - x0) * (tot - ok)) / tot;
  el('rect', { x: x0, y: 8, width: xc - x0 - 2, height: 26, fill: C.claro }, svg);
  el('rect', { x: xc, y: 8, width: x1 - xc, height: 26, fill: C.cochinilla }, svg);
  txt(svg, x0 + 8, 26, `${num(tot - ok)} fichas sin la estructura mínima`, { fill: C.hollin, 'font-size': 12 });
  txt(svg, x1 - 6, 26, `${ok}`, { fill: '#fff', 'font-weight': 600, 'text-anchor': 'end' });
  txt(svg, x1, 50, `${ok} comparables, en la regla de abajo`, { 'text-anchor': 'end', 'font-size': 12 });
  el('rect', { x: sx(0), y: 64, width: sx(D.delta) - sx(0), height: base - 64, fill: C.anil, 'fill-opacity': 0.1 }, svg);
  txt(svg, sx(0) + 4, 80, 'zona de Huánuco', { fill: C.anil, 'font-weight': 600, 'font-size': 12 });
  el('line', { x1: x0, x2: x1, y1: base, y2: base, stroke: C.hollin }, svg);
  for (let t = 0; t <= dmax + 1e-9; t += 0.1) {
    el('line', { x1: sx(t), x2: sx(t), y1: base, y2: base + 5, stroke: C.hollin }, svg);
    txt(svg, sx(t), base + 19, num(t, 1), { 'text-anchor': 'middle', 'font-size': 11 });
  }
  txt(svg, (x0 + x1) / 2, base + 40, 'distancia a la huella de Huánuco (0 = igual)', { 'text-anchor': 'middle', 'font-size': 12 });
  el('path', { d: `M${sx(0)} ${base - 16}l7 7-7 7-7-7z`, fill: C.anil }, svg);
  const r = 5, puestos = [];
  [...F].sort((a, b) => a.D - b.D).forEach((f, i) => {
    const x = sx(f.D);
    const nivel = puestos.filter((p) => Math.abs(p - x) < 2 * r + 1).length;
    puestos.push(x);
    const c = el('circle', { cx: x, cy: base - r - 2 - nivel * (2 * r + 1), r, fill: C.cochinilla, stroke: C.algodon,
      'stroke-width': 1.5, class: 'punto', tabindex: 0, role: 'button', 'aria-label': `${f.q}: D ${num(f.D, 3)}`,
      style: reducido ? '' : `animation-delay:${i * 12}ms` }, svg);
    activar(c, () => {
      svg.querySelectorAll('.punto').forEach((p) => p.classList.toggle('activa', p === c));
      decir(`<strong>${f.q}</strong> (${f.prov}), ficha ${f.f}: distancia ${num(f.D, 3)}. ` +
        (f.D <= D.delta ? 'Entra en la zona de Huánuco.' : `Queda fuera de la zona (hasta ${num(D.delta, 2)}).`));
    });
  });
  decir('Cada punto rojo es una ficha del corpus; el rombo azul es Huánuco. Toca un punto para ver cuál es.');
}

// ------------------------------------------------------------------ paso 4: mezclar
const mez = { tipo: 'A', k: 0 };
function paso4() {
  const seq = D.nulos[mez.tipo], real = D.real[mez.tipo];
  const lo = Math.min(real, ...seq), hi = Math.max(real, ...seq);
  const cols = Array.from({ length: hi - lo + 1 }, (_, i) => lo + i);
  const maxc = Math.max(...cols.map((v) => seq.filter((s) => s === v).length));
  const W0 = Math.max(300, visual.clientWidth), sep = 20;
  const colw = (W0 - 32 - sep * (cols.length - 1)) / cols.length;
  const d = Math.min(8, Math.sqrt((colw * 230) / maxc)), porFila = Math.max(1, Math.floor(colw / d));
  const filas = Math.ceil(maxc / porFila), yc = 156, yk = yc + 34, H = yk + filas * d + 30;
  const { svg, W } = lienzo(H, 'Mezclas al azar: cuántas piezas parecidas a Huánuco encuentra cada una');

  const cs = D.cuerdas, mx0 = Math.max(24, W / 2 - 170), msp = Math.min(22, (W - 2 * mx0) / cs.length);
  el('line', { x1: mx0 - 8, x2: mx0 + msp * cs.length + 8, y1: 20, y2: 20, stroke: C.principal, 'stroke-width': 6, 'stroke-linecap': 'round' }, svg);
  const orden = cs.map((_, i) => i);
  const mini = cs.map((c, i) => {
    const g = el('g', { class: 'mini' }, svg);
    if (c.claro) el('line', { x1: 0, x2: 0, y1: 24, y2: 96, stroke: C.vellon, 'stroke-width': 6, 'stroke-linecap': 'round' }, g);
    el('line', { x1: 0, x2: 0, y1: 24, y2: 96, stroke: c.hex, 'stroke-width': 4.5, 'stroke-linecap': 'round' }, g);
    g.style.transform = `translateX(${mx0 + msp * (i + 0.5)}px)`;
    return g;
  });
  const mezclarMini = () => {
    for (let i = orden.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [orden[i], orden[j]] = [orden[j], orden[i]]; }
    mini.forEach((g, i) => { g.style.transform = `translateX(${mx0 + msp * (orden.indexOf(i) + 0.5)}px)`; });
  };
  txt(svg, W / 2, 118, 'Una mezcla: las mismas cuerdas, en otro orden', { 'text-anchor': 'middle', 'font-size': 12 });

  el('line', { x1: 16, x2: W - 16, y1: yc, y2: yc, stroke: C.hollin, 'stroke-width': 5, 'stroke-linecap': 'round' }, svg);
  const xcol = (v) => 16 + (v - lo) * (colw + sep);
  const nom = (v) => `${v} ${v === 1 ? 'pieza' : 'piezas'}`;
  const cuentaTxt = {};
  cols.forEach((v) => {
    txt(svg, xcol(v), yc + 22, nom(v), { 'font-size': 12 });
    cuentaTxt[v] = txt(svg, xcol(v), yk + 14, '0', { 'font-size': 12, 'font-weight': 600, fill: C.hollin });
  });
  el('circle', { cx: xcol(real) + 5, cy: yc, r: 7, fill: C.cochinilla, stroke: C.algodon, 'stroke-width': 2 }, svg);
  txt(svg, xcol(real) + 16, yc - 10, `orden real: ${nom(real)}`, { 'font-weight': 600, fill: C.hollin });
  const nudos = el('g', {}, svg), lleno = {};
  cols.forEach((v) => { lleno[v] = 0; });
  const poner = (v) => {
    const i = lleno[v]++;
    el('circle', { cx: xcol(v) + (i % porFila) * d + d / 2, cy: yk + Math.floor(i / porFila) * d + d / 2, r: d * 0.38, fill: C.vellon }, nudos);
    cuentaTxt[v].setAttribute('y', yk + Math.ceil(lleno[v] / porFila) * d + 16);
    cuentaTxt[v].textContent = String(lleno[v]);
  };
  for (let i = 0; i < mez.k; i++) poner(seq[i]);
  const informar = () => {
    if (!mez.k) { decir('Pulsa «Mezclar una vez» y mira dónde cae cada mezcla.'); return; }
    const iguala = seq.slice(0, mez.k).filter((s) => s >= real).length, ult = seq[mez.k - 1];
    decir(`Mezcla ${num(mez.k)} de ${num(seq.length)}: encontró ${nom(ult)}. Hasta ahora, en ${num(iguala)} de ${num(mez.k)} ` +
      `mezclas el azar iguala o supera al orden real (${nom(real)}).` + (mez.k === seq.length ? ` ${D.cierre[mez.tipo]}` : ''));
  };
  informar();
  const avanzar = (n) => {
    const fin = Math.min(seq.length, mez.k + n);
    mezclarMini();
    if (reducido || n <= 10) { while (mez.k < fin) poner(seq[mez.k++]); informar(); return; }
    const lote = Math.ceil((fin - mez.k) / 40);
    const paso_ = () => {
      const t = Math.min(fin, mez.k + lote);
      while (mez.k < t) poner(seq[mez.k++]);
      informar();
      if (mez.k < fin) requestAnimationFrame(paso_);
    };
    requestAnimationFrame(paso_);
  };
  const acc = $('acciones');
  acc.innerHTML = '';
  const boton = (t, f, clase = '') => { const b = document.createElement('button'); b.textContent = t; b.className = clase; b.addEventListener('click', f); acc.appendChild(b); return b; };
  boton('Mezclar una vez', () => avanzar(1), 'primario');
  boton('Mezclar 10', () => avanzar(10));
  boton(`Mezclar las ${num(seq.length)}`, () => avanzar(seq.length));
  boton('Empezar de nuevo', () => { mez.k = 0; paso4(); });
  const sel = document.createElement('div');
  sel.className = 'tipos';
  sel.setAttribute('role', 'group');
  sel.setAttribute('aria-label', 'Cómo mezclar');
  for (const [t, nombre] of D.tipos) {
    const b = document.createElement('button');
    b.textContent = nombre;
    b.setAttribute('aria-pressed', String(t === mez.tipo));
    b.addEventListener('click', () => { mez.tipo = t; mez.k = 0; paso4(); });
    sel.appendChild(b);
  }
  acc.appendChild(sel);
  $('texto').innerHTML = D.pasos[3].texto[mez.tipo];
}

// ------------------------------------------------------------------ paso 5: qué significa
function paso5() {
  visual.innerHTML = '<div class="cuenta">' + D.cuenta.map((f) =>
    `<div class="fila"><span class="cifra">${f[0]}</span><span class="concepto">` +
    (f[2] ? `<span class="marca ${f[2]}"></span>` : '') + `${f[1]}</span></div>`).join('') + '</div>';
  decir('');
}

// ------------------------------------------------------------------ navegación
const PASOS = [paso1, paso2, paso3, paso4, paso5];
function ir(i) {
  paso = Math.max(0, Math.min(PASOS.length - 1, i));
  const p = D.pasos[paso];
  $('n').textContent = `Paso ${paso + 1} de ${PASOS.length}`;
  $('titulo').textContent = p.titulo;
  $('texto').innerHTML = typeof p.texto === 'string' ? p.texto : '';
  $('prueba').textContent = p.prueba || '';
  $('prueba').hidden = !p.prueba;
  $('acciones').innerHTML = '';
  document.querySelectorAll('.pasos button').forEach((b, k) => {
    if (k === paso) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current');
  });
  $('ant').disabled = paso === 0;
  $('sig').textContent = paso === PASOS.length - 1 ? 'Volver al inicio' : 'Siguiente';
  PASOS[paso]();
}
document.querySelectorAll('.pasos button').forEach((b, k) => b.addEventListener('click', () => ir(k)));
$('ant').addEventListener('click', () => ir(paso - 1));
$('sig').addEventListener('click', () => ir(paso === PASOS.length - 1 ? 0 : paso + 1));
document.addEventListener('keydown', (e) => {
  if (e.target.closest && e.target.closest('button, .cuerda, .grupo, .punto')) return;
  if (e.key === 'ArrowRight') ir(paso + 1);
  if (e.key === 'ArrowLeft') ir(paso - 1);
});
let ancho = 0;
new ResizeObserver(() => {
  if (Math.abs(visual.clientWidth - ancho) < 8) return;
  ancho = visual.clientWidth;
  PASOS[paso]();
}).observe(visual);
ir(0);
