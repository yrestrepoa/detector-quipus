"""taller.py — Colores que puede elegir quien arma su quipu en el taller (código Ascher).

El taller vive en la página (taller3d.js) y sigue las reglas de lectura del sistema
decimal de los khipu, según Locke y Ascher:
  * Las posiciones decimales se leen de arriba (cerca de la cuerda principal) hacia
    abajo: millares, centenas, decenas, unidades.
  * Millares, centenas y decenas: tantos NUDOS SIMPLES como indique la cifra.
  * Unidades: un NUDO LARGO con tantas vueltas como la cifra (2 a 9); el 1 se hace
    con un NUDO EN FORMA DE OCHO.
  * El cero es un espacio vacío en su posición.
"""

COLORES = {
    "Blanco (algodón)": "W",
    "Marrón claro (alpaca)": "AB",
    "Marrón medio": "MB",
    "Marrón oscuro": "KB",
    "Rojo (cochinilla)": "RM",
    "Amarillo": "SY",
    "Azul índigo": "PB",
    "Verde": "GG",
    "Gris": "MG",
    "Negro": "LK",
}
