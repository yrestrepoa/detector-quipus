// recorrido.js — Las siete secciones del relato de «Una sola cuerda» (ver el contrato de secciones). Las cifras llegan
// en D desde resultados/*.csv; aquí sólo se dibuja y se responde a la interacción.
const D = JSON.parse(document.getElementById('datos').textContent);
const NS = 'http://www.w3.org/2000/svg';
const LUGAR = ['unidades', 'decenas', 'centenas', 'millares'];
const C = { hollin: 'var(--hollin)', tinta2: 'var(--tinta2)', linea: 'var(--linea)', cochinilla: 'var(--cochinilla)',
  anil: 'var(--anil)', vellon: 'var(--vellon)', principal: 'var(--principal)' };
const reducido = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

const CSS = `
.rc-texto{font-size:16px;line-height:1.55;color:var(--hollin);container:rc / inline-size}
.rc-texto .rc-h1{font:600 36px/1.1 Piazzolla,Georgia,serif;letter-spacing:-.005em;margin:0 0 1rem;text-wrap:balance}
.rc-texto .rc-frase{font:500 24px/1.3 Piazzolla,Georgia,serif;margin:0 0 1.25rem;max-width:32ch}
.rc-texto .rc-prueba{font-weight:600;margin:.25rem 0 .9rem}
.rc-prueba span{color:var(--cochinilla)}
.rc-texto .rc-nota{color:var(--tinta2)}
.rc-ayuda,.rc-pie{font-size:14px;color:var(--tinta2)}
.rc-texto :focus-visible,.rc-visual :focus-visible{outline:2px solid var(--cochinilla);outline-offset:2px}
.rc-cifras{list-style:none;margin:0 0 1.25rem;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));
  gap:1rem 1.5rem;max-width:32rem}
.rc-cifras.rc-tres{grid-template-columns:repeat(3,minmax(0,1fr))}
@container rc (min-width:46rem){.rc-cifras{grid-template-columns:repeat(4,minmax(0,1fr));max-width:none}}
.rc-cifras li{display:flex;flex-direction:column;gap:.3rem}
.rc-cifras .rc-cifra{font:500 24px/1 Piazzolla,Georgia,serif;font-variant-numeric:lining-nums proportional-nums}
.rc-cifras .rc-concepto{font-size:14px;line-height:1.35;color:var(--tinta2)}
.rc-marca{display:inline-block;width:.62em;height:.62em;border-radius:50%;margin-right:.4em;vertical-align:.02em}
.rc-m-real{background:var(--cochinilla)}.rc-m-azar{background:var(--vellon)}.rc-m-huanuco{background:var(--anil)}
.rc-acciones{display:flex;flex-wrap:wrap;gap:.5rem;margin:.5rem 0 1rem}
.rc-boton{font:inherit;font-size:14px;line-height:1.2;min-height:40px;padding:.4rem .9rem;border:1px solid var(--vellon);
  border-radius:3px;background:var(--algodon);color:var(--hollin);cursor:pointer}
.rc-boton:hover{border-color:var(--hollin)}
.rc-boton.rc-primario{background:var(--cochinilla);border-color:var(--cochinilla);color:#fff}
.rc-boton[aria-pressed=true]{background:var(--hollin);border-color:var(--hollin);color:var(--algodon)}
.rc-texto .rc-rotulo,.rc-regla label,.rc-huellas legend{font-weight:600;font-size:14px;margin:0 0 .4rem;padding:0}
.rc-tipos{display:flex;flex-wrap:wrap;gap:.4rem}
.rc-limites{border-left:3px solid var(--cochinilla);padding:.15rem 0 .15rem 1rem;margin:1.25rem 0}
.rc-texto .rc-limites p{margin:0 0 .5rem;line-height:1.45}
.rc-regla{display:flex;flex-direction:column;gap:.35rem;margin:.5rem 0 1rem;max-width:28rem}
.rc-regla output{font:500 36px/1 Piazzolla,Georgia,serif;font-variant-numeric:lining-nums}
.rc-regla input{width:100%;min-height:32px;margin:0;accent-color:var(--cochinilla)}
.rc-huellas{border:0;padding:0;margin:0 0 1.25rem}
.rc-chips{display:flex;flex-wrap:wrap;gap:.4rem}
.rc-chip{position:relative;display:inline-flex}
.rc-chip input{position:absolute;inset:0;margin:0;opacity:0;cursor:pointer}
.rc-chip span{display:inline-flex;align-items:center;min-height:36px;padding:.3rem .9rem;border:1px solid var(--vellon);
  border-radius:999px;font-size:14px;background:var(--algodon);color:var(--hollin)}
.rc-chip input:checked+span{background:var(--hollin);border-color:var(--hollin);color:var(--algodon)}
.rc-chip input:focus-visible+span{outline:2px solid var(--cochinilla);outline-offset:2px}
.rc-texto .rc-viva{min-height:6.2em}
.rc-visual{font-family:Archivo,system-ui,sans-serif;color:var(--hollin)}
.rc-svg{display:block;width:100%;height:auto;overflow:visible;font-family:Archivo,system-ui,sans-serif}
.rc-svg [tabindex]{outline:none;cursor:pointer}
.rc-svg.rc-atenuar .rc-cuerda:not(.rc-activa),.rc-svg.rc-con-grupo .rc-grupo:not(.rc-activa) .rc-barra{opacity:.25}
.rc-halo{paint-order:stroke;stroke:var(--algodon);stroke-width:4px;stroke-linejoin:round}
.rc-cuerda:focus-visible .rc-hit,.rc-grupo:focus-visible .rc-hit{stroke:var(--cochinilla);stroke-width:2}
.rc-punto{fill:var(--cochinilla);stroke:var(--algodon);stroke-width:1.5}
.rc-punto:focus-visible,.rc-punto.rc-activa{stroke:var(--hollin);stroke-width:3}
.rc-lectura{min-height:3.2em;margin:.6rem 0 0;font-size:16px;line-height:1.45}
.rc-leyenda{display:flex;flex-wrap:wrap;gap:.3rem 1.2rem;margin:0 0 .5rem;font-size:14px;color:var(--tinta2)}
.rc-pie{margin:.5rem 0 0;line-height:1.45}
.rc-cuenta{list-style:none;margin:0;padding:.5rem 0;display:grid;grid-template-columns:max-content minmax(0,1fr);gap:1.25rem 1rem}
.rc-cuenta li{display:grid;grid-column:1/-1;grid-template-columns:subgrid;align-items:baseline}
.rc-cuenta .rc-cifra{font:500 36px/1 Piazzolla,Georgia,serif;font-variant-numeric:lining-nums proportional-nums}
.rc-cuenta .rc-concepto{font-size:16px;line-height:1.35;color:var(--tinta2);max-width:32ch}
@media (prefers-reduced-motion:no-preference){
  .rc-mini{transition:transform .45s ease}
  .rc-punto{animation:rc-caer .45s ease-out both}
}
@keyframes rc-caer{from{opacity:0;transform:translateY(-14px)}}
`;
if (!document.getElementById('estilos-rc')) {
  const s = document.createElement('style');
  s.id = 'estilos-rc';
  s.textContent = CSS;
  document.head.appendChild(s);
}

// ------------------------------------------------------------------ utilidades
function num(x, n = 0) {
  const [e, d] = Number(x).toFixed(n).split('.');
  return e.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (d ? ',' + d : '');
}
const piezas = (n) => `${num(n)} ${n === 1 ? 'pieza' : 'piezas'}`;
const lista = (xs) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} y ${xs.at(-1)}`);

function el(tag, attrs, padre) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) {
    const v = attrs[k];
    if (typeof v === 'string' && v.startsWith('var(')) e.style.setProperty(k, v);
    else e.setAttribute(k, v);
  }
  if (padre) padre.appendChild(e);
  return e;
}
function txt(padre, x, y, t, attrs = {}) {
  const e = el('text', { x, y, 'font-size': 13, fill: C.tinta2, ...attrs }, padre);
  e.textContent = t;
  return e;
}
function nodo(tag, clase, html, padre) {
  const e = document.createElement(tag);
  if (clase) e.className = clase;
  if (html) e.innerHTML = html;
  if (padre) padre.appendChild(e);
  return e;
}
function boton(padre, t, f, clase = '') {
  const b = nodo('button', `rc-boton ${clase}`.trim(), null, padre);
  b.type = 'button';
  b.textContent = t;
  b.addEventListener('click', f);
  return b;
}
const prueba = (padre, t) => nodo('p', 'rc-prueba', `<span>Pruébalo:</span> ${t}`, padre);
function activar(n, f, signal) {
  for (const ev of ['pointerenter', 'click', 'focus']) n.addEventListener(ev, f, { signal });
  n.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); f(); }
  }, { signal });
}
const ancho = (esc) => {
  const s = getComputedStyle(esc), relleno = parseFloat(s.paddingLeft) + parseFloat(s.paddingRight);
  return Math.max(240, Math.floor(esc.getBoundingClientRect().width - relleno - esc.offsetWidth + esc.clientWidth));
};

// Prepara un visual: vacía el escenario, crea el lienzo SVG y la línea de lectura, y devuelve la limpieza.
function lienzo(esc, W, H, etiqueta, rol = 'group') {
  esc.replaceChildren();
  const ac = new AbortController();
  const caja = nodo('div', 'rc-visual', null, esc);
  const svg = el('svg', { class: 'rc-svg', viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: rol, 'aria-label': etiqueta }, caja);
  const lectura = nodo('p', 'rc-lectura', null, caja);
  lectura.setAttribute('aria-live', 'polite');
  return { svg, lectura, signal: ac.signal, fin: () => { ac.abort(); esc.replaceChildren(); } };
}

function cifras(clase) {
  const ul = nodo('ul', clase);
  for (const [cifra, concepto, marca] of D.cifras) {
    const li = nodo('li', null, null, ul);
    nodo('span', 'rc-cifra', null, li).textContent = cifra;
    const c = nodo('span', 'rc-concepto', null, li);
    if (marca) nodo('span', `rc-marca rc-m-${marca}`, null, c).setAttribute('aria-hidden', 'true');
    c.append(concepto);
  }
  return ul;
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

// ------------------------------------------------------------------ las cuerdas de Huánuco (secciones quipu y huella)
function cuerdas(svg, W, y0, alto, onCuerda, signal) {
  const cs = D.cuerdas, x0 = 78, sp = (W - x0 - 12) / cs.length;
  const grosor = Math.min(7, sp * 0.34), rk = Math.min(5.5, sp * 0.24);
  el('line', { x1: x0 - 18, y1: y0, x2: W - 6, y2: y0, stroke: C.principal, 'stroke-width': 8, 'stroke-linecap': 'round' }, svg);
  const banda = (alto - 40) / 3;
  const ys = { 2: y0 + 30 + banda * 0.5, 1: y0 + 30 + banda * 1.5, 0: y0 + 30 + banda * 2.5 };
  for (const p of [2, 1, 0]) {
    el('line', { x1: x0 - 6, x2: W - 8, y1: ys[p], y2: ys[p], stroke: C.linea }, svg);
    txt(svg, x0 - 10, ys[p] + 4, LUGAR[p], { 'text-anchor': 'end', 'font-size': 12 });
  }
  return cs.map((c, i) => {
    const x = x0 + sp * (i + 0.5);
    const g = el('g', { class: 'rc-cuerda', tabindex: 0, role: 'button', 'aria-label': `Cuerda ${c.n}: ${num(c.v)}` }, svg);
    el('rect', { class: 'rc-hit', x: x - sp / 2, y: y0, width: sp, height: alto + 22, fill: 'transparent' }, g);
    if (c.claro) el('line', { x1: x, x2: x, y1: y0 + 4, y2: y0 + alto, stroke: C.vellon, 'stroke-width': grosor + 2, 'stroke-linecap': 'round' }, g);
    el('line', { x1: x, x2: x, y1: y0 + 4, y2: y0 + alto, stroke: c.hex, 'stroke-width': grosor, 'stroke-linecap': 'round' }, g);
    for (const p of [2, 1]) {
      const d = Math.floor(c.v / 10 ** p) % 10;
      for (let j = 0; j < d; j++) {
        el('circle', { cx: x, cy: ys[p] + (j - (d - 1) / 2) * rk * 2.15, r: rk, fill: c.hex, stroke: C.hollin, 'stroke-width': 1.1 }, g);
      }
    }
    txt(g, x, y0 + alto + 17, c.n, { 'text-anchor': 'middle', 'font-size': 12 });
    activar(g, () => onCuerda(c, g), signal);
    return { c, g, x, sp };
  });
}
function resaltar(svg, grupos, grupo = null) {
  svg.classList.toggle('rc-atenuar', grupos.length > 0);
  svg.classList.toggle('rc-con-grupo', Boolean(grupo));
  svg.querySelectorAll('.rc-cuerda').forEach((g) => g.classList.toggle('rc-activa', grupos.includes(g)));
  svg.querySelectorAll('.rc-grupo').forEach((g) => g.classList.toggle('rc-activa', g === grupo));
}
const leerCuerda = (v) => (c, g) => {
  resaltar(v.svg, [g]);
  v.lectura.innerHTML = `<strong>Cuerda ${c.n} = ${num(c.v)}</strong>: ${leer(c.v)}.`;
};
const tramo = `${D.cuerdas.length} cuerdas (de la ${D.cuerdas[0].n} a la ${D.cuerdas.at(-1).n})`;

// ------------------------------------------------------------------ 1. la pregunta
function seccionPregunta() {
  const sustituto = async (c) => { c.textContent = 'vitrina 3D'; return { destruir() { c.textContent = ''; } }; };
  const ks = D.categorias;
  const resumen = `Ficha de Huánuco (${D.huanuco3d.id}) en 3D. En color, las cuerdas ${ks[0].a} a ${ks.at(-1).b}, en seis ` +
    'grupos numerados del 1 al 6; el resto en gris.';
  return {
    id: 'pregunta', orden: 10, corto: 'La pregunta', nudo: 'largo', ancho: false,
    texto(cont) {
      const t = nodo('div', 'rc-texto', null, cont);
      nodo('h1', 'rc-h1', null, t).textContent = '¿Coincidencia real o casual?';
      nodo('p', 'rc-frase', null, t).textContent = D.frase;
      t.appendChild(cifras('rc-cifras'));
      const nota = nodo('p', 'rc-nota', `Es un resultado ${D.p.A < 0.05 ? 'positivo' : 'negativo'} para Huánuco. Lo que el ` +
        'corpus sí tiene de regular, y los límites que conviene leer antes de citarlo, <a href="#respuesta">están en «La respuesta»</a>.', t);
      nota.querySelector('a').addEventListener('click', (e) => {
        if (!globalThis.Cuerda) return;
        e.preventDefault();
        globalThis.Cuerda.ir('respuesta');
      });
      prueba(t, 'gira el quipu de Huánuco y toca una cuerda para leer su valor.');
    },
    visual(esc) {
      esc.replaceChildren();
      const caja = nodo('div', 'rc-visual', null, esc);
      const montar = globalThis.montarVitrina ?? sustituto;
      const v = montar(caja, { modo: 'vitrina', filas: [D.huanuco3d], resumen, alto: ancho(esc) < 600 ? 420 : 560 });
      return () => { caja.remove(); v.then((x) => x.destruir()); };
    },
  };
}

// ------------------------------------------------------------------ 2. el quipu
function seccionQuipu() {
  return {
    id: 'quipu', orden: 20, corto: 'El quipu', nudo: 'simple', ancho: false,
    texto(cont) {
      const t = nodo('div', 'rc-texto', '<h2>Un quipu guarda números en nudos</h2>' +
        '<p>Los quipus son cuerdas de algodón o de lana con nudos, con las que se llevaban cuentas en los Andes. Cada ' +
        'cuerda guarda un número: los nudos de arriba valen más (centenas) y los de abajo, menos. El color ayuda a ' +
        'separar temas.</p>' +
        `<p>Estas son ${tramo} de la ficha de Huánuco, la reconstrucción de un registro de 1549.</p>`, cont);
      prueba(t, 'toca una cuerda y lee su número.');
    },
    visual(esc) {
      const W = ancho(esc), alto = W < 520 ? 270 : 330;
      const v = lienzo(esc, W, alto + 60, `Las ${tramo} de la ficha de Huánuco, con sus nudos`);
      cuerdas(v.svg, W, 24, alto, leerCuerda(v), v.signal);
      v.lectura.textContent = 'Toca o pasa el cursor sobre una cuerda para leer su número.';
      return v.fin;
    },
  };
}

// ------------------------------------------------------------------ 3. la huella
function seccionHuella() {
  const ks = D.categorias, total = ks.reduce((s, k) => s + k.sub, 0);
  return {
    id: 'huella', orden: 30, corto: 'La huella', nudo: 'simple', ancho: false,
    texto(cont) {
      const t = nodo('div', 'rc-texto', '<h2>La huella de Huánuco: seis grupos</h2>' +
        '<p>En 1549, los chupaychos de Huánuco declararon sus servicios al Inca. La reconstrucción del hackatón ordena ' +
        `estas cuerdas en seis grupos de colores alternos, que suman ${num(total)}.</p>` +
        '<p>No buscamos las mismas cifras sino las mismas proporciones: la barra de colores es esa huella.</p>', cont);
      prueba(t, 'toca un grupo o una parte de la barra para ver sus cuerdas.');
    },
    visual(esc) {
      const W = ancho(esc), alto = W < 520 ? 260 : 300, y0 = 58, yb = y0 + alto + 34;
      const v = lienzo(esc, W, yb + 50, 'Los seis grupos de la ficha de Huánuco y la proporción de cada uno en el total');
      const cs = cuerdas(v.svg, W, y0, alto, leerCuerda(v), v.signal);
      const barW = W - 78 - 12;
      let xb = 78;
      ks.forEach((k, m) => {
        const mias = cs.filter((o) => o.c.n >= k.a && o.c.n <= k.b);
        const a = mias[0].x - mias[0].sp * 0.42, b = mias.at(-1).x + mias[0].sp * 0.42;
        const pct = (100 * k.sub) / total, w = (barW * k.sub) / total;
        const g = el('g', { class: 'rc-grupo', tabindex: 0, role: 'button', 'aria-label': `Grupo ${m + 1}, ${k.nombre}: ${num(k.sub)}` }, v.svg);
        el('path', { d: `M${a} ${y0 - 8}V${y0 - 18}H${b}V${y0 - 8}`, fill: 'none', stroke: C.hollin, 'stroke-width': 1.6 }, g);
        txt(g, (a + b) / 2, y0 - 25, String(m + 1), { 'text-anchor': 'middle', 'font-weight': 600, fill: C.hollin });
        const barra = el('g', { class: 'rc-barra' }, g);
        el('rect', { x: xb + 1, y: yb, width: Math.max(1, w - 2), height: 24, fill: k.hex, stroke: k.claro ? C.vellon : 'none' }, barra);
        if (w > 40) txt(barra, xb + w / 2, yb + 16, `${num(pct)} %`, { 'text-anchor': 'middle', 'font-weight': 600, fill: k.claro ? C.hollin : '#fff' });
        el('rect', { class: 'rc-hit', x: a, y: y0 - 40, width: b - a, height: 34, fill: 'transparent' }, g);
        el('rect', { x: xb, y: yb - 2, width: w, height: 28, fill: 'transparent' }, g);
        xb += w;
        activar(g, () => {
          resaltar(v.svg, mias.map((o) => o.g), g);
          v.lectura.innerHTML = `<strong>${m + 1}. ${k.nombre}</strong>: ${k.a === k.b ? `cuerda ${k.a}` : `cuerdas ${k.a} a ${k.b}`}, ` +
            `suman ${num(k.sub)}, el ${num(pct, 1)} % del tramo.`;
        }, v.signal);
      });
      txt(v.svg, 78, yb + 44, 'la huella: cuánto pesa cada grupo en el total', { 'font-size': 12 });
      v.lectura.textContent = 'Toca un número (1 a 6) o una parte de la barra para ver qué cuerdas forman cada grupo.';
      return v.fin;
    },
  };
}

// ------------------------------------------------------------------ 4. la búsqueda
function seccionBusqueda() {
  const F = [...D.fichas].sort((a, b) => a.D - b.D), tot = D.embudo.total, ok = D.embudo.comparables;
  const cercanas = [...new Set(F.map((f) => f.q))].slice(0, 3);
  const zona = `distancia hasta ${num(D.delta, 2)}`;
  return {
    id: 'busqueda', orden: 40, corto: 'La búsqueda', nudo: 'simple', ancho: false,
    texto(cont) {
      const r = D.real.A;
      const t = nodo('div', 'rc-texto', `<h2>Buscamos la huella en ${num(D.n_piezas)} quipus</h2>` +
        `<p>Medimos qué tan lejos queda cada ficha de la huella, de 0 (igual) a 1. Sólo ${num(ok)} de ${num(tot)} fichas ` +
        'tienen seis grupos de colores alternos sin vacíos y se pueden comparar.</p>' +
        (r === 0 ? `<p>Ninguna entra en la zona de Huánuco (${zona}). Las más cercanas, ${lista(cercanas)}, quedan justo afuera.</p>`
          : `<p>${r === 1 ? 'Una pieza entra' : `${num(r)} piezas entran`} en la zona de Huánuco (${zona}).</p>`), cont);
      prueba(t, 'toca un punto para ver qué quipu es.');
    },
    visual(esc) {
      const W = ancho(esc), dmax = Math.ceil(F.at(-1).D * 10) / 10;
      const x0 = 24, x1 = W - 24, sx = (d) => x0 + ((x1 - x0) * d) / dmax, r = 5.5, pila = 2 * r + 1;
      const ultimo = [];
      const niveles = F.map((f) => {
        const x = sx(f.D);
        let n = 0;
        while (ultimo[n] !== undefined && x - ultimo[n] < pila) n++;
        ultimo[n] = x;
        return n;
      });
      const alto = Math.max(110, 44 + (Math.max(...niveles) + 1) * pila), base = 64 + alto;
      const v = lienzo(esc, W, base + 50, `Distancia de cada una de las ${num(ok)} fichas comparables a la huella de Huánuco`);
      const svg = v.svg, xc = x0 + ((x1 - x0) * (tot - ok)) / tot;
      el('rect', { x: x0, y: 8, width: xc - x0 - 2, height: 26, fill: C.linea }, svg);
      el('rect', { x: xc, y: 8, width: x1 - xc, height: 26, fill: C.cochinilla }, svg);
      txt(svg, x0 + 8, 26, `${num(tot - ok)} fichas sin la estructura mínima`, { fill: C.hollin, 'font-size': 12 });
      txt(svg, x1 - 5, 26, num(ok), { fill: '#fff', 'font-weight': 600, 'text-anchor': 'end' });
      txt(svg, x1, 52, `${num(ok)} comparables, en la regla de abajo`, { 'text-anchor': 'end', 'font-size': 12 });
      el('rect', { x: sx(0), y: 64, width: sx(D.delta) - sx(0), height: alto, fill: C.anil, 'fill-opacity': 0.1 }, svg);
      txt(svg, sx(0) + 4, 80, 'zona de Huánuco', { fill: C.anil, 'font-weight': 600, 'font-size': 12 });
      el('line', { x1: x0, x2: x1, y1: base, y2: base, stroke: C.hollin }, svg);
      for (let t = 0; t <= dmax + 1e-9; t += 0.1) {
        el('line', { x1: sx(t), x2: sx(t), y1: base, y2: base + 5, stroke: C.hollin }, svg);
        txt(svg, sx(t), base + 19, num(t, 1), { 'text-anchor': 'middle', 'font-size': 12 });
      }
      txt(svg, (x0 + x1) / 2, base + 40, 'distancia a la huella de Huánuco (0 = igual)', { 'text-anchor': 'middle', 'font-size': 12 });
      el('path', { d: `M${sx(0)} ${base - 16}l7 7-7 7-7-7z`, fill: C.anil }, svg);
      const elegir = (i) => {
        const f = F[i];
        puntos.forEach((p, j) => { p.classList.toggle('rc-activa', j === i); p.setAttribute('tabindex', j === i ? 0 : -1); });
        v.lectura.innerHTML = `<strong>${f.q}</strong> (${f.prov}), ficha ${f.f}: distancia ${num(f.D, 3)}. ` +
          (f.D <= D.delta ? 'Entra en la zona de Huánuco.' : `Queda fuera de la zona (hasta ${num(D.delta, 2)}).`);
      };
      const teclas = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 };
      const puntos = F.map((f, i) => {
        const c = el('circle', { cx: sx(f.D), cy: base - r - 2 - niveles[i] * pila, r, class: 'rc-punto', tabindex: i ? -1 : 0,
          role: 'button', 'aria-label': `${f.q}, ficha ${f.f}: distancia ${num(f.D, 3)}` }, svg);
        c.style.animationDelay = `${i * 12}ms`;
        activar(c, () => elegir(i), v.signal);
        c.addEventListener('keydown', (e) => {
          const j = e.key === 'Home' ? 0 : e.key === 'End' ? F.length - 1 : teclas[e.key] ? i + teclas[e.key] : -1;
          if (j < 0 || j >= F.length) return;
          e.preventDefault();
          puntos[j].focus();
          elegir(j);
        }, { signal: v.signal });
        return c;
      });
      v.lectura.textContent = 'Cada punto rojo es una ficha comparable; el rombo azul, a la izquierda, es Huánuco. ' +
        'Toca un punto para ver cuál es; con el teclado, las flechas pasan de un punto a otro.';
      return v.fin;
    },
  };
}

// ------------------------------------------------------------------ 5. el azar
const mez = { tipo: 'A', k: 0 };
let parrafoAzar = null, botonesTipo = [], vistaAzar = null, animAzar = 0;
const TEXTO_AZAR = {
  A: '<p>Desordenamos las cuerdas dentro de cada ficha (cada cuerda se lleva su valor y su color) y repetimos la ' +
     'búsqueda. Si el parecido con Huánuco fuera real, el orden verdadero encontraría más piezas que casi todas las mezclas.</p>',
  B: '<p>Ahora los colores quedan en su sitio y sólo se mezclan los valores entre cuerdas del mismo color: una prueba más ' +
     'exigente.</p>',
  '2B': '<p>La regla original del hackatón: dos bloques seguidos de 2.000 ±10 %, con el mismo tipo de mezcla. Sirve de ' +
        'comparación.</p>',
};
const nombreTipo = (t) => D.tipos.find((x) => x[0] === t)[1];

function dibujarAzar(esc) {
  const seq = D.nulos[mez.tipo], real = D.real[mez.tipo], M = seq.length;
  const lo = Math.min(real, ...seq), hi = Math.max(real, ...seq);
  const cols = Array.from({ length: hi - lo + 1 }, (_, i) => lo + i);
  const total = cols.map(() => 0);
  seq.forEach((s) => total[s - lo]++);
  const maxc = Math.max(...total), W = ancho(esc), sep = 20;
  const colw = (W - 32 - sep * (cols.length - 1)) / cols.length;
  const d = Math.min(8, Math.sqrt((colw * 230) / maxc)), porFila = Math.max(1, Math.floor(colw / d));
  const yc = 156, yk = yc + 34, H = yk + Math.ceil(maxc / porFila) * d + 30;
  const v = lienzo(esc, W, H, `Mezclas al azar con «${nombreTipo(mez.tipo)}»: cuántas piezas parecidas a Huánuco ` +
    'encuentra cada mezcla', 'img');
  const svg = v.svg;

  const cs = D.cuerdas, mx0 = Math.max(24, W / 2 - 170), msp = Math.min(22, (W - 2 * mx0) / cs.length);
  el('line', { x1: mx0 - 8, x2: mx0 + msp * cs.length + 8, y1: 20, y2: 20, stroke: C.principal, 'stroke-width': 6, 'stroke-linecap': 'round' }, svg);
  const orden = cs.map((_, i) => i);
  const mini = cs.map((c, i) => {
    const g = el('g', { class: 'rc-mini' }, svg);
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
  const xcol = (s) => 16 + (s - lo) * (colw + sep);
  const cuentaTxt = cols.map((s) => {
    txt(svg, xcol(s), yc + 22, piezas(s), { 'font-size': 12 });
    return txt(svg, xcol(s), yk + 14, '0', { 'font-size': 12, 'font-weight': 600, fill: C.hollin });
  });
  el('circle', { cx: xcol(real) + 5, cy: yc, r: 7, fill: C.cochinilla, stroke: 'var(--algodon)', 'stroke-width': 2 }, svg);
  const izq = xcol(real) + 160 > W;
  txt(svg, izq ? xcol(real) - 6 : xcol(real) + 16, yc - 12, `orden real: ${piezas(real)}`,
    { 'font-weight': 600, fill: C.hollin, 'text-anchor': izq ? 'end' : 'start' });

  const nudos = el('g', {}, svg), lleno = cols.map(() => 0);
  let hechos = 0;
  const poner = (s) => {
    const c = s - lo, i = lleno[c]++;
    el('circle', { cx: xcol(s) + (i % porFila) * d + d / 2, cy: yk + Math.floor(i / porFila) * d + d / 2, r: d * 0.38, fill: C.vellon }, nudos);
    cuentaTxt[c].setAttribute('y', yk + Math.ceil(lleno[c] / porFila) * d + 16);
    cuentaTxt[c].textContent = num(lleno[c]);
  };
  const informar = () => {
    const k = hechos;
    if (!k) { v.lectura.textContent = 'Pulsa «Mezclar una vez» y mira dónde cae cada mezcla.'; return; }
    const iguala = seq.slice(0, k).filter((s) => s >= real).length, t = mez.tipo;
    let msg = `Mezcla ${num(k)} de ${num(M)}: encontró ${piezas(seq[k - 1])}. Hasta ahora, en ${num(iguala)} de ${num(k)} ` +
      `mezclas el azar iguala o supera al orden real (${piezas(real)}).`;
    if (k === M) {
      msg += ` Con las ${num(M)} mezclas, el azar encuentra ${num(D.media[t], 2)} en promedio (IC 95 %: ${D.ic[t][0]}–\u2060${D.ic[t][1]}); ` +
        `valor p = ${num(D.p[t], 3)}. ${D.p[t] < 0.05 ? 'El orden real supera al azar.' : 'El orden real no supera al azar.'}`;
    }
    v.lectura.textContent = msg;
  };
  const hasta = (k, ocupado = false) => {
    while (hechos < k) poner(seq[hechos++]);
    if (ocupado) v.lectura.setAttribute('aria-busy', 'true'); else v.lectura.removeAttribute('aria-busy');
    informar();
  };
  hasta(mez.k);
  vistaAzar = { esc, hasta, mezclarMini, fin: v.fin };
}

function avanzar(n) {
  const fin = Math.min(D.nulos[mez.tipo].length, mez.k + n);
  cancelAnimationFrame(animAzar);
  vistaAzar?.mezclarMini();
  if (reducido() || n <= 10) {
    mez.k = fin;
    vistaAzar?.hasta(mez.k);
    return;
  }
  const lote = Math.ceil((fin - mez.k) / 40);
  const paso = () => {
    mez.k = Math.min(fin, mez.k + lote);
    vistaAzar?.hasta(mez.k, mez.k < fin);
    if (mez.k < fin) animAzar = requestAnimationFrame(paso);
  };
  animAzar = requestAnimationFrame(paso);
}

function cambiarMezcla(t) {
  cancelAnimationFrame(animAzar);
  mez.tipo = t;
  mez.k = 0;
  if (parrafoAzar) parrafoAzar.innerHTML = TEXTO_AZAR[t];
  botonesTipo.forEach(([tp, b]) => b.setAttribute('aria-pressed', String(tp === t)));
  if (vistaAzar) dibujarAzar(vistaAzar.esc);
}

function seccionAzar() {
  return {
    id: 'azar', orden: 50, corto: 'El azar', nudo: 'simple', ancho: false,
    texto(cont) {
      const t = nodo('div', 'rc-texto', '<h2>¿Y si fuera casualidad? Mezclemos</h2>', cont);
      parrafoAzar = nodo('div', null, TEXTO_AZAR[mez.tipo], t);
      nodo('p', null, `Cada nudo gris es una de las ${num(D.M)} mezclas que hizo la prueba.`, t);
      prueba(t, 'mezcla una vez, luego todas, y mira dónde queda el orden real.');
      const acc = nodo('div', 'rc-acciones', null, t);
      boton(acc, 'Mezclar una vez', () => avanzar(1), 'rc-primario');
      boton(acc, 'Mezclar 10', () => avanzar(10));
      boton(acc, `Mezclar las ${num(D.M)}`, () => avanzar(D.M));
      boton(acc, 'Empezar de nuevo', () => cambiarMezcla(mez.tipo));
      nodo('p', 'rc-rotulo', 'Cómo mezclar', t).id = 'rc-tipos-rotulo';
      const sel = nodo('div', 'rc-tipos', null, t);
      sel.setAttribute('role', 'group');
      sel.setAttribute('aria-labelledby', 'rc-tipos-rotulo');
      botonesTipo = D.tipos.map(([tp, nombre]) => {
        const b = boton(sel, nombre, () => cambiarMezcla(tp));
        b.setAttribute('aria-pressed', String(tp === mez.tipo));
        return [tp, b];
      });
    },
    visual(esc) {
      dibujarAzar(esc);
      return () => {
        if (vistaAzar?.esc !== esc) return;
        vistaAzar.fin();
        vistaAzar = null;
      };
    },
  };
}

// ------------------------------------------------------------------ 6. ¿y si aflojamos la regla?
const PERFILES = [['Huánuco', 'Huánuco', 'la huella de Huánuco'], ['plano', 'Plana', 'la huella plana'],
  ['invertido', 'Invertida', 'la huella invertida'], ['creciente', 'Creciente', 'la huella creciente']].filter(([k]) => D.aflojar[k]);
const afl = { perfil: 'Huánuco', i: Math.max(0, D.aflojar['Huánuco'].findIndex((r) => Math.abs(r[0] - D.delta) < 1e-9)) };
const planaSiempre = D.aflojar.plano.every((r) => r[5] < 0.05);
const YMAX = Math.ceil((Math.max(...Object.values(D.aflojar).flat().flatMap((r) => [r[1], r[4]])) + 1) / 5) * 5;
let ctlAflojar = null, vistaAflojar = null;
const fila = (pf, i) => { const r = D.aflojar[pf][i]; return { d: r[0], real: r[1], media: r[2], lo: r[3], hi: r[4], p: r[5] }; };
const nombrePerfil = (pf) => PERFILES.find(([k]) => k === pf)[2];

function lecturaAflojar() {
  const r = fila(afl.perfil, afl.i), pl = fila('plano', afl.i), nombre = nombrePerfil(afl.perfil);
  const t = `Con δ = ${num(r.d, 2)}, el orden real encuentra ${piezas(r.real)} con ${nombre}; las mezclas, ${num(r.media, 2)} en promedio. `;
  if (afl.perfil === 'plano') {
    return t + (r.p < 0.05 ? 'Supera al azar' : 'No supera al azar') +
      (planaSiempre ? ' con cualquier umbral: el corpus tiene tramos de valores parecidos.' : '.');
  }
  const plana = `${piezas(pl.real)} frente a ${num(pl.media, 2)} al azar`;
  if (r.p >= 0.05) {
    return t + `No supera al azar. Con el mismo umbral, la huella plana, que no tiene nada de Huánuco, encuentra ${plana}` +
      (pl.p < 0.05 ? ' y sí lo supera.' : '.');
  }
  return t + (pl.p < 0.05
    ? `Supera al azar, pero la huella plana, que no tiene nada de Huánuco, también lo supera: ${plana}. Lo que se detecta no es propio de ${nombre}.`
    : `Supera al azar, y la huella plana no: ${plana}.`);
}

function actualizarAflojar() {
  if (!ctlAflojar) return;
  const r = fila(afl.perfil, afl.i), q = (s) => ctlAflojar.querySelector(s);
  q('output').textContent = num(r.d, 2);
  q('input[type=range]').setAttribute('aria-valuetext', num(r.d, 2));
  q('[data-c=real]').textContent = num(r.real);
  q('[data-c=media]').textContent = num(r.media, 2);
  q('[data-c=p]').textContent = num(r.p, 3);
  q('.rc-viva').textContent = lecturaAflojar();
  if (vistaAflojar) dibujarAflojar(vistaAflojar.esc);
}

function dibujarAflojar(esc) {
  esc.replaceChildren();
  const W = ancho(esc), H = W < 520 ? 250 : 300, m = { l: 34, r: 14, t: 22, b: 42 };
  const filas = D.aflojar[afl.perfil].map((_, i) => fila(afl.perfil, i)), sel = filas[afl.i];
  const d0 = filas[0].d, d1 = filas.at(-1).d;
  const x = (d) => m.l + ((d - d0) / (d1 - d0)) * (W - m.l - m.r);
  const y = (n) => H - m.b - (n / YMAX) * (H - m.t - m.b);
  const caja = nodo('div', 'rc-visual', null, esc);
  nodo('p', 'rc-leyenda', '<span><span class="rc-marca rc-m-real" aria-hidden="true"></span>orden real</span>' +
    '<span><span class="rc-marca rc-m-azar" aria-hidden="true"></span>azar: media e IC 95 %</span>' +
    '<span><span class="rc-marca rc-m-huanuco" aria-hidden="true"></span>umbral calibrado</span>', caja);
  const svg = el('svg', { class: 'rc-svg', viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'img',
    'aria-label': `Piezas encontradas según el umbral δ con ${nombrePerfil(afl.perfil)}: orden real y azar (media e IC 95 %)` }, caja);
  for (let n = 0; n <= YMAX; n += 10) {
    el('line', { x1: m.l, x2: W - m.r, y1: y(n), y2: y(n), stroke: C.linea }, svg);
    txt(svg, m.l - 6, y(n) + 4, String(n), { 'text-anchor': 'end', 'font-size': 12 });
  }
  txt(svg, m.l - 6, 12, 'piezas', { 'font-size': 12 });
  for (let d = d0; d <= d1 + 1e-9; d += 0.05) txt(svg, x(d), H - m.b + 18, num(d, 2), { 'text-anchor': 'middle', 'font-size': 12 });
  txt(svg, (m.l + W - m.r) / 2, H - 6, 'umbral δ', { 'text-anchor': 'middle', 'font-size': 12 });
  const banda = filas.map((f) => `${x(f.d)},${y(f.hi)}`).concat([...filas].reverse().map((f) => `${x(f.d)},${y(f.lo)}`));
  el('polygon', { points: banda.join(' '), fill: C.vellon, 'fill-opacity': 0.22 }, svg);
  el('polyline', { points: filas.map((f) => `${x(f.d)},${y(f.media)}`).join(' '), fill: 'none', stroke: C.vellon, 'stroke-width': 2 }, svg);
  el('line', { x1: x(D.delta), x2: x(D.delta), y1: m.t, y2: H - m.b, stroke: C.anil, 'stroke-width': 1.5, 'stroke-dasharray': '4 4' }, svg);
  el('polyline', { points: filas.map((f) => `${x(f.d)},${y(f.real)}`).join(' '), fill: 'none', stroke: C.cochinilla, 'stroke-width': 2.5 }, svg);
  el('line', { x1: x(sel.d), x2: x(sel.d), y1: m.t, y2: H - m.b, stroke: C.hollin, 'stroke-width': 1 }, svg);
  txt(svg, x(D.delta) + 5, m.t + 10, 'calibrado', { class: 'rc-halo', fill: C.anil, 'font-weight': 600, 'font-size': 12 });
  el('circle', { cx: x(sel.d), cy: y(sel.media), r: 4.5, fill: C.vellon }, svg);
  el('circle', { cx: x(sel.d), cy: y(sel.real), r: 6, fill: C.cochinilla, stroke: 'var(--algodon)', 'stroke-width': 1.5 }, svg);
  txt(svg, W - m.r, y(filas.at(-1).real) - 8, 'orden real', { 'text-anchor': 'end', fill: C.hollin, 'font-weight': 600, 'font-size': 12 });
  const inv = lista(D.categorias.map((k) => num(k.sub)).reverse());
  nodo('p', 'rc-pie', `Cifras de resultados/r6_resumen.csv, con «${nombreTipo('A')}» y ${num(D.M)} mezclas. La huella ` +
    `plana tiene seis partes iguales; la invertida, ${inv}; la creciente, de 1 a 6.`, caja);
  vistaAflojar = { esc };
}

function seccionAflojar() {
  const filas = D.aflojar[afl.perfil], d0 = filas[0][0], d1 = filas.at(-1)[0];
  const primera = filas.find((r) => r[5] < 0.05);
  return {
    id: 'aflojar', orden: 60, corto: 'Regla floja', nudo: 'simple', ancho: false,
    texto(cont) {
      const t = nodo('div', 'rc-texto', '<h2>¿Y si aflojamos la regla?</h2>' +
        '<p>Con un umbral más laxo, más fichas cuentan como «parecidas». La pregunta es si aparecen más que al azar, y si ' +
        'pasa lo mismo con huellas que no tienen nada de Huánuco.</p>' +
        '<p>Elegir el umbral después de mirar los resultados es el atajo que permite encontrar casi cualquier relación. ' +
        `Nuestro δ = ${num(D.delta, 2)} se calibró sólo con la ficha de Huánuco, antes de mirar el corpus` +
        (planaSiempre ? '. La huella plana supera al azar con cualquier umbral: el corpus tiene tramos de valores parecidos, ' +
          'pero esa regularidad no es una firma de Huánuco.</p>' : '.</p>'), cont);
      prueba(t, primera ? `sube el umbral hasta ${num(primera[0], 2)} y compara Huánuco con la huella plana.`
        : 'mueve el umbral y cambia de huella.');
      ctlAflojar = nodo('div', null, '<div class="rc-regla"><label for="rc-delta">Umbral de parecido δ</label>' +
        '<output for="rc-delta"></output>' +
        `<input id="rc-delta" type="range" min="0" max="${filas.length - 1}" step="1" value="${afl.i}" aria-describedby="rc-delta-ayuda">` +
        `<span id="rc-delta-ayuda" class="rc-ayuda">De ${num(d0, 2)} (estricto) a ${num(d1, 2)} (laxo). El calibrado con ` +
        `Huánuco es ${num(D.delta, 2)}.</span></div>` +
        '<fieldset class="rc-huellas"><legend>Huella que se busca</legend><div class="rc-chips">' +
        PERFILES.map(([k, et]) => `<label class="rc-chip"><input type="radio" name="rc-huella" value="${k}"` +
          `${k === afl.perfil ? ' checked' : ''}><span>${et}</span></label>`).join('') + '</div></fieldset>' +
        '<ul class="rc-cifras rc-tres">' +
        '<li><span class="rc-cifra" data-c="real"></span><span class="rc-concepto"><span class="rc-marca rc-m-real" aria-hidden="true"></span>piezas en el orden real</span></li>' +
        '<li><span class="rc-cifra" data-c="media"></span><span class="rc-concepto"><span class="rc-marca rc-m-azar" aria-hidden="true"></span>en promedio al mezclar</span></li>' +
        '<li><span class="rc-cifra" data-c="p"></span><span class="rc-concepto">valor p</span></li></ul>' +
        '<p class="rc-viva" aria-live="polite"></p>', t);
      ctlAflojar.querySelector('input[type=range]').addEventListener('input', (e) => { afl.i = Number(e.target.value); actualizarAflojar(); });
      ctlAflojar.querySelectorAll('input[type=radio]').forEach((x) => x.addEventListener('change', (e) => {
        afl.perfil = e.target.value;
        actualizarAflojar();
      }));
      actualizarAflojar();
    },
    visual(esc) {
      dibujarAflojar(esc);
      return () => {
        if (vistaAflojar?.esc !== esc) return;
        esc.replaceChildren();
        vistaAflojar = null;
      };
    },
  };
}

// ------------------------------------------------------------------ 7. la respuesta
function seccionRespuesta() {
  return {
    id: 'respuesta', orden: 70, corto: 'La respuesta', nudo: 'largo', ancho: false,
    texto(cont) {
      const cp = D.control_positivo.A, P = D.poder;
      const t = nodo('div', 'rc-texto', '<h2>Qué significa</h2>' +
        `<p>El orden real encuentra ${piezas(D.real.A)} parecidas a Huánuco; las mezclas, ${num(D.media.A, 2)} en promedio ` +
        `(valor p = ${num(D.p.A, 3)}). ` + (D.p.A >= 0.05
          ? 'El parecido no supera al azar: lo que se parece a Huánuco en el corpus se explica por coincidencia.'
          : 'El orden real supera al azar.') + '</p>' +
        (cp < 0.05 ? `<p>La prueba sí funciona: reconoce la propia ficha de Huánuco (p = ${num(cp, 3)}). `
          : `<p>La prueba no reconoce la propia ficha de Huánuco (p = ${num(cp, 3)}). `) +
        `Cuando insertamos copias de su huella en fichas reales, la encuentra el ${num(P.total, 1)} % de las veces ` +
        `(${num(P.sola)} % si la copia no se une por color con sus vecinas), frente a ${num(P.sin)} % sin copias.</p>` +
        '<h3>Lo que sí es regularidad</h3><p>El corpus tiene patrones que el azar no produce. Son propios del registro ' +
        'administrativo decimal que describen las fuentes, no exclusivos de Huánuco. Son exploratorios: cada plan se fijó ' +
        'antes de correrlo, pero después del resultado principal.</p>' +
        `<ul>${D.regularidades.map((x) => `<li>${x}</li>`).join('')}</ul>`, cont);
      nodo('div', 'rc-limites', D.limites.map((x) => `<p>${x}</p>`).join(''), t);
      const acc = nodo('div', 'rc-acciones', null, t);
      boton(acc, 'Ver candidatos en 3D', () => globalThis.Cuerda?.ir('candidatos'), 'rc-primario');
      boton(acc, 'Arma tu propio quipu', () => globalThis.Cuerda?.ir('taller'));
    },
    visual(esc) {
      esc.replaceChildren();
      const caja = nodo('div', 'rc-visual', null, esc);
      caja.appendChild(cifras('rc-cuenta'));
      nodo('p', 'rc-pie', `${nombreTipo('A')}, ${num(D.M)} mezclas.`, caja);
      return () => esc.replaceChildren();
    },
  };
}

(globalThis.SECCIONES ??= []).push(seccionPregunta(), seccionQuipu(), seccionHuella(), seccionBusqueda(), seccionAzar(),
  seccionAflojar(), seccionRespuesta());
