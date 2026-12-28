"""ruta_traza.py: los ejes de las etapas de la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md), con la misma Traza que MADRID DREAM: curvas
(km donde empieza, giro en grados con + a la izquierda, radio), alturas y anchos de calzada. A3: la autovia por La Mancha."""
from madrid_traza import Traza

A3_LARGO = 6000                                                 # m
A3_RIO = 1150                                                   # el Tajo (centro del puente)
A3_PUENTE = (1064, 1236)
A3_CURVAS = [(0.300, 26, 420), (0.640, -40, 330),               # la salida de Madrid, y el Tajo en recta
             (1.330, 52, 250), (1.640, -58, 260),               # vinedos y bodega
             (2.060, -44, 240), (2.330, 66, 250),               # el toro
             (2.760, 56, 240), (3.080, -88, 245),               # los molinos, por fuera de la curva
             (3.640, 34, 400), (3.960, -54, 250),               # girasoles y area de servicio
             (4.330, 78, 240), (4.740, -62, 250),               # el castillo
             (5.180, -26, 420), (5.440, 30, 420)]               # el desvio a Albacete y Murcia
A3_ALTURA = [(0, 0), (60, 0), (300, 5), (560, 9), (900, 2), (1040, 0), (1260, 0), (1500, 7), (1900, 12), (2250, 6), (2600, 9), (2950, 15), (3300, 12), (3700, 4), (4000, 5),
             (4350, 11), (4650, 14), (5000, 6), (5400, 3), (5750, 4), (6000, 4)]
A3_ANCHO = [(0, 17), (60, 17), (180, 22), (5820, 22), (5900, 22), (6000, 17)]


def a3(): return Traza(A3_CURVAS, A3_ALTURA, A3_ANCHO, A3_LARGO, 0)
