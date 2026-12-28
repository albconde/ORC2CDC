"""ruta_traza.py: los ejes de las etapas de la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md), con la misma Traza que MADRID DREAM: curvas
(km donde empieza, giro en grados con + a la izquierda, radio), alturas y anchos de calzada. A3: la autovia por La Mancha."""
from madrid_traza import Traza

A3_LARGO = 6000                                                 # m
A3_RIO = 1150                                                   # el Tajo (centro del puente)
A3_PUENTE = (1064, 1236)
# (Rev 2.15.87, pedido del autor del port) curvas enlazadas de 115 a 200 m de radio, rasante con lomas y calzada de 16,5 m
A3_CURVAS = [(0.280, 48, 170), (None, -60, 150), (0.700, 62, 140), (0.875, -50, 150),        # las lomas de Tarancon
             (1.290, 78, 120), (1.500, -96, 115), (1.740, 60, 130),                          # el pueblo y la bodega, pasado el Tajo
             (1.960, -88, 125), (2.200, 70, 130), (2.460, -42, 150),                         # el toro
             (2.640, 92, 120), (2.880, -64, 130), (3.070, -70, 120), (3.260, 60, 130),       # rodeando el cerro de los molinos
             (3.930, -92, 115), (4.160, 70, 125), (4.360, 64, 120), (4.540, -100, 115), (4.790, 48, 140),       # el castillo
             (5.030, -56, 140), (5.210, 60, 140), (5.420, -30, 200)]                         # hacia Murcia
A3_ALTURA = [(0, 0), (60, 0), (250, 8), (430, 3), (620, 16), (800, 8), (960, 1), (1050, 0), (1250, 0), (1400, 9), (1580, 5), (1800, 18), (2050, 8), (2250, 17), (2450, 12), (2700, 27), (2900, 19),
             (3100, 31), (3320, 21), (3520, 13), (3680, 9), (3900, 9), (4100, 20), (4300, 14), (4500, 28), (4720, 21), (4920, 11), (5100, 16), (5300, 7), (5550, 9), (5820, 5), (6000, 5)]
A3_ANCHO = [(0, 17), (60, 17), (140, 16.5), (5900, 16.5), (6000, 17)]


def a3(): return Traza(A3_CURVAS, A3_ALTURA, A3_ANCHO, A3_LARGO, 0)
