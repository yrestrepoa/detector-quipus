// taller3d.js: sección «Tu quipu». Construir un quipu propio o leer uno al azar, todo en el navegador.
const D = JSON.parse(document.getElementById('datos').textContent);
const T = D.taller;
const POS = ['millares', 'centenas', 'decenas', 'unidades'];
const TOPE = 9999, MAX_CUERDAS = 8, ANCHO_MOVIL = 720;
const LETRAS = ['A', 'B', 'C'];
const NIVELES = [[99, 'Fácil (hasta 99)'], [999, 'Medio (hasta 999)'], [9999, 'Difícil (hasta 9.999)']];
const COLOR = new Map(T.colores.map(([nombre, cod, hex]) => [nombre, { cod, hex }]));
const NOMBRE_DE = new Map(T.colores.map(([nombre, cod]) => [cod, nombre]));
const miles = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
const nombreColor = (nombre) => `${nombre.replace(/\s*\(.*\)$/, '').toLowerCase()} (${COLOR.get(nombre).cod})`;
const sustituto = async (c) => { c.textContent = 'vitrina 3D'; return { destruir() { c.textContent = ''; } }; };

function explicar(n) {
  if (n === 0) return '0 → la cuerda queda sin nudos';
  const partes = [];
  let empezo = false;
  [Math.floor(n / 1000), Math.floor(n / 100) % 10, Math.floor(n / 10) % 10, n % 10].forEach((d, i) => {
    empezo ||= d > 0;
    if (!empezo) return;
    const pos = POS[i];
    if (d === 0) partes.push(`${pos}: 0 → espacio vacío`);
    else if (pos !== 'unidades') partes.push(`${pos}: ${d} → ${d} nudo${d > 1 ? 's' : ''} simple${d > 1 ? 's' : ''}`);
    else if (d === 1) partes.push('unidades: 1 → un nudo en forma de ocho');
    else partes.push(`unidades: ${d} → un nudo largo de ${d} vueltas`);
  });
  return partes.join('; ');
}

function el(tag, props = {}, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === 'class') n.className = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? '' : v);
  }
  n.append(...hijos.filter((h) => h != null && h !== false));
  return n;
}

const GLIFOS = {
  simple: '<path d="M7 0v18"/><circle cx="7" cy="9" r="3.4"/>',
  largo: '<path d="M7 0v18M3 4l8 2M3 8l8 2M3 12l8 2"/>',
  ocho: '<path d="M7 0v18"/><circle cx="7" cy="6" r="2.6"/><circle cx="7" cy="12" r="2.6"/>',
};
function glifo(tipo) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 14 18');
  s.setAttribute('aria-hidden', 'true');
  s.setAttribute('class', 'tl-glifo');
  s.innerHTML = GLIFOS[tipo];
  return s;
}
function muestra(nombre) {
  const m = el('span', { class: 'tl-muestra', 'aria-hidden': 'true' });
  m.style.background = COLOR.get(nombre).hex;
  return m;
}

// ------------------------------------------------------------------ estado (sobrevive a un nuevo montaje)
const desdePlantilla = (p) => T.plantillas[p].map(([e, v, color]) => ({ e, v, crudo: String(v), color }));
const nuevoReto = () => LETRAS.map(() => 1 + Math.floor(Math.random() * nivel));
let modo = 'construir';
let plantilla = Object.keys(T.plantillas)[0];
let cuerdas = desdePlantilla(plantilla);
let conTotal = true;
let nombre = 'Mi quipu';
let nivel = NIVELES[0][0];
let reto = nuevoReto();
let resp = ['', '', ''];
let revision = null;

let esc = null, vit = null, gen = 0, reloj = 0, montada = '';

// ------------------------------------------------------------------ vitrina
const fila = (id, cs) => ({
  id, marcas: [],
  cuerdas: cs.map((c, i) => ({ n: String(i + 1), v: c.v, c: [COLOR.get(c.color).hex], cn: nombreColor(c.color),
    e: c.e, t: Boolean(c.t), g: 0 })),
});

function dibujo() {
  const cs = cuerdas.map((c, i) => ({ e: c.e.trim() || `Cuerda ${i + 1}`, v: c.v, color: c.color }));
  const tot = cuerdas.reduce((s, c) => s + c.v, 0);
  if (conTotal && tot <= TOPE) cs.push({ e: 'Total', v: tot, color: NOMBRE_DE.get('W'), t: true });
  return { cs, tot };
}

function opciones() {
  if (modo === 'leer') {
    const cs = reto.map((v, i) => ({ e: `Cuerda ${LETRAS[i]}`, v, color: NOMBRE_DE.get(T.reto_colores[i]) }));
    return { modo: 'reto', filas: [fila('', cs)], resumen: 'Tres cuerdas con nudos: A, B y C. Lee el número de cada una.' };
  }
  const { cs } = dibujo();
  const nom = nombre.trim() || 'Mi quipu';
  return { modo: 'taller', filas: [fila(nom, cs)],
    resumen: `Tu quipu «${nom}» con ${cs.length} cuerdas: ` + cs.map((c) => `${c.e} = ${c.v}`).join('; ') };
}

function programar(ms = 300) {
  clearTimeout(reloj);
  reloj = setTimeout(montar, ms);
}

async function montar() {
  const cont = esc?.querySelector('.tl-vitrina');
  if (!cont) return;
  const op = { ...opciones(), alto: esc.clientWidth < ANCHO_MOVIL ? 440 : 560 };
  const clave = JSON.stringify(op);
  if (clave === montada) return;
  montada = clave;
  const mia = ++gen;
  cont.style.minHeight = `${cont.offsetHeight}px`;
  vit?.destruir();
  vit = null;
  cont.replaceChildren();
  const caja = cont.appendChild(el('div'));
  const v = await (globalThis.montarVitrina ?? sustituto)(caja, op);
  if (mia !== gen) { v.destruir(); caja.remove(); return; }
  vit = v;
  cont.style.minHeight = '';
}

function soltar() {
  clearTimeout(reloj);
  gen++;
  vit?.destruir();
  vit = null;
  montada = '';
}

// ------------------------------------------------------------------ piezas comunes
function reglas(...extra) {
  const regla = (tipo, termino, texto) => el('li', {}, glifo(tipo), el('span', {}, el('strong', {}, termino), texto));
  return el('section', { class: 'tl-reglas', 'aria-labelledby': 'tl-reglas-t' },
    el('h3', { id: 'tl-reglas-t' }, 'Cómo se convierte cada cifra en nudos'),
    el('p', {}, 'Las cifras se leen de arriba (junto a la cuerda principal) hacia abajo: millares, centenas, decenas y unidades.'),
    el('ul', { class: 'tl-normas' },
      regla('simple', 'Nudos simples', ': en millares, centenas y decenas, tantos nudos como la cifra.'),
      regla('largo', 'Nudo largo', ': sólo en las unidades, con tantas vueltas como la cifra (2 a 9).'),
      regla('ocho', 'Nudo en ocho', ': el 1 de las unidades. El cero es un espacio sin nudos.')),
    ...extra);
}

function campoNumero(id, valor) {
  const err = el('p', { id: `${id}-error`, class: 'tl-error', 'aria-live': 'polite' });
  const inp = el('input', { id, type: 'number', min: 0, max: TOPE, step: 1, inputmode: 'numeric', value: valor,
    'aria-describedby': err.id });
  const valido = () => {
    const ok = inp.value !== '' && inp.validity.valid;
    inp.setAttribute('aria-invalid', String(!ok));
    return ok;
  };
  return { inp, err, valido };
}

const obra = (form) => el('div', { class: 'tl-raiz' },
  el('div', { class: 'tl-obra' }, form, el('div', { class: 'tl-vitrina' })));

// ------------------------------------------------------------------ Construir
function vistaConstruir() {
  const lista = el('div', { class: 'tl-cuerdas' });
  const anadir = el('button', { type: 'button', id: 'tl-anadir', class: 'tl-boton' }, 'Añadir cuerda');
  const aviso = el('p', { id: 'tl-total-aviso', class: 'tl-error', 'aria-live': 'polite' });
  const lineas = el('ul', { class: 'tl-lineas' });

  function actualizar() {
    const { cs, tot } = dibujo();
    aviso.textContent = conTotal && tot > TOPE
      ? 'El total pasa de 9.999 y no cabe en una cuerda de este taller: no la dibujo.' : '';
    lineas.replaceChildren(...cs.map((c) => el('li', {}, muestra(c.color),
      el('span', {}, el('strong', {}, `${c.e} = ${miles(c.v)}`), `: ${explicar(c.v)}`))));
    programar();
  }

  function filaCuerda(c, i) {
    const et = el('input', { id: `tl-et-${i}`, type: 'text', maxlength: 18, value: c.e, autocomplete: 'off' });
    et.addEventListener('input', () => { c.e = et.value; actualizar(); });

    const { inp: num, err, valido } = campoNumero(`tl-va-${i}`, c.crudo);
    const revisar = () => {
      const ok = valido();
      if (ok) c.v = Number(num.value);
      err.textContent = ok ? '' : `Escribe un número entero de 0 a 9.999. Tu quipu sigue mostrando ${miles(c.v)}.`;
    };
    num.addEventListener('input', () => { c.crudo = num.value; revisar(); actualizar(); });
    revisar();

    const sw = muestra(c.color);
    const sel = el('select', { id: `tl-co-${i}` }, ...T.colores.map(([n]) => el('option', { value: n }, n)));
    sel.value = c.color;
    sel.addEventListener('change', () => { c.color = sel.value; sw.style.background = COLOR.get(c.color).hex; actualizar(); });

    const quitar = el('button', { type: 'button', id: `tl-qu-${i}`, class: 'tl-boton', 'aria-label': `Quitar la cuerda ${i + 1}`,
      disabled: cuerdas.length === 1 }, 'Quitar');
    quitar.addEventListener('click', () => { cuerdas.splice(i, 1); pintarCuerdas(Math.min(i, cuerdas.length - 1)); });

    return el('fieldset', { class: 'tl-cuerda' }, el('legend', {}, `Cuerda ${i + 1}`),
      el('div', { class: 'tl-fila' },
        el('div', { class: 'tl-campo' }, el('label', { for: et.id }, 'Qué registra'), et),
        el('div', { class: 'tl-campo' }, el('label', { for: num.id }, 'Número'), num),
        el('div', { class: 'tl-campo' }, el('label', { for: sel.id }, 'Color'), el('div', { class: 'tl-color' }, sw, sel)),
        quitar),
      err);
  }

  function pintarCuerdas(foco) {
    lista.replaceChildren(...cuerdas.map(filaCuerda));
    anadir.disabled = cuerdas.length >= MAX_CUERDAS;
    if (foco != null) lista.querySelector(`#tl-et-${foco}`).focus();
    actualizar();
  }

  anadir.addEventListener('click', () => {
    cuerdas.push({ e: `Cuerda ${cuerdas.length + 1}`, v: 1, crudo: '1', color: NOMBRE_DE.get('W') });
    pintarCuerdas(cuerdas.length - 1);
  });

  const selP = el('select', { id: 'tl-plantilla', 'aria-describedby': 'tl-plantilla-ayuda' },
    ...Object.keys(T.plantillas).map((p) => el('option', { value: p }, p)));
  selP.value = plantilla;
  selP.addEventListener('change', () => { plantilla = selP.value; cuerdas = desdePlantilla(plantilla); pintarCuerdas(); });

  const total = el('input', { id: 'tl-total', type: 'checkbox', checked: conTotal, 'aria-describedby': 'tl-total-ayuda' });
  total.addEventListener('change', () => { conTotal = total.checked; actualizar(); });

  const nom = el('input', { id: 'tl-nombre', type: 'text', maxlength: 30, value: nombre, autocomplete: 'off' });
  nom.addEventListener('input', () => { nombre = nom.value; actualizar(); });

  const form = el('form', { class: 'tl-form', novalidate: true, 'aria-label': 'Tu quipu', onsubmit: (e) => e.preventDefault() },
    el('div', { class: 'tl-campo' }, el('label', { for: selP.id }, 'Idea de partida'), selP,
      el('p', { id: 'tl-plantilla-ayuda', class: 'tl-ayuda' }, 'Al elegir una idea se reemplazan tus cuerdas. Luego puedes cambiar todo.')),
    lista,
    el('div', { class: 'tl-acciones' }, anadir, el('span', { class: 'tl-ayuda' }, 'Hasta 8 cuerdas.')),
    el('div', {},
      el('div', { class: 'tl-check' }, total, el('label', { for: total.id }, 'Añadir una cuerda de total')),
      el('p', { id: 'tl-total-ayuda', class: 'tl-ayuda' }, 'Los contadores inca registraban sumas en cuerdas aparte.'),
      aviso),
    el('div', { class: 'tl-campo' }, el('label', { for: nom.id }, 'Nombre de tu quipu'), nom));

  pintarCuerdas();
  const raiz = obra(form);
  raiz.append(reglas(el('h4', {}, 'Tus cuerdas, una por una'), lineas));
  return raiz;
}

// ------------------------------------------------------------------ Leer un quipu
function vistaLeer() {
  const veredicto = el('p', { class: 'tl-veredicto', 'aria-live': 'polite' });
  const detalle = el('ul', { class: 'tl-lineas' });
  const campos = LETRAS.map((L, i) => {
    const c = campoNumero(`tl-reto-${L.toLowerCase()}`, resp[i]);
    c.inp.addEventListener('input', () => { resp[i] = c.inp.value; });
    c.caja = el('div', { class: 'tl-campo' }, el('label', { for: c.inp.id }, `Cuerda ${L}`), c.inp, c.err);
    return c;
  });

  function mostrar() {
    if (!revision) { veredicto.textContent = ''; detalle.replaceChildren(); return; }
    const aciertos = revision.filter((r) => r.v === r.escrito).length;
    veredicto.textContent = aciertos === 3 ? '3 de 3. Ya lees quipus como un khipukamayuq.'
      : `${aciertos} de 3. Revisa la explicación y vuelve a intentarlo, o pide otro quipu.`;
    detalle.replaceChildren(...revision.map((r, i) => el('li', {}, el('span', {},
      r.v === r.escrito ? el('strong', {}, 'Correcto') : el('strong', { class: 'tl-mal' }, 'Incorrecto'),
      `: Cuerda ${LETRAS[i]} = ${miles(r.v)} (escribiste ${miles(r.escrito)}). ${explicar(r.v)}`))));
  }

  function comprobar(ev) {
    ev.preventDefault();
    const malos = campos.filter((c) => {
      const ok = c.valido();
      c.err.textContent = ok ? '' : 'Escribe un número de 0 a 9.999.';
      return !ok;
    });
    if (malos.length) { malos[0].inp.focus(); return; }
    revision = reto.map((v, i) => ({ v, escrito: Number(campos[i].inp.value) }));
    mostrar();
  }

  function otro() {
    reto = nuevoReto();
    resp = ['', '', ''];
    revision = null;
    for (const c of campos) { c.inp.value = ''; c.inp.removeAttribute('aria-invalid'); c.err.textContent = ''; }
    mostrar();
    programar(0);
  }

  const niveles = NIVELES.map(([tope, texto]) => {
    const r = el('input', { type: 'radio', name: 'tl-nivel', id: `tl-nivel-${tope}`, value: tope, checked: nivel === tope });
    r.addEventListener('change', () => { nivel = tope; otro(); });
    return el('label', { class: 'tl-opcion', for: r.id }, r, texto);
  });
  const otroB = el('button', { type: 'button', id: 'tl-otro', class: 'tl-boton' }, 'Otro quipu');
  otroB.addEventListener('click', otro);

  const form = el('div', { class: 'tl-form' },
    el('p', {}, 'Mira los nudos de arriba hacia abajo (millares, centenas, decenas y unidades) y escribe el número de cada cuerda.'),
    el('fieldset', { class: 'tl-dificultad' }, el('legend', {}, 'Dificultad'), el('div', { class: 'tl-opciones' }, ...niveles)),
    el('div', { class: 'tl-acciones' }, otroB),
    el('form', { class: 'tl-reto', novalidate: true, 'aria-label': 'Tu lectura', onsubmit: comprobar },
      el('div', { class: 'tl-tres' }, ...campos.map((c) => c.caja)),
      el('div', { class: 'tl-acciones' }, el('button', { type: 'submit', id: 'tl-comprobar', class: 'tl-boton tl-primario' }, 'Comprobar'))),
    el('div', { class: 'tl-resultado' }, veredicto, detalle));

  mostrar();
  const raiz = obra(form);
  raiz.append(reglas());
  return raiz;
}

// ------------------------------------------------------------------ montaje
function pintar() {
  if (!esc) return;
  soltar();
  esc.replaceChildren(modo === 'construir' ? vistaConstruir() : vistaLeer());
  programar(0);
}

function cambiarModo(m) {
  if (m === modo) return;
  modo = m;
  for (const b of document.querySelectorAll('.tl-modo')) b.setAttribute('aria-pressed', String(b.dataset.modo === modo));
  pintar();
}

const CSS = `
.tl-selector{display:flex;flex-wrap:wrap;gap:.5rem;margin:1.25rem 0 0}
.tl-boton{font:500 16px/1.2 Archivo,system-ui,sans-serif;min-height:44px;padding:.55rem 1rem;border:1px solid var(--hollin);
  border-radius:3px;background:transparent;color:var(--hollin);cursor:pointer}
.tl-boton:hover{background:var(--collpa)}
.tl-boton[aria-pressed="true"],.tl-primario,.tl-primario:hover{background:var(--hollin);color:var(--algodon)}
.tl-boton:disabled{opacity:.45;cursor:default;background:transparent}
.tl-selector .tl-boton:focus-visible,.tl-raiz :is(input,select,button):focus-visible{outline:2px solid var(--cochinilla);outline-offset:2px}
.tl-raiz{font:16px/1.5 Archivo,system-ui,sans-serif;color:var(--hollin)}
.tl-raiz p{margin:0}
.tl-obra{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:2rem 2.5rem;align-items:start}
.tl-form{display:flex;flex-direction:column;gap:1rem;min-width:0}
.tl-vitrina{min-width:0}
.tl-campo{display:flex;flex-direction:column;gap:.3rem;min-width:0}
.tl-campo label,.tl-raiz legend{font:500 14px/1.3 Archivo,system-ui,sans-serif;color:var(--hollin);padding:0}
.tl-raiz input:is([type=text],[type=number]),.tl-raiz select{font:16px/1.3 Archivo,system-ui,sans-serif;color:var(--hollin);
  width:100%;min-width:0;min-height:44px;padding:.45rem .6rem;border:1px solid var(--vellon);border-radius:3px;background:var(--algodon)}
.tl-raiz input[aria-invalid="true"]{border-color:var(--cochinilla);box-shadow:inset 0 0 0 1px var(--cochinilla)}
.tl-ayuda{font-size:14px;color:var(--tinta2)}
.tl-error{font-size:14px;color:var(--cochinilla)}
.tl-error:not(:empty){margin-top:.35rem}
.tl-cuerdas{display:flex;flex-direction:column}
.tl-cuerda{border:0;margin:0;padding:.75rem 0;min-width:0;border-top:1px solid var(--linea)}
.tl-cuerda:last-child{border-bottom:1px solid var(--linea)}
.tl-cuerda legend{float:left;width:100%;margin:0 0 .4rem;color:var(--tinta2)}
.tl-cuerda legend+*{clear:both}
.tl-fila{display:grid;grid-template-columns:minmax(0,1fr) 7.5rem;gap:.6rem .75rem;align-items:end}
.tl-color{display:flex;align-items:center;gap:.5rem;min-width:0}
.tl-muestra{flex:none;display:inline-block;width:24px;height:24px;border-radius:3px;border:1px solid var(--hollin)}
.tl-acciones{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem}
.tl-check{display:flex;align-items:center;gap:.6rem;min-height:44px}
.tl-check input{flex:none;width:22px;height:22px;margin:0;accent-color:var(--hollin)}
.tl-dificultad{border:0;margin:0;padding:0;min-width:0}
.tl-opciones{display:flex;flex-wrap:wrap;gap:0 1.25rem}
.tl-opcion{display:flex;align-items:center;gap:.45rem;min-height:44px;cursor:pointer}
.tl-opcion input{width:20px;height:20px;margin:0;accent-color:var(--hollin)}
.tl-reto{display:flex;flex-direction:column;gap:1rem}
.tl-tres{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.75rem}
.tl-veredicto{font:600 21px/1.3 Piazzolla,Georgia,serif}
.tl-veredicto:empty{display:none}
.tl-mal{color:var(--cochinilla)}
.tl-reglas{margin-top:2.5rem;max-width:72ch;display:flex;flex-direction:column;gap:.75rem}
.tl-reglas h3{margin:0}
.tl-reglas h4{margin:.75rem 0 0;font:600 16px/1.3 Archivo,system-ui,sans-serif}
.tl-normas,.tl-lineas{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:.5rem}
.tl-normas li,.tl-lineas li{display:flex;gap:.65rem;align-items:flex-start}
.tl-lineas .tl-muestra{width:14px;height:14px;margin-top:.3rem}
.tl-resultado .tl-lineas{margin-top:.75rem}
.tl-glifo{flex:none;width:14px;height:18px;margin-top:.2rem;fill:none;stroke:var(--hollin);stroke-width:1.6}
@media (max-width:${ANCHO_MOVIL}px){
  .tl-obra{grid-template-columns:minmax(0,1fr)}
  .tl-vitrina{order:-1}
  .tl-reglas{margin-top:2rem}
}
`;
if (!document.getElementById('estilos-tl')) document.head.append(el('style', { id: 'estilos-tl' }, CSS));

(globalThis.SECCIONES ??= []).push({
  id: 'taller', orden: 90, corto: 'Tu quipu', nudo: 'ocho', ancho: true,
  texto(cont) {
    const boton = (m, t) => el('button', { type: 'button', class: 'tl-boton tl-modo', 'data-modo': m,
      'aria-pressed': String(modo === m), onclick: () => cambiarModo(m) }, t);
    cont.append(
      el('h2', {}, 'Arma tu propio quipu'),
      el('p', {}, 'Cada cuerda guarda un número de 0 a 9.999 y cada cifra de ese número se convierte en nudos. '
        + 'El color dice de qué trata la cuerda.'),
      el('div', { class: 'tl-selector', role: 'group', 'aria-label': 'Qué quieres hacer' },
        boton('construir', 'Construir'), boton('leer', 'Leer un quipu')));
  },
  visual(e) {
    soltar();
    esc = e;
    pintar();
    return () => {
      if (esc !== e) return;
      soltar();
      e.replaceChildren();
      esc = null;
    };
  },
});
