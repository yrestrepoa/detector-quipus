# 🪢 ¿Coincidencia real o casual? — Detector de quipus compatibles con Huánuco (1549)

**Hackatón Global del Quipu 2026.** Pregunta principal: **nivel 3** (¿la coincidencia es regular o casual?), con el top 5 del **nivel 2**.

> Un detector que separa la coincidencia real de la casual.

- **App en vivo:** https://detector-quipus.streamlit.app/
- **Notebook reproducible:** [`notebook/analisis_quipu.ipynb`](notebook/analisis_quipu.ipynb)

## La idea en 30 segundos
En 1549 los chupaychos de Huánuco declararon sus servicios al Inca. El modelo del hackatón propone que el registro se ordenó en **dos bloques de 2.000** (estatal 2.000 y local 1.880). Buscamos en el corpus Open Quipu los quipus con dos bloques seguidos de cuerdas colgantes que sumen cerca de 2.000 cada uno, elegimos un top 5 y, sobre todo, **medimos si ese parecido aparecería igual por azar**.

## Plan de análisis (fijado antes de correr la prueba sobre el corpus)
**Pregunta (nivel 3):** ¿las correspondencias con el modelo de Huánuco aparecen más en el orden registrado de las cuerdas que al mezclarlas dentro de cada ficha?

**Regla de seis categorías (R6).** El perfil son las cuerdas 7–21 de la ficha QU1001, que forman las seis categorías del tramo local (Alejo Rojas, diapositivas 5–7): 360 · 440 · 240 · 180 · 40 · 120 (total 1.380 = 800 + 580), con colores alternos AB · W · AB · W · AB · W según la ficha.
1. Unidad: la ficha (`quipu_id`, `record_index`). Colgantes (`okr_level = 1`) en `recorded_order`, con desempate por `cord_id`.
2. Tramos de color: rachas máximas de cuerdas seguidas con el mismo color (la primera expresión de `color_pattern`, antes de «|»). Un color ausente forma su propio tramo, que nunca se une a otro.
3. Ventana: 6 tramos seguidos. Es evaluable si no tiene vacíos ni colores ausentes, suma más de 0 y sus colores alternan A-B-A-B-A-B (dos colores cualesquiera).
4. Distancia D = ½·Σ|pᵢ − hᵢ| (de 0 a 1), con pᵢ = subtotal del tramo i / total de la ventana y hᵢ la proporción de Huánuco. Por ficha se guarda la D mínima y su ventana; por pieza, la menor de sus fichas.
5. Una pieza se parece a Huánuco si D ≤ δ.

**δ = 0,10, calibrado sólo con Huánuco** (sin usar el corpus): 5.000 copias de la ficha QU1001 con cada valor multiplicado por U(0,7; 1,3) y redondeado (semilla 0). δ es el menor valor de la rejilla 0,05 · 0,10 · 0,15 · 0,20 · 0,25 que reconoce a Huánuco en al menos el 95 % de las copias (cobertura: 0,05 → 56 %; 0,10 → 99,9 %). El percentil 95 de D en esas copias es 0,078: con una rejilla más fina δ sería 0,08, y lo reportaremos como sensibilidad.

**Estadístico principal:** número de piezas del corpus (sin QU1001) con D ≤ 0,10.

**Control principal (A):** M = 1.000 mezclas con semilla 0. En cada mezcla se permutan las colgantes dentro de cada ficha (cada cuerda se lleva su valor, su vacío y su color) y se aplica exactamente la misma función que al orden real. p (exceso) = (1 + mezclas con tantas piezas o más que el orden real) / (M + 1). También reportamos la p de la cola inferior y el IC 95 % de las mezclas.

**Control positivo:** QU1001 bajo el mismo control: p = (1 + mezclas con D ≤ D real) / (M + 1).

**Análisis secundarios** (exploratorios; no cambian la respuesta principal):
- Control B: los colores quedan fijos y los valores (con sus vacíos) se mezclan sólo entre cuerdas del mismo color dentro de la ficha.
- Curva de δ entre 0,05 y 0,25.
- Fichas evaluables en el orden real y en las mezclas.
- Perfiles alternativos, para ver si lo detectado es propio de Huánuco: invertido (120 · 40 · 180 · 240 · 440 · 360), plano (6 partes iguales) y creciente (1 · 2 · 3 · 4 · 5 · 6).
- Poder por inyección: las cuerdas 7–21 de Huánuco, con ±20 % de ruido, insertadas en una posición al azar de 200 fichas reales elegidas al azar (semilla 0); fracción detectada con δ = 0,10 frente a la tasa sin inyección.
- La regla de dos bloques de 2.000 (por ficha y con vacío = bloque incompleto) queda como comparación.

**Transparencia:** antes de fijar este plan exploramos el corpus con un prototipo y varios δ (0,05 a 0,20). Por eso δ no se elige mirando el corpus: se calibró sólo con Huánuco y queda fijado aquí antes de correr la prueba final.

## Hallazgos (objetivo 2.000, método original)
| # | Quipu | Procedencia | Bloque 1 | Bloque 2 | ¿±10%? | % vacíos | Puntaje | Valor p |
|---|---|---|---|---|---|---|---|---|
| 1 | QU0152 | Nazca | 2.063 | 2.175 | sí | 0% | 0,941 | 0,92 |
| 2 | QU0168 | Pachacamac | 2.000 | 1.846 | sí | 6% | 0,931 | 0,70 |
| 3 | QU0275 | sin dato | 2.265 | 1.916 | no | 0% | 0,913 | 0,51 |
| 4 | QU0150 | Ica | 2.443 | 1.911 | no | 0% | 0,867 | 0,57 |
| 5 | QU0534 | Pachacamac | 2.004 | 1.851 | sí | 21% | 0,857 | 0,64 |

1. **3 de 521 quipus** tienen ambos bloques a ±10% de 2.000. Ninguno procede de Huánuco.
2. **Ninguno supera la prueba de casualidad** (1.000 mezclas por quipu, p entre 0,5 y 0,9). Con un solo corte el error nunca baja de |total − 4.000|, y mezclar no cambia el total: el orden de las cuerdas no aporta nada.
3. **Prueba global** (500 mezclas del corpus completo): con ±5/10/20% hay 0/3/7 compatibles reales frente a 1,2/5,6/10,9 en promedio al azar. El corpus real **no** tiene más coincidencias que el azar (p ≈ 1).
4. **Control positivo:** la propia ficha de Huánuco (QU1001) pasada por el mismo detector sale con p = 0,85. La regla «dos bloques de 2.000» por sí sola **no tiene poder** para reconocer ni siquiera al modelo.
5. **¿Es especial el 2.000?** Repitiendo con objetivos de 500 a 8.000, el número de compatibles oscila entre 0 y 7; en 2.000 hay 3. No hay pico.
6. Con la mejora «ventana libre» aparecen 54 compatibles (el azar da ~56). El mejor p es **QU0342 (Paracas), p ≈ 0,02**, pero no resiste la corrección por comparaciones múltiples: es un candidato para revisión arqueológica, no un hallazgo.

**Respuesta:** con los datos actuales, las coincidencias con la regla de dos bloques de 2.000 son compatibles con el azar. Para reconocer el «género» de Huánuco hace falta una firma más rica (subdivisiones 800 + 700 + 500, series de color).

## Ideas y aportes del equipo
Además del análisis base (suma por grupos, corte en dos bloques, puntaje y permutaciones, probado primero en Colab), estas ideas son propuestas del equipo para que la solución sea útil y cercana a quien la use:

- **App visual como valor agregado:** no quedarnos en un notebook; mostrar cada quipu dibujado (cuerda principal, colgantes con sus colores reales y subsidiarias) y la evidencia a favor y en contra en una sola herramienta que cualquiera pueda abrir.
- **Diseño alusivo a la cultura que creó los quipus:** paleta de tintes andinos (cochinilla, ocre, índigo, lana de alpaca), franjas geométricas inspiradas en los tocapus y una tipografía de aire ancestral (Alegreya).
- **Filtros en el ranking:** búsqueda por ID o alias, procedencia, museo, sólo compatibles, % máximo de vacíos y puntaje mínimo, para que un arqueólogo llegue rápido a los candidatos que le interesan.
- **Taller del quipucamayoc:** un módulo interactivo y guiado paso a paso para **construir un quipu propio** (elegir qué registrar, ver cómo cada cifra se convierte en nudos simples, largos o en ocho, elegir colores, añadir una cuerda de total y descargar el resultado) y para **leer un quipu** como reto, adivinando los números a partir de los nudos.

## Método
1. Colgantes = cuerdas con `okr_level == 1`, en el orden registrado **dentro de cada ficha** (`record_index`).
2. Se suman por grupo (`okr_group_id`); los grupos se ordenan por su posición.
3. Se busca el corte con menor **error = |bloque1 − T| + |bloque2 − T|** (T = 2.000).
4. **Compatible:** cada bloque a ±tolerancia de T.
5. **Puntaje = 1 − error / (2T) − 0,5 · % de vacíos** (con T = 2.000 es 1 − error/4000 − 0,5·%vacíos).
6. **Vacío ≠ cero:** se suma como 0 sólo para poder sumar, pero penaliza el puntaje.
7. **Detector de casualidad:** se mezclan las colgantes dentro de cada ficha (cada cuerda se lleva su valor y su vacío; los grupos conservan su tamaño) y se repite exactamente la misma búsqueda. Valor p = (1 + mezclas con error ≤ real) / (1 + mezclas).
8. **Prueba global:** cuántos quipus son compatibles en el corpus real frente a 500 mezclas del corpus completo, con tolerancias de 5, 10 y 20%.

### Cambios respecto al método original (y por qué)
| Cambio | Por qué | Efecto |
|---|---|---|
| Modo **ventana libre** (opcional) | En la ficha de Huánuco sobran cuerdas (22–24) que no entran en los bloques | Más candidatos, pero el azar también los encuentra |
| **Subsidiarias** (opcional, apagado) | El reto lo sugiere; en Huánuco 3.1 y 4.1 no se suman | Casi sin cambios (sale QU0260) |
| **Prueba global 5/10/20%** | No depender de un solo umbral | Ningún umbral muestra exceso |
| **Control positivo** con la ficha QU1001 | Saber si el detector es capaz de reconocer el modelo | Revela la falta de poder de la regla |
| **Curva de objetivos** | Saber si 2.000 es especial | No lo es |
| **Valor p con corrección** | Evitar falsos positivos al probar muchos quipus | QU0342 no pasa |

## Qué no pudimos comprobar
- Si los grupos registrados (`okr_group_id`) son los «tramos» que pensaba el khipukamayuq.
- Si los vacíos eran ceros reales o nudos perdidos.
- En la ficha moderna los tramos estatal/local **no son contiguos** (las cuerdas de 500 están al final), así que buscar bloques seguidos simplifica el modelo.
- Una coincidencia numérica no es una traducción ni prueba que el quipu registre servicios al Inca.

## Uso del corpus
- **Open Quipu, edición Medium** (commit `3b88bc3`, verificado con SHA-256): 600 fichas, 52.706 cuerdas. Se evaluaron los **521 quipus con al menos 2 grupos de colgantes**.
- **Ficha de referencia QU1001** (Huánuco) de las bases del hackatón, usada sólo como control positivo (no compite).
- Colores: tabla `okr_ascher_color_dc` de la edición Large (códigos Ascher → RGB).
- Los datos **no se incluyen en este repositorio** (las bases prohíben redistribuirlos): la app y el notebook los descargan de los enlaces oficiales al arrancar.

## Cómo ejecutarlo
```bash
pip install -r requirements.txt
streamlit run app.py              # la app
jupyter notebook notebook/analisis_quipu.ipynb   # el análisis (requiere además matplotlib y jupyter)
```

## Estructura
| Archivo | Qué hace |
|---|---|
| `quipu_core.py` | Descarga y verifica los datos; búsqueda de bloques; puntaje; mezclas; prueba global; colores |
| `viz.py` | Dibujo del quipu (cuerda principal, colgantes con colores reales, subsidiarias, bloques) y gráficos |
| `app.py` | App Streamlit: ranking en vivo con filtros, visor, detector de casualidad, conclusiones y taller |
| `taller.py` | Taller del quipucamayoc: convierte números en nudos, dibuja el quipu del usuario y genera retos de lectura |
| `theme.py` | Estilo visual: paleta de tintes andinos, franjas inspiradas en tocapus, tipografía Alegreya |
| `notebook/analisis_quipu.ipynb` | El mismo análisis paso a paso, ya ejecutado |

## Uso de IA
Usamos **Claude (Anthropic)** como asistente de programación. Claude escribió la mayor parte del código (`quipu_core.py`, `viz.py`, `app.py`, `theme.py`, `taller.py` y el notebook) y de los textos, a partir del método que el equipo había probado antes en Colab (suma por grupos, corte en dos bloques, puntaje y permutaciones) y de las ideas del equipo descritas arriba (app visual, diseño andino, filtros y taller). Claude también propuso las mejoras metodológicas (ventana libre, control positivo, curva de objetivos y corrección por comparaciones múltiples). El equipo revisó los resultados, comprobó que reproducen los del Colab original y puede explicar cada módulo.

## Créditos y licencia
Datos: [Open Quipu](https://github.com/open-quipu/quipus) (MIT), basado en [Open Khipu Repository 2.1.0](https://doi.org/10.5281/zenodo.18025748). Modelo etnohistórico: Alejo Rojas. Código bajo licencia MIT.
