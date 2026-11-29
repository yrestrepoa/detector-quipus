// Motor de la página continua: índice en la cuerda, escenario fijo y montaje de visuales.
const D = JSON.parse(document.getElementById('datos').textContent);
const raiz = document.getElementById('cuerda');
const MARGEN = 16;
const ESCRITORIO = matchMedia('(min-width: 900px)');
const QUIETO = matchMedia('(prefers-reduced-motion: reduce)');
const NUDOS = {
  simple: '<circle class="cu-n" cx="10" cy="15" r="7"/>',
  largo: '<rect class="cu-n" x="3.5" y="2" width="13" height="26" rx="6.5"/>'
    + '<path class="cu-v" d="M5.8 8.6l8.4 2.6M5.8 13l8.4 2.6M5.8 17.4l8.4 2.6"/>',
  ocho: '<circle class="cu-n" cx="10" cy="9.4" r="5.8"/><circle class="cu-n" cx="10" cy="20.6" r="5.8"/>',
  sub: '<path class="cu-s" d="M11 3c3 3 6 6 6 24"/><circle class="cu-n" cx="16.6" cy="16" r="4.2"/>',
};

let marco = null;
try { marco = window.parent !== window ? window.frameElement : null; } catch { marco = null; }
const padre = marco ? window.parent : null;
const hoja = document.head.appendChild(document.createElement('style')).sheet;

const secs = [];
const tramos = [];
const montados = new Map();
let nav = null, fijo = null, movFijo = null;
let actual = null, enEscenario = null, tEsc = 0, tRed = 0;
let movil = !ESCRITORIO.matches, pendiente = false, scroller = null, cabecera = null, altoVisto = 0;

globalThis.Cuerda = { ir };

function el(tag, clase) {
  const e = document.createElement(tag);
  if (clase) e.className = clase;
  return e;
}

function llamar(f) {
  try { return f(); } catch (e) { console.error(e); }
}

function regla(sel) {
  return { regla: hoja.cssRules[hoja.insertRule(sel + '{}', hoja.cssRules.length)], y: 0 };
}

function mover(m, y) {
  if (Math.abs(y - m.y) < 0.1) return;
  m.y = y;
  m.regla.style.transform = y ? `translateY(${y}px)` : '';
}

const limitar = (v, max) => Math.max(0, Math.min(v, max));
const titulo = (r) => r.titulo?.textContent.trim() || r.s.corto || r.s.id;
const enLinea = (r) => r.s.visual && (movil || r.s.ancho);

function nudo(lista, id, texto, forma) {
  const li = el('li'), a = el('a', 'cu-nudo'), rotulo = el('span', 'cu-rotulo');
  a.href = '#' + id;
  a.innerHTML = `<svg viewBox="0 0 20 30" aria-hidden="true" focusable="false">${NUDOS[forma] ?? NUDOS.simple}</svg>`;
  rotulo.textContent = texto;
  a.append(rotulo);
  li.append(a);
  lista.append(li);
  return a;
}

function nuevoTramo(cuerpo) {
  const t = { el: el('div', 'cu-tramo'), textos: el('div', 'cu-textos'), col: el('div', 'cu-col-esc'),
              esc: el('div', 'cu-escenario') };
  t.el.dataset.n = tramos.length;
  t.esc.setAttribute('role', 'region');
  t.col.append(t.esc);
  t.el.append(t.textos, t.col);
  cuerpo.append(t.el);
  t.mov = regla(`.cu-tramo[data-n="${tramos.length}"] .cu-escenario`);
  tramos.push(t);
  return t;
}

function armar() {
  desmontarTodo();
  clearTimeout(tEsc);
  while (hoja.cssRules.length) hoja.deleteRule(0);
  secs.length = tramos.length = 0;
  actual = enEscenario = null;
  const lista = [...(globalThis.SECCIONES ?? [])].sort((a, b) => a.orden - b.orden);
  const pagina = el('div', marco ? 'cu-pagina' : 'cu-pagina cu-propio');
  const ol = el('ol', 'cu-nudos'), cuerpo = el('div', 'cu-cuerpo');
  nav = el('nav', 'cu-indice');
  nav.setAttribute('aria-label', 'Secciones');
  fijo = el('div', 'cu-fijo');
  movFijo = regla('.cu-fijo');
  fijo.append(ol);
  nav.append(fijo);
  pagina.append(nav, cuerpo);
  raiz.replaceChildren(pagina);
  let tramo = null;
  for (const s of lista) {
    const r = { s, el: el('section', 'cu-seccion'), texto: el('div', 'cu-texto'), linea: el('div', 'cu-linea'),
                tramo: null };
    r.el.id = s.id;
    r.el.append(r.texto, r.linea);
    if (s.ancho) {
      r.el.classList.add('cu-ancho');
      cuerpo.append(r.el);
      tramo = null;
    } else {
      tramo ??= nuevoTramo(cuerpo);
      tramo.textos.append(r.el);
      r.tramo = tramo;
    }
    llamar(() => s.texto?.(r.texto, D));
    r.titulo = r.texto.querySelector('h1, h2, h3');
    if (r.titulo) {
      r.titulo.id ||= 'cu-t-' + s.id;
      r.el.setAttribute('aria-labelledby', r.titulo.id);
    } else {
      r.el.setAttribute('aria-label', s.corto ?? s.id);
    }
    r.enlace = nudo(ol, s.id, s.corto ?? s.id, s.nudo);
    secs.push(r);
  }
  if (D.metodo !== false) nudo(ol, 'metodo', 'Método', 'sub').parentElement.className = 'cu-sub';
  ol.addEventListener('click', (e) => {
    const a = e.target.closest('a.cu-nudo');
    if (!a) return;
    e.preventDefault();
    ir(a.getAttribute('href').slice(1));
  });
}

function montar(cont, r) {
  desmontar(cont);
  const caja = el('div', 'cu-caja');
  cont.append(caja);
  const reg = { r, caja, limpiar: null, vivo: true, ancho: cont.clientWidth };
  montados.set(cont, reg);
  const guardar = (f) => {
    if (typeof f !== 'function') return;
    if (reg.vivo) reg.limpiar = f;
    else llamar(f);
  };
  const v = llamar(() => r.s.visual(caja, D));
  if (typeof v?.then === 'function') v.then(guardar, (e) => console.error(e));
  else guardar(v);
}

function desmontar(cont) {
  const reg = montados.get(cont);
  if (!reg) return;
  montados.delete(cont);
  reg.vivo = false;
  if (reg.limpiar) llamar(reg.limpiar);
  reg.caja.remove();
}

function desmontarTodo() {
  for (const cont of [...montados.keys()]) desmontar(cont);
}

function ponerEscenario(r) {
  if (r === enEscenario) return;
  enEscenario = r;
  for (const t of tramos) {
    const activo = t === r.tramo;
    if (!activo) desmontar(t.esc);
    t.esc.classList.toggle('cu-oculto', !activo);
    if (activo) t.esc.setAttribute('aria-label', titulo(r));
    else t.esc.removeAttribute('aria-label');
  }
  if (r.tramo) {
    if (r.s.visual) montar(r.tramo.esc, r);
    else desmontar(r.tramo.esc);
  }
}

function activar(r) {
  actual?.enlace.removeAttribute('aria-current');
  r.enlace.setAttribute('aria-current', 'step');
  actual = r;
  if (movil) return;
  clearTimeout(tEsc);
  if (enEscenario) tEsc = setTimeout(() => ponerEscenario(actual), 160);
  else ponerEscenario(r);
}

function buscarScroller() {
  for (let n = marco.parentElement; n; n = n.parentElement) {
    const o = padre.getComputedStyle(n).overflowY;
    if ((o === 'auto' || o === 'scroll' || o === 'overlay') && n.scrollHeight > n.clientHeight) return n;
  }
  return padre.document.scrollingElement;
}

function geometria() {
  if (!marco) return { desfase: 0, arriba: 0, alto: innerHeight };
  scroller ??= buscarScroller();
  let arriba = 0, abajo = padre.innerHeight;
  if (scroller !== padre.document.scrollingElement) {
    const b = scroller.getBoundingClientRect();
    arriba = Math.max(arriba, b.top);
    abajo = Math.min(abajo, b.bottom);
  }
  if (!cabecera?.isConnected) cabecera = padre.document.querySelector('[data-testid="stHeader"]');
  if (cabecera) arriba = Math.max(arriba, Math.min(cabecera.getBoundingClientRect().bottom, abajo));
  return { desfase: marco.getBoundingClientRect().top - arriba, arriba, alto: Math.max(1, abajo - arriba) };
}

function programar() {
  if (pendiente) return;
  pendiente = true;
  requestAnimationFrame(cuadro);
}

function cuadro() {
  pendiente = false;
  if (!secs.length) return;
  const g = geometria();
  const linea = g.alto * 0.4;
  let activa = secs[0];
  for (const r of secs) {
    if (r.el.getBoundingClientRect().top + g.desfase > linea) break;
    activa = r;
  }
  const cerca = [];
  for (const r of secs) {
    if (!enLinea(r) || montados.has(r.linea)) continue;
    const b = r.linea.getBoundingClientRect();
    if (b.top + g.desfase < g.alto * 2.5 && b.bottom + g.desfase > -g.alto * 1.5) cerca.push(r);
  }
  const yFijo = marco ? pegado(fijo, nav, movFijo, 0, g) : 0;
  const yEsc = marco && !movil ? tramos.map((t) => pegado(t.esc, t.col, t.mov, MARGEN, g)) : [];

  const alto = Math.round(g.alto);
  if (alto !== altoVisto) {
    altoVisto = alto;
    document.documentElement.style.setProperty('--cu-vis', alto + 'px');
  }
  if (marco) {
    mover(movFijo, yFijo);
    yEsc.forEach((y, i) => mover(tramos[i].mov, y));
  }
  if (activa !== actual) activar(activa);
  for (const r of cerca) montar(r.linea, r);
  if (cerca.length) programar();
}

function pegado(elem, cont, m, tope, g) {
  const e = elem.getBoundingClientRect(), c = cont.getBoundingClientRect();
  const base = e.top - m.y;
  return limitar(tope - (base + g.desfase), c.bottom - base - e.height);
}

function desplazar(dy) {
  const behavior = QUIETO.matches ? 'auto' : 'smooth';
  (marco ? (scroller ??= buscarScroller()) : window).scrollBy({ top: dy, behavior });
}

function enfocar(e) {
  if (!e.hasAttribute('tabindex')) e.setAttribute('tabindex', '-1');
  e.focus({ preventScroll: true });
}

async function ir(id) {
  const r = secs.find((x) => x.s.id === id);
  const m = r ? null : (marco ? padre.document : document).getElementById(id);
  if (!r && !m) {
    const vista = D.otras?.[id];
    const b = vista && marco && [...padre.document.querySelectorAll('button')].find((x) => x.textContent.trim() === vista);
    if (b) {
      b.scrollIntoView({ block: 'start' });
      b.click();
    }
    return;
  }
  for (const o of secs) {
    if (o === r) break;
    if (enLinea(o) && !montados.has(o.linea)) montar(o.linea, o);
  }
  for (let i = 0; marco && i < 20 && document.documentElement.scrollHeight > innerHeight + 1; i++) {
    await new Promise(requestAnimationFrame);
  }
  if (r) {
    desplazar(r.el.getBoundingClientRect().top + geometria().desfase);
    enfocar(r.titulo ?? r.el);
  } else {
    desplazar(m.getBoundingClientRect().top - geometria().arriba - MARGEN);
    enfocar(m);
  }
}

function cambiarModo() {
  movil = !ESCRITORIO.matches;
  clearTimeout(tEsc);
  desmontarTodo();
  enEscenario = null;
  if (!movil && actual) ponerEscenario(actual);
  programar();
}

function redimensionar() {
  if (marco) scroller = null;
  programar();
  clearTimeout(tRed);
  tRed = setTimeout(() => {
    for (const [cont, reg] of [...montados]) if (Math.abs(cont.clientWidth - reg.ancho) > 1) montar(cont, reg.r);
    programar();
  }, 200);
}

function alDesplazar(e) {
  const t = e.target;
  if (t === padre.document) scroller = padre.document.scrollingElement;
  else if (t.contains?.(marco)) scroller = t;
  else return;
  programar();
}

armar();
programar();
new ResizeObserver(programar).observe(raiz);
addEventListener('resize', redimensionar);
ESCRITORIO.addEventListener('change', cambiarModo);
addEventListener('load', () => {
  if ((globalThis.SECCIONES?.length ?? 0) === secs.length) return;
  armar();
  programar();
});
if (marco) {
  const ctl = new AbortController();
  padre.addEventListener('scroll', alDesplazar, { capture: true, passive: true, signal: ctl.signal });
  padre.addEventListener('resize', redimensionar, { signal: ctl.signal });
  addEventListener('pagehide', () => ctl.abort());
} else {
  addEventListener('scroll', programar, { passive: true });
}
