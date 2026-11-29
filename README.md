# 🪢 ¿Coincidencia real o casual? — Detector de quipus compatibles con Huánuco (1549)

**Hackatón Global del Quipu 2026.** Pregunta principal: **nivel 3** (¿la coincidencia es regular o casual?), con el top 5 del **nivel 2**.

> Un detector que separa la coincidencia real de la casual.

- **App en vivo:** https://detector-quipus.streamlit.app/
- **Notebook reproducible:** [`notebook/analisis_quipu.ipynb`](notebook/analisis_quipu.ipynb)

## La idea en 30 segundos
En 1549 los chupaychos de Huánuco declararon sus servicios al Inca. El modelo del hackatón propone que el registro se ordenó en **dos bloques de 2.000** (estatal 2.000 y local 1.880), y el tramo local se divide en **seis categorías** de servicios con colores alternos. Buscamos esa firma de seis categorías en el corpus Open Quipu y, sobre todo, **medimos si el parecido aparece más en el orden registrado de las cuerdas que al mezclarlas dentro de cada ficha**. La regla original de dos bloques de 2.000 queda como comparación.

**Respuesta corta:**
1. **Las correspondencias con las cifras de Huánuco son coincidencia.** Con el umbral calibrado sólo con Huánuco hay 0 piezas en el orden real frente a 0,28 en las mezclas (p = 1,00). Si las seis categorías locales se delimitan por grupos registrados en vez de tramos de color, hay 1 frente a 0,38 (p = 0,31). La comparación independiente del Khipu Field Guide llega a lo mismo. La prueba reconoce la ficha de Huánuco (p = 0,001) y descarta que el corpus tenga dos o más copias bien conservadas del tramo local de 1549. Frente a un registro aislado, dañado o con otras cifras su poder es bajo (ver «Alcance del resultado negativo»).
2. **El corpus sí tiene regularidades verificables, y varias coinciden con la administración decimal que describen las fuentes:**
   - grupos de valores redondos y grupos que suman centenas exactas (pachaka);
   - secciones marcadas por la fijación recto/verso;
   - valores y totales de grupo que decrecen a lo largo del quipu;
   - color y grupo ligados a la magnitud.

   Son compatibles con el género del modelo, pero no exclusivas de Huánuco (ver «Otros patrones» y «De la historia a la matemática»).
3. **El mejor candidato a una estructura de Huánuco es QU0225**, que reproduce el patrón de las cuerdas 7–12 en proporciones (análisis secundario; ver «Otros patrones»).

**Lo que piden las bases (resultado esperado) y dónde está:**

| Resultado esperado | Qué entregamos |
|---|---|
| Firma validada respecto del modelo etnohistórico | La regla R6 reconoce la ficha de Huánuco (p = 0,001). Encuentra el 79,5 % de las copias con ruido escondidas en fichas reales, y el 100 % si la copia no se funde por color con sus vecinas. Sin patrón da falsos positivos el 2,3 % de las veces |
| Candidatos priorizados con evidencia para un arqueólogo | QU0225 (patrón de las cuerdas 7–12, D6 = 0,044; 3 piezas frente a 0,011 al azar, p = 0,001, exploratorio). Top 5 por distancia, con cuerdas, proporciones y comparación del 5.º con el 6.º |
| Demostración de que el hallazgo no es casualidad | 1.000 mezclas por prueba. Lo específico de Huánuco no supera al azar (0 frente a 0,28) y tampoco lo hace un k-NN calibrado. Las regularidades del registro decimal sí lo superan (H1, H3, H4a y H5; p con Holm = 0,006) |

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

**Transparencia:** antes de fijar este plan exploramos el corpus con un prototipo y varios δ (0,05 a 0,20). Por eso δ no se elige mirando el corpus: se calibró sólo con Huánuco y queda fijado aquí antes de correr la prueba final. Es verificable en el historial: el plan está en el commit `f0e92a5` (28-nov, 10:44) y los resultados en el commit siguiente, `f6f2dd8` (10:50).

## Resultado principal: regla de seis categorías (R6)
M = 1.000 mezclas, semilla 0. «Piezas» = piezas del corpus (sin QU1001) con D ≤ δ. p = p de exceso; entre paréntesis, el IC 95 % de las mezclas.

| Prueba | δ | Orden real | Mezclas: media (IC 95 %) | p |
|---|---|---|---|---|
| **Control A (principal)** | **0,10** | **0** | **0,28 (0–2)** | **1,000** |
| Control A | 0,15 | 4 | 1,84 (0–5) | 0,119 |
| Control A | 0,20 | 16 | 5,91 (2–10) | 0,001 |
| Control B | 0,10 | 0 | 0,21 (0–1) | 1,000 |
| Control B | 0,15 | 4 | 1,71 (0–4) | 0,078 |
| Control B | 0,20 | 16 | 5,86 (2–10) | 0,001 |
| Sensibilidad: control A con δ = 0,08 | 0,08 | 0 | 0,11 (0–1) | 1,000 |

| Control | Resultado |
|---|---|
| Control positivo (QU1001) | D = 0; p = 0,001 con A y con B. La regla de dos bloques daba p = 0,497. |
| Poder por inyección (200 fichas, ±20 % de ruido, δ = 0,10) | Detectada en el 79,5 % frente a 0 % sin inyección: 100 % (119/119) cuando el bloque insertado no se une por color con sus vecinas y 49 % (40/81) cuando sí. |
| Fichas evaluables | 61 en el orden real; 65,9 (56–76) con A, p = 0,86; 47,1 (42–52) con B, p = 0,001. |

**Especificidad** (control A, δ = 0,20; secundario): Huánuco 16 frente a 5,9 (p 0,001); invertido 11 frente a 5,9 (p 0,022); creciente (1·2·3·4·5·6) 13 frente a 7,4 (p 0,028); **plano 27 frente a 11,9 (p 0,001)**. Con δ = 0,10 el plano también destaca: 11 frente a 1,1 (p 0,001).

**Lectura.** Con el δ calibrado, ningún quipu del corpus se parece a Huánuco más de lo que daría el azar. Con un δ laxo aparece estructura de orden (tramos de color alternos con subtotales parecidos), pero **no es propia de Huánuco**: el perfil plano la capta mejor y los perfiles invertido y creciente también superan al azar. Es una regularidad del corpus, no una firma del modelo, y no la presentamos como hallazgo de Huánuco. Con el control B, el orden real tiene más fichas evaluables que las mezclas: los vacíos están agrupados en el orden registrado, no repartidos al azar.

**Candidatos más cercanos** (complemento de la pregunta 2; ninguno llega a δ = 0,10):

| # | Pieza · ficha | Procedencia | D | Cuerdas de la ventana |
|---|---|---|---|---|
| 1 | QU0059 · 1 | sin dato | 0,114 | 56–61 |
| 2 | QU0175 · 1 | Pachacamac | 0,116 | 4–9 |
| 3 | QU0114 · 1 | Ica | 0,118 | 8–13 |
| 4 | QU0155 · 1 | Ica | 0,137 | 23–28 |
| 5 | QU0418 · 1 | Huacho | 0,152 | 97–102 |
| 6 | QU0435 · 1 | Pachacamac | 0,158 | 157–164 |

El más cercano, QU0059, es una ventana de seis cuerdas sueltas que suma 38 (Huánuco: 1.380): se parece en proporciones, no en escala.

**Por qué el 5.º supera al 6.º.** QU0418 (D = 0,152) y QU0435 (D = 0,158) se separan por 0,006, y la mayor diferencia está en la categoría 3 (pastores). QU0435 coincide exactamente con Huánuco en la 4 (productores: 13 %), pero en la 3 tiene 7 % frente al 17 % de Huánuco, y eso le suma 0,050 a su distancia (a QU0418, 0,016). QU0418 se aleja más en las categorías 4 y 5, pero no lo bastante para perder el puesto. Este orden no es robusto: la ventana de QU0418 suma 14, así que una sola unidad mueve su proporción en ≈ 0,07, diez veces la diferencia. Es una razón más para no leer el top 5 como hallazgo: ninguno llega a δ = 0,10.

### Alcance del resultado negativo
Revisión posterior al resultado, con simulaciones y una reimplementación independiente de R6 que coincide ficha por ficha:
- **No es un error de código ni una regla demasiado estricta.** Con 20 variantes de la regla (colores agrupados por familias, sin exigir alternancia, tolerando vacíos, ventanas de 5 o 7 tramos), las fichas evaluables suben de 61 a 390 y, con δ = 0,10, ninguna variante de seis categorías supera al azar (p ≥ 0,30).
- **Tampoco depende de delimitar las categorías por color.** Si las seis categorías locales se toman como seis grupos registrados seguidos (`okr_group_id`), con δ = 0,10 hay 1 pieza frente a 0,38 al azar (p = 0,31). Con δ = 0,15 y 0,20 aparecen 8 y 32 piezas (p ≤ 0,012), pero seis partes iguales encuentran más (39 y 51). Esta regla, además, no reconoce el modelo: con sus grupos oficiales, QU1001 queda a D = 0,155 de su propio perfil, más lejos que del perfil plano (0,144). La pieza más cercana es QU0465 (D = 0,064). Es una sensibilidad fijada antes de correrla, pero posterior al resultado principal (`exploratorio/g6.py`).
- **Un clasificador entrenado tampoco la cambia.** R6 no es aprendizaje automático: la huella, la regla y δ se fijan sin mirar el corpus, que sólo sirve para ponerla a prueba. Para ver si un modelo entrenado encontraba algo que R6 no ve, entrenamos un k-NN (k = 15) con 5.000 copias de Huánuco con ruido frente a 5.000 proporciones al azar, y lo validamos con las mismas mezclas (`exploratorio/knn.py`, posterior al resultado principal). Con voto de mayoría marca 7 piezas frente a 1,5 al azar (p = 0,002), pero acepta ventanas hasta D = 0,18 y una huella decreciente cualquiera (6·5·4·3·2·1) encuentra lo mismo: 8 frente a 2,0; la plana, 18 frente a 4,3; la invertida y la creciente, no. Capta la tendencia «grandes primero», no a Huánuco. Con el voto calibrado como δ (15 de 15 vecinos), 0 piezas frente a 0,27 (p = 1). Con negativos tomados de mezclas del corpus: 9 frente a 2,2 y 1 frente a 0,45 (p = 0,36). Reconoce a Huánuco (p = 0,001) y detecta el 79,5–80 % de las inyecciones, como R6.
- **La prueba está bien calibrada y es conservadora.** En 300 pseudo-corpus sin patrón da p < 0,05 el 2,3 % de las veces. Por eso p = 1 es también el resultado más común cuando no hay nada (73 %), y lo que pesa es el poder.
- **Poder:**

  | Escenario | Probabilidad de un positivo |
  |---|---|
  | 2 o más copias casi literales del tramo 7–21, sin vacíos | 0,63–1,00 |
  | Un solo registro | 0: se necesitan 2 piezas con D ≤ 0,10 para p < 0,05 |
  | Con el patrón real de vacíos (34 % de las colgantes) | 0,04–0,06 con 2 registros |
  | Mismo género con otra paleta u otro orden de categorías | ≈ 0–1 % por ficha |

  El ruido no es lo que limita el poder. Con ruido de 0 a ±30 %, la prueba encuentra el 100 % de las copias insertadas que no se funden por color con sus vecinas (119 de 119 en cada nivel). Las que se funden quedan en 48–49 %. Lo que limita es delimitar las categorías por color (`exploratorio/poder.py`, sensibilidad posterior).

- **Era esperable:**
  - El corpus es mayormente costero (37,5 % sin procedencia) y no tiene piezas de Huánuco ni de la sierra central.
  - El Khipu Field Guide comparó con su corpus las listas de los chupaychos de *Textos Andinos* (m_04 y m_05) y las de otra visita de 1549 ordenada por La Gasca, la del repartimiento de Nicolás de Ribera en Guaura y Canta (m_57 a m_59; Pärssinen y Kiviharju 2010, doc. 36). No halló quipus similares en ninguna.
  - El modelo pide «estructuras comparables», no repetir cifras.
  - El vector de seis cifras depende de la reconstrucción. Con la lectura de Murra (1983) sobre la minería, el perfil se mueve D = 0,085, del tamaño del umbral.
  - Los colores de la ficha son ilustrativos: en las diapositivas 5–7 aparecen invertidos.

## Método R6: qué viene de la ficha y qué decidimos nosotros
| Viene de la ficha QU1001 y de Alejo Rojas (diapositivas 5–7) | Decisión nuestra |
|---|---|
| Las cuerdas 7–21 forman seis categorías: 7–10 = 360, 11–12 = 440, 13 = 240, 14–17 = 180, 18 = 40, 19–21 = 120 (1.380 = 800 + 580) | Buscar sólo el tramo local de seis categorías (no el estatal ni las cuerdas 22–26) |
| Colores de la ficha: AB, W, AB, W, AB, W | Exigir que la ventana alterne dos colores cualesquiera (A-B-A-B-A-B), no los mismos AB y W |
| Grupos del modelo: 1–2, 3–6, 7–12, 13–21, 22–24, 25, 26 (usados en el control positivo de dos bloques) | Una categoría = un tramo de color: racha máxima de cuerdas seguidas del mismo color (primera expresión de `color_pattern`) |
| Un vacío es un dato que falta, no un cero | Ventana con vacíos o colores ausentes = no evaluable; un color ausente es un tramo propio |
| — | Distancia D = ½·Σ\|pᵢ − hᵢ\| sobre proporciones (no sobre valores absolutos) |
| — | δ = 0,10: menor valor de la rejilla 0,05–0,25 que reconoce a Huánuco con ±30 % de ruido en el 95 % de 5.000 copias |
| — | Unidad: la ficha (`quipu_id`, `record_index`) en `recorded_order`; una pieza vale lo que su mejor ficha |
| — | Controles A y B, M = 1.000, semilla 0, p = (1 + mezclas ≥ real) / (M + 1) |

## Casos no evaluados
- **R6:** de las 587 fichas con colgantes (582 piezas), 154 tienen menos de 6 tramos de color, 156 tienen 6 o más pero ninguna ventana sin vacíos ni colores ausentes, 216 tienen ventanas completas que no alternan dos colores y **61 son evaluables**. Las otras 18 piezas del inventario no tienen colgantes. La respuesta vale para esas 61 fichas.
- **Dos bloques, modo estricto:** de 600 piezas, **79 son evaluables** (76 de una sola ficha y 3 con varias fichas: QU0073, QU0075, QU0229); 441 no tienen ningún corte con los dos bloques completos, 62 no tienen ninguna ficha con 2 o más grupos y 18 no tienen colgantes. El detalle por pieza está en `resultados/dos_bloques_piezas.csv`.

## Otros patrones (análisis exploratorios)
Se plantearon después del resultado negativo de R6, así que son **exploratorios**. Para no ajustar las pruebas a los datos, cada plan quedó fijado en la bitácora del equipo antes de correrlo, con la hora; las comprobaciones posteriores van marcadas como *post hoc*. Código en `exploratorio/`. Las coincidencias con sus valores sólo se imprimen en pantalla; el repo guarda cifras agregadas.

**1. Regularidades confirmadas en datos no usados para buscarlas** (`exploratorio/patrones.py`, plan de las 12:50). Las 582 piezas se dividieron al azar en dos mitades. Se buscaron 8 patrones en la primera (200 mezclas) y los que salieron se probaron una sola vez en la segunda (1.000 mezclas, Holm).

| Patrón | Segunda mitad: real frente al azar | p (Holm) | ¿Lo cumple QU1001? |
|---|---|---|---|
| Valores grandes primero, aun quitando las cuerdas de suma (ρ posición-valor) | −0,096 frente a 0,000 | 0,006 | Va en esa dirección (−0,38), pero no es significativo con 26 cuerdas |
| Cuerdas del mismo color tienen magnitudes parecidas | 0,221 frente a −0,001 | 0,006 | **No** (0,018; p 0,85) |
| Cuerdas del mismo grupo tienen magnitudes parecidas | 0,273 frente a 0,001 | 0,006 | Sí (0,635; p 0,001) |
| Valores redondos (múltiplos de 10) vecinos | 865 frente a 673 | 0,006 | No aplica (todos sus valores son redondos) |
| Menos alternancia A-B-A-B de la que da el azar | 997 frente a 1.225 | 0,006 | 4 frente a 1,6 (p 0,12) |

- **No se sostienen:**
  - cuerdas de suma antes de lo que suman (p 0,22 en la segunda mitad);
  - pares iguales al inicio y al final (p 0,47 en la primera);
  - **dos mitades equilibradas** (p 0,26 en la primera), que es la hipótesis central del modelo.
- **Matices:**
  - Los redondos vecinos pueden derivar de que el grupo va ligado a la magnitud, porque los valores de 1 a 9 nunca son múltiplos de 10.
  - La menor alternancia es consecuencia de las bandas de color.
  - En el corpus el color va ligado a la magnitud; en la ficha de Huánuco no. Es un apoyo a que el color marcaba categorías, pero no a la forma en que la reconstrucción asigna los colores.

**2. Secuencia de valores frente a la de Huánuco** (`exploratorio/secuencia.py`, plan de las 11:57; `exploratorio/secuencia_robustez.py`, *post hoc*). Se midió el ρ de Spearman entre las cuerdas 7–21 (o las 26) de Huánuco y cada ventana del corpus.
- El corpus se parece más al orden real de Huánuco que a reordenamientos al azar de sus cifras (p = 0,003, Holm 0,006).
- *Post hoc*, ese exceso se explica sobre todo por la tendencia «grandes primero»:
  - con las 15 cuerdas, Huánuco ya no destaca al quitar la tendencia (p 0,08);
  - con las 26 queda un residuo pequeño (p 0,021, sin corregir).
- La asimetría «decreciente frente a creciente» sí es clara (p ≤ 0,002).
- También se confirmaron más pares vecinos de valores iguales que al azar (2.700 frente a 1.757) y más cambios de color en los límites de grupo (21,6 % frente a 15,7 %); ambos p = 0,001.

**3. Patrón «6G»: cuerdas 7–12 de Huánuco** (`exploratorio/patron_6g.py`, plan de las 13:18). Se buscó la estructura a · b · a · b · c · d, con las 4 primeras de un color y las 2 siguientes de otro; valen cualquier cantidad y cualquier par de colores. Las proporciones se comparan con 120 · 60 · 120 · 60 · 400 · 40, con δ6 = 0,15 calibrado sólo con Huánuco. Falta que Alejo Rojas confirme que «6G» se refiere a las cuerdas 7–12. Es una de las tres lecturas de «6G» que probamos; las otras dos son R6 (las seis categorías locales por tramos de color) y G6 (por grupos registrados; ver «Alcance del resultado negativo»).

| Versión | Orden real | Azar (control A) | p |
|---|---|---|---|
| Principal: tramos de color cerrados, como en Huánuco | 1 pieza | 0,12 | 0,119 |
| Principal, con proporciones de Huánuco (D6 ≤ 0,15) | 0 | 0,002 | 1,00 |
| Secundaria: los 4 + 2 pueden estar dentro de tramos más largos | 7 | 0,32 | 0,001 |
| Secundaria, con proporciones de Huánuco | **3** | **0,011** (control B: 0,12) | **0,001** |

- **Controles:** QU1001 cumple el patrón con D6 = 0 y ninguna de 1.000 mezclas lo reproduce. La prueba detecta el 100 % de los bloques insertados.
- **Las 3 coincidencias:**
  - **QU0225** (AS211, Museo Náprstek de Praga, sin procedencia): cuerdas 32–37, **D6 = 0,044**. Repite un par de valores en un color y luego, en otro color, una cuerda que concentra casi la mitad del total, como el 400 de Huánuco.
  - **QU0158** (UR1146, Ethnologisches Museum de Berlín, Ica): cuerdas 39–44, D6 = 0,106.
  - **QU0007** (AS007, NMAI, sin procedencia): cuerdas 105–110, D6 = 0,136.
- **Lectura:**
  - La versión principal no supera al azar.
  - La secundaria sí, y QU0225 es el candidato más cercano a una estructura de Huánuco en todo el análisis.
  - Parte de la señal (repetir a · b · a · b) se apoya en la regularidad general de valores repetidos. Son candidatos para que un arqueólogo los revise, no una confirmación.

## De la historia a la matemática: hipótesis de administración decimal
Cinco hipótesis sobre el **género** de registro (cómo se administraba), no sobre las cifras de Huánuco. Cada una sale de una fuente etnohistórica y se fijó antes de correrla (plan de las 13:40). Código: `exploratorio/etnohistoria.py`. La fijación recto/verso viene de la edición Large del corpus oficial (tablas `okr_cord` y `as1_as9_cord`, del mismo commit y verificadas con SHA-256). M = 1.000 mezclas, p unilateral en la dirección que predice la historia, Holm sobre las 6 pruebas primarias.

| Hipótesis (fuente) | Prueba | Real | Azar | p (Holm) | QU1001 |
|---|---|---|---|---|---|
| **H1 · Cuotas decimales** (Murra 1983, pp. 81–82; Julien 1988, de segunda mano) | Grupos completos de ≥ 3 cuerdas con todos sus valores múltiplos de 10 | **87** | 41,2 | **0,006** | No informativo (casi todo redondo) |
| H2 · Proporcionalidad (Murra 1983, p. 81; Polo de Ondegardo [1571]) | Cuerdas vecinas en razón 2, 3, 4, 5 o 10 (mezcla local) | 2.822 | 2.894 | 1,00 | 4 frente a 3,3 (p 0,43) |
| **H3 · Conteo por pachaka** (jerarquía decimal: D'Altroy 2015; Zuloaga 2012) | Grupos que suman un múltiplo de 100 | **47** | 23,4 | **0,006** | 3 frente a 0,6 (p 0,013) |
| **H4a · Mitades recto/verso** (Medrano y Urton 2018; FitzPatrick 2024) | Cambios recto↔verso a lo largo de la cuerda (94 fichas) | **1.167** | 2.969 | **0,006** | Sin dato de fijación |
| H4b · Mitades equilibradas (Murra 1983, p. 79) | Desequilibrio de sumas entre R y V (93 fichas con valores) | 0,487 | 0,476 | 1,00 | Sin dato |
| **H5 · Orden por rango** (Murra 1983, p. 84; Garcilaso [1609]) | ρ entre posición y total de cada grupo (270 fichas) | **−0,185** | 0,000 | **0,006** | −0,82 (p 0,02) |

- **Secundarios:**
  - grupos con todos sus valores múltiplos de 20: 13 frente a 4,5; múltiplos de 40: 4 frente a 0,4;
  - grupos que suman un múltiplo de 100 con alguna parte no redonda: 40 frente a 20,6;
  - cambios R/V que caen en un límite de grupo: 25,6 % frente a 14,7 % (todos p ≤ 0,002).
- **Comprobación *post hoc*:** mezclando sólo entre cuerdas de la misma clase de magnitud (`exploratorio/etnohistoria_magnitud.py`), H1 queda en 87 frente a 60,9 (p 0,001) y H3 en 47 frente a 32,7 (p 0,006). El redondeo por grupo no se explica sólo porque las magnitudes se agrupen.
- **Torsión S/Z como marca de mitad:** descartada antes de correr, porque sólo 6 fichas tienen ≥ 3 cuerdas S y ≥ 3 Z.

**Lectura:**
- **Redondeo decimal por grupo.** Los grupos con todos sus valores redondos duplican lo esperable, y los grupos que suman una centena exacta también, incluso cuando sus partes no son redondas. Es lo que se espera de cuotas y cuentas llevadas en unidades decimales (pachaka). Huánuco lo cumple.
- **Recto/verso arma secciones.** La fijación cambia mucho menos que al azar y sus cambios coinciden con los límites de grupo: marca bloques, como se propuso para los quipus del valle del Santa. Pero las secciones R y V **no** suman cantidades parecidas, así que no aparece la división en dos mitades iguales que describe la visita.
- **Orden por rango.** Los totales de grupo decrecen a lo largo del quipu, en Huánuco y en el corpus.
- **No se sostiene** la proporcionalidad entre cuerdas vecinas.
- **Alcance:**
  - Son regularidades del sistema de registro, compatibles con el género del modelo. No prueban que un quipu registre servicios ni la visita de 1549.
  - No conocemos la función de cada quipu: el redondeo también puede venir de otras convenciones de registro.
  - Los bloques recto/verso pueden tener además una explicación técnica de fabricación.

**Qué dicen realmente las fuentes** (verificadas después de fijar el plan; cambian la interpretación, no las pruebas):
- **H1:** Murra (1983) habla de «una unidad doméstica por cada *pachaka* o centuria» (p. 81) y de cifras en múltiplos de cuatro (p. 82). Las cuotas de 40 o múltiplos de 40 de Julien (1988, pp. 264–266) las conocemos sólo citadas por D'Altroy (2018); no pudimos consultar el artículo.
- **H2:** ninguna fuente predice razones simples entre cuotas de categorías distintas; Murra advierte que «estas cifras no son comparables» (p. 82). El resultado negativo es coherente con eso.
- **H3:** las fuentes describen una jerarquía decimal **nominal**, en la que el número real de tributarios variaba (Zuloaga 2012; Murra 1983, nota 5). No predicen subtotales múltiplos de 100. Lo que encontramos es una regularidad empírica compatible con cuentas redondeadas, no algo que las fuentes exijan.
- **H4:**
  - La división de Murra (p. 79: «dos partes, de dos *waranga* cada una») es geográfica, por el río; no la llama hanan/hurin.
  - En los quipus del valle del Santa, la fijación recto/verso divide a los tributarios en mitades (Medrano y Urton 2018). Pero cada quipu está fijado casi entero en un solo sentido (FitzPatrick 2024), y la etiqueta depende de cómo se oriente el quipu.
  - Nuestros bloques recto/verso están dentro de una misma ficha: es otro nivel.
- **H5:**
  - Murra (p. 84) dice que, en el quipu de Canta (1553), lo producido para el Cuzco «se anuda consistentemente antes que» lo de las instalaciones regionales.
  - Garcilaso habla de cosas «puestas por su orden, empezando de las de más calidad».
  - En sus conferencias de 1969 (publicadas en 2017), Murra considera las dos cuotas de 500, al final de la lista, como las más importantes: **rango no es lo mismo que valores decrecientes**. La tendencia decreciente es compatible con «lo estatal antes que lo regional», pero no la demuestra.
- **Dirección del nudo:** la marca de mitad que propone Hyland, Ware y Clark (2014) es la **dirección del nudo** (S/Z), no la torsión del hilo que habíamos descartado. Queda como línea pendiente.

## Revalidación
Antes de entregar volvimos a medir todo de cuatro maneras:
1. **Reproducción exacta.** En una copia limpia del repo se corrieron `verificar.py`, `quipu_core.py` y los scripts de `exploratorio/`: los 14 CSV de `resultados/` salen idénticos.
2. **Otras semillas** (0, 1 y 2): las conclusiones no cambian.
   - R6 con δ = 0,10: 0 piezas frente a 0,25–0,29 al azar (p = 1). Con δ = 0,15, p = 0,10–0,12; con δ = 0,20, p = 0,001.
   - Control positivo: p = 0,001. Poder por inyección: 79,5–82,5 %.
   - Hipótesis H1, H3, H4a y H5: p = 0,001; H2 y H4b siguen sin sostenerse.
   - Patrón 6G: principal p = 0,09–0,12; variante abierta p = 0,001.
3. **Réplica en otras particiones.** La búsqueda en dos mitades se repitió con dos particiones nuevas del corpus. Los mismos 5 patrones se confirman en las tres (grandes primero, color-magnitud, grupo-magnitud, redondos vecinos y menos alternancia), y los mismos 3 fallan.
4. **Reimplementación independiente.** Se reprogramó desde la especificación, sin ver el código: R6 (0 discrepancias en 588 fichas), H1–H5 y el patrón 6G. Todas las cifras del orden real coinciden exactamente; las medias al azar difieren sólo por las mezclas.

**Pronósticos registrados antes de correr, frente a lo que salió:**

| Tipo de pronóstico | Se sostienen | No se sostienen |
|---|---|---|
| **Específicos de Huánuco:** R6, patrón 6G principal y su versión con proporciones, secuencia frente a reordenamientos de Huánuco | 1 (la secuencia, aunque *post hoc* se explica casi entera por la tendencia «grandes primero») | 3 |
| **Del género de registro:** color en límites de grupo, valores iguales vecinos, 8 patrones en dos mitades, 6 hipótesis etnohistóricas | 11 | 5 (cuerdas de suma antes, pares iguales en los extremos, mitades equilibradas, proporcionalidad, mitades R/V equilibradas) |
| **Controles** (Huánuco reconocido por R6 y 6G; poder; calibración) | todos | — |

**Detalles que encontró la revalidación:**
- Los valores cercanos al límite cambian un poco con la semilla (por ejemplo, 6G principal p = 0,09–0,12), sin cambiar la conclusión.
- La correlación de secuencia no se repitió con otras semillas.
- El detector de dos bloques junta cada `okr_group_id` y los análisis de R6 y `exploratorio/` siguen el `recorded_order`. En 2 fichas (QU0002 y QU0373) «grupo» no es exactamente lo mismo; ningún resultado cambia por eso.

## Comparación: regla de dos bloques de 2.000 (método original)
Búsqueda por ficha y vacío = 0, como en el Colab; valor p por pieza con 1.000 mezclas.

| # | Quipu | Procedencia | Bloque 1 | Bloque 2 | ¿±10%? | % vacíos | Puntaje | Valor p |
|---|---|---|---|---|---|---|---|---|
| 1 | QU0152 | Nazca | 2.063 | 2.175 | sí | 0% | 0,941 | 0,92 |
| 2 | QU0168 | Pachacamac | 2.000 | 1.846 | sí | 6% | 0,931 | 0,70 |
| 3 | QU0275 | sin dato | 2.265 | 1.916 | no | 0% | 0,913 | 0,51 |
| 4 | QU0150 | Ica | 2.443 | 1.911 | no | 0% | 0,867 | 0,57 |
| 5 | QU0534 | Pachacamac | 2.004 | 1.851 | sí | 21% | 0,857 | 0,64 |

1. **3 de 520 piezas** tienen ambos bloques a ±10% de 2.000. Ninguna procede de Huánuco.
2. **Ninguno supera la prueba de casualidad** (1.000 mezclas por quipu, p entre 0,5 y 0,9). Con un solo corte el error nunca baja de |total − 4.000|, y mezclar no cambia el total: el orden de las cuerdas no aporta nada.
3. **Prueba global** (500 mezclas del corpus completo): con ±5/10/20% hay 0/3/7 compatibles reales frente a 1,2/5,6/10,9 en promedio al azar. El corpus real **no** tiene más coincidencias que el azar (p ≈ 1); tiene incluso menos (p de la cola inferior 0,27/0,08/0,01).
   **Modo estricto** (vacío = bloque incompleto, como piden las bases): sólo 79 piezas son evaluables y una es compatible (QU0152); con 1.000 mezclas, 0/1/2 frente a 0,02/1,05/2,32 (p 1,00/0,79/0,89).
4. **Control positivo:** la propia ficha de Huánuco (QU1001), con los 7 grupos de la ficha oficial, sale con p = 0,50 (antes, con cada cuerda como grupo, 0,85). La regla «dos bloques de 2.000» por sí sola **no tiene poder** para reconocer ni siquiera al modelo.
5. **¿Es especial el 2.000?** Repitiendo con objetivos de 500 a 8.000, el número de compatibles oscila entre 0 y 9; en 2.000 hay 3. No hay pico.
6. Con la mejora «ventana libre» aparecen 54 compatibles (el azar da ~56). El mejor p es **QU0342 (Paracas), p ≈ 0,02**, pero no resiste la corrección por comparaciones múltiples: es un candidato para revisión arqueológica, no un hallazgo.

**Conclusión de la comparación:** las coincidencias con la regla de dos bloques de 2.000 son compatibles con el azar, pero esa regla tampoco reconoce al modelo. Por eso la respuesta principal usa la regla de seis categorías, que sí lo reconoce.

## Ideas y aportes del equipo
Además del análisis base (suma por grupos, corte en dos bloques, puntaje y permutaciones, probado primero en Colab), estas ideas son propuestas del equipo para que la solución sea útil y cercana a quien la use:

- **App visual como valor agregado:** no quedarnos en un notebook; mostrar cada quipu dibujado (cuerda principal, colgantes con sus colores reales y subsidiarias) y la evidencia a favor y en contra en una sola herramienta que cualquiera pueda abrir.
- **Diseño alusivo a la cultura que creó los quipus:** paleta de tintes andinos (cochinilla, ocre, índigo, lana de alpaca), franjas geométricas inspiradas en los tocapus y una tipografía de aire ancestral (Alegreya).
- **Filtros en el ranking:** búsqueda por ID o alias, procedencia, museo, sólo compatibles, % máximo de vacíos y puntaje mínimo, para que un arqueólogo llegue rápido a los candidatos que le interesan.
- **Taller del quipucamayoc:** un módulo interactivo y guiado paso a paso para **construir un quipu propio** (elegir qué registrar, ver cómo cada cifra se convierte en nudos simples, largos o en ocho, elegir colores, añadir una cuerda de total y descargar el resultado) y para **leer un quipu** como reto, adivinando los números a partir de los nudos.

## Método
1. Colgantes = cuerdas con `okr_level == 1`, en el orden registrado **dentro de cada ficha** (`quipu_id`, `record_index`). La búsqueda nunca cruza de una ficha a otra; una pieza es compatible si alguna de sus fichas lo es.
2. Se suman por grupo (`okr_group_id`); los grupos se ordenan por su posición.
3. Se busca el corte con menor **error = |bloque1 − T| + |bloque2 − T|** (T = 2.000).
4. **Compatible:** cada bloque a ±tolerancia de T.
5. **Puntaje = 1 − error / (2T) − 0,5 · % de vacíos** (con T = 2.000 es 1 − error/4000 − 0,5·%vacíos).
6. **Vacío ≠ cero:** un bloque con vacíos queda *incompleto* (o *descartado* si aun con los vacíos como 0 ya supera T·(1+tol)) y no puede ser compatible. «Vacío = 0» queda como análisis de sensibilidad; en ese modo los vacíos penalizan el puntaje.
7. **Detector de casualidad:** se mezclan las colgantes dentro de cada ficha (cada cuerda se lleva su valor y su vacío; los grupos conservan su tamaño) y se repite exactamente la misma búsqueda. Valor p = (1 + mezclas con error ≤ real) / (1 + mezclas).
8. **Prueba global:** cuántas piezas son compatibles en el corpus real frente a las mezclas del corpus completo, con tolerancias de 5, 10 y 20%. Se reportan la p de exceso y la de la cola inferior, el IC 95 % de las mezclas y las piezas no evaluadas con su motivo.

### Cambios respecto al método original (y por qué)
| Cambio | Por qué | Efecto |
|---|---|---|
| Modo **ventana libre** (opcional) | En la ficha de Huánuco sobran cuerdas (22–24) que no entran en los bloques | Más candidatos, pero el azar también los encuentra |
| **Subsidiarias** (opcional, apagado) | El reto lo sugiere; en Huánuco 3.1 y 4.1 no se suman | Casi sin cambios (sale QU0260) |
| **Prueba global 5/10/20%** | No depender de un solo umbral | Ningún umbral muestra exceso |
| **Control positivo** con la ficha QU1001 | Saber si el detector es capaz de reconocer el modelo | Revela la falta de poder de la regla |
| **Curva de objetivos** | Saber si 2.000 es especial | No lo es |
| **Valor p con corrección** | Evitar falsos positivos al probar muchos quipus | QU0342 no pasa |
| **Búsqueda por ficha** | Un bloque podía empezar en una ficha y terminar en otra (5 piezas tienen 2 fichas) | 520 piezas evaluadas; las mismas 3 compatibles |
| **Vacío = bloque incompleto** | Las bases: un vacío no es cero | 79 piezas evaluables; 1 compatible |
| **Huánuco con sus 7 grupos** | La ficha oficial define 7 grupos, no 26 de una cuerda | Control positivo p = 0,50: la regla sigue sin poder |
| **Regla de seis categorías (R6)** | Una firma más rica: proporciones y colores del tramo local | Reconoce a Huánuco (p = 0,001); en el corpus, 0 piezas |

## Qué no pudimos comprobar
- Si los grupos registrados (`okr_group_id`) son los «tramos» que pensaba el khipukamayuq.
- Si los vacíos eran ceros reales o nudos perdidos.
- En la ficha moderna los tramos estatal/local **no son contiguos** (las cuerdas de 500 están al final), así que buscar bloques seguidos simplifica el modelo.
- Si las categorías se marcaban con tramos de color contiguos y alternos: un registro del mismo género con otra convención de color no se detectaría, y cuando las cuerdas vecinas comparten color la detección baja al 49 %.
- Sólo 61 de 587 fichas son evaluables con R6; la respuesta vale para esa parte del corpus.
- En el dibujo de la diapositiva 6 los colores AB y W de las cuerdas 7–21 aparecen invertidos respecto de la ficha; R6 sólo exige que alternen dos colores, así que no le afecta.
- Qué designa «6G». Lo probamos en tres lecturas: las seis categorías locales por tramos de color (R6) o por grupos registrados (G6), y las cuerdas 7–12 (patrón «6G»). Falta que Alejo Rojas confirme cuál es.
- Si los patrones exploratorios ya están descritos en la literatura. La relación entre color y magnitud recuerda la distinción de Hyland entre bandas y seriación; no la revisamos a fondo.
- Las citas de Murra (1983) se cotejaron sobre el escaneo. No pudimos consultar Julien (1988) ni el texto completo de Hyland, Ware y Clark (2014).
- Un segundo modelo de la misma época. La visita de 1549 del repartimiento de Nicolás de Ribera trae un censo de Guaura por pueblo y condición que, según sus editores, sigue la forma de un registro de quipu (Pärssinen y Kiviharju, *Textos andinos*, t. II, 2010, p. 294), y el corpus tiene 8 piezas atribuidas a Huaura y Huacho. No lo probamos con una regla fijada de antemano. La lista de tributo de Canta al Inca no sirve como perfil: mezcla unidades, y dos transcripciones secundarias asignan las cifras a productos distintos.
- Una coincidencia numérica no es una traducción ni prueba que el quipu registre servicios al Inca.

## Uso del corpus
- **Open Quipu, edición Medium** (commit `3b88bc3`; `medium/cords.csv` y `medium/quipus.csv` tienen el mismo SHA-256 en el commit `00f56d7`): 600 piezas del inventario (`quipu_id`) y 52.706 cuerdas; 587 fichas (`quipu_id`, `record_index`) con colgantes, en 582 piezas.
- **R6:** se recorren las 587 fichas; 61 tienen una ventana evaluable. **Dos bloques:** 520 piezas con alguna ficha de 2 o más grupos (79 en modo estricto). Las no evaluadas y su motivo están en «Casos no evaluados».
- **Edición Large** (mismo commit), sólo las tablas de cuerdas `okr_cord` y `as1_as9_cord`, para la fijación recto/verso de las colgantes (en la práctica viene toda de `okr_cord`; `as1_as9_cord` no la registra): 36.232 de 37.526 colgantes quedan enlazadas por `cord_id` y 25.387 tienen fijación R o V. Se descarga y verifica con SHA-256 igual que la Medium.
- **Ficha de referencia QU1001** (Huánuco) de las bases del hackatón, usada sólo como control positivo (no compite).
- Colores: tabla `okr_ascher_color_dc` de la edición Large (códigos Ascher → RGB).
- Los datos del corpus **no se incluyen en este repositorio** (las bases prohíben redistribuirlos): la app y el notebook los descargan de los enlaces oficiales al arrancar. La única excepción es la ficha QU1001 (26 colgantes y 2 subsidiarias), copiada en `quipu_core.py` de la página pública de las bases porque es el modelo y el control positivo. `resultados/` sólo guarda cifras agregadas (conteos, valores p, D por ficha y motivos por pieza), nunca filas de cuerdas.

## Cómo reproducir
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (en Linux o Mac: source .venv/bin/activate)
pip install -r requirements.txt matplotlib nbconvert ipykernel
python verificar.py               # comprobaciones del motor y de R6 (unos segundos)
python quipu_core.py              # regenera resultados/*.csv: M = 1.000, semilla 0 (≈ 1,5 min)
streamlit run app.py              # la app (lee resultados/*.csv; no recalcula las 1.000 mezclas)
jupyter nbconvert --to notebook --execute --inplace notebook/analisis_quipu.ipynb   # compara con resultados/
python exploratorio/secuencia.py          # otros patrones: secuencia, color/grupo y pares iguales (≈ 1 min)
python exploratorio/secuencia_robustez.py # comprobaciones post hoc de la secuencia (≈ 1 min)
python exploratorio/patrones.py           # descubrimiento y confirmación en dos mitades (≈ 4 min)
python exploratorio/patron_6g.py          # patrón de las cuerdas 7–12 (≈ 3 min)
python exploratorio/g6.py                 # seis categorías por grupos registrados (unos segundos)
python exploratorio/knn.py                # k-NN entrenado frente a R6 (≈ 5 min)
python exploratorio/poder.py              # poder según el ruido (unos segundos)
python exploratorio/etnohistoria.py       # hipótesis de administración decimal (≈ 4 min)
python exploratorio/etnohistoria_magnitud.py   # comprobación post hoc por magnitud (≈ 1 min)
```
Los CSV del corpus se descargan solos del commit fijo y se verifican con SHA-256; si ya tienes la copia oficial, cópiala en `data/`.

## Estructura
| Archivo | Qué hace |
|---|---|
| `quipu_core.py` | Descarga y verifica los datos; búsqueda de bloques por ficha; puntaje; mezclas; prueba global; regla R6, calibración de δ y validación (`python quipu_core.py`); colores |
| `viz.py` | Dibujo del quipu (cuerda principal, colgantes con colores reales, subsidiarias, bloques) y gráficos |
| `app.py` | App Streamlit: resultado de R6, Huánuco frente al candidato, método de dos bloques (ranking, visor, detector, conclusiones) y taller |
| `cuerda.py`, `viz3d.py` y `*.js` | Página «Una sola cuerda»: recorrido guiado del resultado, candidatos en 3D y taller. `cuerda.py` arma la página, `viz3d.py` prepara las cuerdas y los módulos JavaScript dibujan cada sección |
| `verificar.py` | Comprobaciones con `assert`: caso sintético, ambos modos de vacíos, control positivo, R6, δ y `resultados/` |
| `resultados/` | Cifras agregadas de la validación (las lee la app) y de los análisis exploratorios (`exploratorio_*.csv`) |
| `exploratorio/` | Análisis exploratorios: otros patrones, secuencia, patrón «6G», sensibilidad G6, k-NN e hipótesis etnohistóricas |
| `taller.py` | Taller del quipucamayoc: convierte números en nudos, dibuja el quipu del usuario y genera retos de lectura |
| `theme.py` | Estilo visual: paleta de tintes andinos, franjas inspiradas en tocapus, tipografía Alegreya |
| `notebook/analisis_quipu.ipynb` | El mismo análisis paso a paso, ya ejecutado |

## Uso de IA
Usamos **Claude (Anthropic)**, a través de Claude Code, como asistente de programación, análisis y redacción.
- **Código:** Claude escribió la mayor parte: `quipu_core.py`, `app.py`, `cuerda.py`, `viz.py`, `viz3d.py`, `theme.py`, `taller.py`, los módulos JavaScript de la página (`cuerda.js`, `recorrido.js`, `candidatos.js`, `quipu3d.js` y `taller3d.js`), `verificar.py`, los scripts de `exploratorio/` y el notebook.
- **Método:** el punto de partida fue el análisis que el equipo probó primero en Colab (suma por grupos, corte en dos bloques, puntaje y permutaciones). Con Claude se diseñaron e implementaron las mejoras de ese método (ventana libre, control positivo, curva de objetivos y corrección por comparaciones múltiples), la regla de seis categorías (R6) con su plan de análisis, los controles, el poder por inyección, los análisis exploratorios, la sensibilidad G6, la comparación con un k-NN y la revalidación. La reimplementación independiente la hizo un agente de Claude a partir de la especificación escrita, sin ver el código original.
- **Textos y fuentes:** Claude redactó la mayor parte del README y de los textos de la app, y ayudó a buscar y leer las fuentes (Murra 1983, *Textos andinos*, Khipu Field Guide). Lo que no pudimos consultar está en «Qué no pudimos comprobar».
- **Equipo:** eligió la pregunta, aportó las ideas de «Ideas y aportes del equipo», revisó los resultados, comprobó que reproducen los del Colab original y puede explicar cada módulo.

## Créditos y licencia
Datos: [Open Quipu](https://github.com/open-quipu/quipus) (MIT), basado en [Open Khipu Repository 2.1.0](https://doi.org/10.5281/zenodo.18025748). Modelo etnohistórico: Alejo Rojas. Código bajo licencia MIT.
