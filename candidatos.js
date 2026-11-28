// candidatos.js — Sección «Candidatos»: Huánuco frente a las piezas más cercanas, en 3D y en números.
// Las cifras vienen armadas desde Python (D.candidatos); aquí sólo se muestran.
const D = JSON.parse(document.getElementById('datos').textContent);
const NS = 'http://www.w3.org/2000/svg';
const CSS = `
.cd-h2{font:600 36px/1.15 Piazzolla,serif;margin:0 0 12px}
.cd-p{margin:0 0 16px;max-width:62ch}
.cd-rot{margin:0 0 6px;font-size:14px;color:var(--tinta2)}
.cd-grupo{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 14px}
.cd-b{font:inherit;font-size:14px;min-height:38px;padding:4px 12px;border:1px solid var(--vellon);background:var(--algodon);
  color:var(--hollin);border-radius:3px;cursor:pointer;text-align:left}
.cd-b:hover{border-color:var(--hollin)}
.cd-b[aria-pressed=true]{background:var(--hollin);border-color:var(--hollin);color:var(--algodon)}
.cd-b:focus-visible{outline:2px solid var(--cochinilla);outline-offset:2px}
.cd-explica{margin:0;max-width:62ch;color:var(--tinta2)}
.cd-v{container-type:inline-size;text-align:left}
.cd-rejilla{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);gap:24px 32px;align-items:start}
@container (max-width:760px){.cd-rejilla{grid-template-columns:minmax(0,1fr)}}
.cd-fig{margin:0}
.cd-pie{margin-top:8px;font-size:14px;color:var(--tinta2)}
.cd-desliza{overflow-x:auto}
.cd-tabla{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums lining-nums}
.cd-tabla caption{text-align:left;font:600 21px/1.2 Piazzolla,serif;margin-bottom:6px}
.cd-tabla th,.cd-tabla td{padding:5px 4px 5px 10px;border-bottom:1px solid var(--linea);text-align:right;white-space:nowrap}
.cd-tabla th:first-child{text-align:left;white-space:normal;padding-left:0}
.cd-tabla thead th{font-weight:600;color:var(--tinta2);border-bottom-color:var(--hollin)}
.cd-tabla tbody th{font-weight:400}
.cd-tabla svg,.cd-leyenda svg{vertical-align:-1px;margin-right:5px}
.cd-tabla thead tr:first-child>*{border-bottom:0;padding-bottom:0}
.cd-d{display:flex;gap:12px;align-items:baseline;margin:16px 0 0}
.cd-cifra{font:500 36px/1 Piazzolla,serif;font-variant-numeric:lining-nums}
.cd-titulo{margin:20px 0 4px;font-weight:600}
.cd-leyenda{display:flex;flex-wrap:wrap;gap:4px 16px;margin:0 0 4px;font-size:14px;color:var(--tinta2)}
.cd-graf svg{display:block;font:14px Archivo,sans-serif}
.cd-graf text{fill:var(--tinta2)}
.cd-eje{stroke:var(--linea);stroke-width:1}
.cd-une{stroke:var(--vellon);stroke-width:2}
.cd-ph{fill:none;stroke:var(--anil);stroke-width:2.5}
.cd-pc{fill:var(--cochinilla);stroke:var(--algodon);stroke-width:2}
.cd-veredicto{margin:16px 0 10px}
.cd-nota{margin:0;padding-left:12px;border-left:3px solid var(--cochinilla);font-weight:600}
@media (max-width:520px){.cd-h2{font-size:24px}.cd-cifra{font-size:24px}}
`;
const MARCA = {
  h: '<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="4.5" class="cd-ph"/></svg>',
  c: '<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><rect x="1.5" y="1.5" width="9" height="9" class="cd-pc"/></svg>',
};
const TIPOS = [...new Set(D.candidatos.map((c) => c.tipo_nombre))];
let tipo = TIPOS[0], elegido = D.candidatos[0];
let gCands = null, pExplica = null, escena = null, vitrina = null, ro = null, turno = 0, gen = 0;

const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
function num(x, n = 0) {
  const [e, d] = Math.abs(x).toFixed(n).split('.');
  return (x < 0 ? '−' : '') + e.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (d ? ',' + d : '');
}
const valor = (x) => num(x, Number.isInteger(x) ? 0 : 1);
const partes = (xs) => { const t = xs.reduce((a, b) => a + b, 0); return xs.map((x) => (100 * x) / t); };

function estilos() {
  if (document.getElementById('estilos-cd')) return;
  const s = document.createElement('style');
  s.id = 'estilos-cd';
  s.textContent = CSS;
  document.head.append(s);
}
function boton(texto, activo, f) {
  const b = document.createElement('button');
  b.type = 'button';
  b.className = 'cd-b';
  b.textContent = texto;
  b.setAttribute('aria-pressed', String(activo));
  b.addEventListener('click', f);
  return b;
}
const pulsar = (grupo, i) => [...grupo.children].forEach((b, k) => b.setAttribute('aria-pressed', String(k === i)));

function pintarCandidatos() {
  const lista = D.candidatos.filter((c) => c.tipo_nombre === tipo);
  gCands.replaceChildren(...lista.map((c, i) => boton(c.etiqueta, c === elegido, () => {
    elegido = c;
    pulsar(gCands, i);
    if (escena?.isConnected) pintarVisual();
  })));
  pExplica.textContent = lista[0].explica;
}

function grafico(caja, c, w) {
  const ph = partes(c.h), pc = partes(c.c), n = c.nombres.length;
  const tope = Math.max(...ph, ...pc);
  const paso = [1, 2, 5, 10, 20, 25, 50].find((s) => tope / s <= 5) || 50;
  const max = Math.ceil(tope / paso) * paso;
  const izq = Math.min(150, Math.round(w * 0.38)), der = 20, arriba = 6, fila = 30, H = arriba + n * fila + 28;
  const x = (p) => (izq + ((w - izq - der) * p) / max).toFixed(1);
  let s = `<svg xmlns="${NS}" width="${w}" height="${H}" viewBox="0 0 ${w} ${H}" role="img" aria-label="Proporción de `
    + `cada parte en su propio total: Huánuco frente a ${esc(c.q)}. Los mismos valores están en la tabla.">`;
  for (let t = 0; t <= max; t += paso) {
    s += `<line class="cd-eje" x1="${x(t)}" x2="${x(t)}" y1="${arriba}" y2="${arriba + n * fila}"/>`
      + `<text x="${x(t)}" y="${H - 8}" text-anchor="middle">${num(t)} %</text>`;
  }
  c.nombres.forEach((nombre, i) => {
    const y = arriba + i * fila + fila / 2, xh = x(ph[i]), xc = x(pc[i]);
    s += `<g><title>${esc(nombre)}: Huánuco ${num(ph[i], 1)} %, ${esc(c.q)} ${num(pc[i], 1)} %</title>`
      + `<rect x="0" y="${y - fila / 2}" width="${w}" height="${fila}" fill="transparent"/>`
      + `<text x="${izq - 10}" y="${y}" text-anchor="end" dominant-baseline="central">${esc(nombre)}</text>`
      + `<line class="cd-une" x1="${xh}" x2="${xc}" y1="${y}" y2="${y}"/>`
      + `<rect class="cd-pc" x="${xc - 5}" y="${y - 5}" width="10" height="10"/>`
      + `<circle class="cd-ph" cx="${xh}" cy="${y}" r="7"/></g>`;
  });
  caja.innerHTML = s + '</svg>';
}

function limpiar() {
  turno++;
  vitrina?.destruir();
  vitrina = null;
  ro?.disconnect();
  ro = null;
}

async function pintarVisual() {
  limpiar();
  const mio = turno, c = elegido, e = escena;
  const ph = partes(c.h), pc = partes(c.c);
  const filas = c.nombres.map((nombre, i) => `<tr><th scope="row">${esc(nombre)}</th><td>${valor(c.h[i])}</td>`
    + `<td>${num(ph[i], 1)}&nbsp;%</td><td>${valor(c.c[i])}</td><td>${num(pc[i], 1)}&nbsp;%</td></tr>`).join('');
  const distancia = c.D == null ? '' : `<p class="cd-d"><span class="cd-cifra">${num(c.D, 3)}</span><span>distancia D al `
    + `perfil de Huánuco, frente al umbral calibrado D&nbsp;≤&nbsp;${num(D.delta, 2)}.</span></p>`;
  e.innerHTML = `<div class="cd-v"><div class="cd-rejilla">
<figure class="cd-fig"><div class="cd-montaje"></div><figcaption class="cd-pie">Arriba, Huánuco (QU1001). Abajo,
${esc(c.q)}: ${esc(c.prov)}${c.museo ? `; ${esc(c.museo)}` : ''}.</figcaption></figure>
<div class="cd-cuenta"><div class="cd-desliza"><table class="cd-tabla"><caption>La cuenta</caption>
<colgroup><col></colgroup><colgroup span="2"></colgroup><colgroup span="2"></colgroup>
<thead><tr><td></td><th scope="colgroup" colspan="2">${MARCA.h}Huánuco</th><th scope="colgroup" colspan="2">${MARCA.c}${esc(c.q)}</th></tr>
<tr><th scope="col">Parte</th><th scope="col">Valor</th><th scope="col">%</th><th scope="col">Valor</th><th scope="col">%</th></tr></thead>
<tbody>${filas}</tbody></table></div>${distancia}
<p class="cd-titulo">Qué parte de su propio total es cada parte</p>
<p class="cd-leyenda"><span>${MARCA.h}Huánuco</span><span>${MARCA.c}${esc(c.q)}</span></p>
<div class="cd-graf"></div>
<p class="cd-veredicto">${esc(c.veredicto)}</p>
<p class="cd-nota">Candidato para que lo revise un arqueólogo, no una confirmación.</p></div></div></div>`;
  const graf = e.querySelector('.cd-graf');
  let w0 = 0;
  ro = new ResizeObserver(() => {
    const w = graf.clientWidth;
    if (w && w !== w0) { w0 = w; grafico(graf, c, w); }
  });
  ro.observe(graf);
  const v = await globalThis.montarVitrina(e.querySelector('.cd-montaje'), {
    modo: 'vitrina', filas: c.filas, alto: e.clientWidth < 700 ? 460 : 560,
    resumen: `Huánuco (QU1001) arriba y ${c.q} abajo, en 3D; en color, las cuerdas que se comparan. `
      + 'La tabla de la cuenta tiene los mismos valores.',
  });
  if (mio === turno) vitrina = v;
  else v.destruir();
}

(globalThis.SECCIONES ??= []).push({
  id: 'candidatos', orden: 80, corto: 'Candidatos', nudo: 'ocho', ancho: true,
  texto(cont) {
    estilos();
    cont.innerHTML = `<h2 class="cd-h2">Los candidatos más cercanos</h2>
<p class="cd-p">Cada pieza se compara con Huánuco en 3D: Huánuco arriba, el candidato abajo y, en color, las cuerdas que
se comparan.</p>
<p class="cd-rot">Tipo de búsqueda</p><div class="cd-grupo" role="group" aria-label="Tipo de búsqueda"></div>
<p class="cd-rot">Candidato</p><div class="cd-grupo" role="group" aria-label="Candidato"></div>
<p class="cd-explica"></p>`;
    const [gTipos, g2] = cont.querySelectorAll('.cd-grupo');
    gCands = g2;
    pExplica = cont.querySelector('.cd-explica');
    gTipos.append(...TIPOS.map((t, i) => boton(t, t === tipo, () => {
      if (t === tipo) return;
      tipo = t;
      elegido = D.candidatos.find((c) => c.tipo_nombre === t);
      pulsar(gTipos, i);
      pintarCandidatos();
      if (escena?.isConnected) pintarVisual();
    })));
    pintarCandidatos();
  },
  visual(esc_) {
    estilos();
    const g = ++gen;
    escena = esc_;
    pintarVisual();
    return () => { if (g === gen) { limpiar(); escena = null; } };
  },
});
