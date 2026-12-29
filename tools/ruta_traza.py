"""ruta_traza.py: los ejes de las etapas de la RUTA ESPANOLA (docs/RUTA_ESPANOLA.md), con la misma Traza que MADRID DREAM: curvas
(km donde empieza, giro en grados con + a la izquierda, radio), alturas y anchos de calzada. A3: la autovia por La Mancha."""
from madrid_traza import Traza

# (Rev 2.15.95, pedido del autor del port) arcenes para derrapar: a los 2,1 m que habia se anaden ARCEN a cada lado, desde la salida del
# tunel de Madrid hasta poco antes de la meta. Los carriles, y por donde va el trafico, no cambian
ARCEN = 2.4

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


def a3(): return Traza(A3_CURVAS, A3_ALTURA, A3_ANCHO, A3_LARGO, 0, ((0, 0), (60, 0), (140, ARCEN)))


# (Rev 2.15.88) MURCIA: la huerta, el Segura y la ciudad, y salida hacia la sierra
MU_LARGO = 5800
MU_RIO = 1430                                                   # el Segura (centro del puente)
MU_PUENTE = (1384, 1476)
MU_CIUDAD = (1250, 4640)                                        # entre casas
MU_CURVAS = [(0.290, -64, 150), (0.500, 72, 130), (0.710, -84, 120), (0.930, 66, 130), (1.130, -36, 170),       # la huerta, con Monteagudo
             (1.560, 84, 115), (1.800, -88, 115), (2.030, 58, 130),                        # el Malecon y la Glorieta
             (2.360, -96, 115), (2.610, 74, 120), (2.830, -66, 125), (3.040, 80, 120),     # la catedral, el palacio y el Romea
             (3.640, -92, 115), (3.890, 66, 130), (4.110, -58, 130),                       # la Gran Via y la plaza redonda
             (4.330, 90, 115), (4.580, -76, 125),                                          # la plaza de toros
             (4.810, 62, 135), (5.030, -72, 130), (5.260, 56, 145), (5.450, -26, 200)]     # la sierra de la Fuensanta
MU_ALTURA = [(0, 0), (60, 0), (240, 7), (420, 1), (620, 14), (800, 6), (1000, 15), (1200, 3), (1370, 0), (1490, 0), (1680, 6), (1900, 1), (2140, 8), (2320, 5), (2560, 1), (2760, 7), (2960, 2), (3160, 3), (3380, 12),
             (3600, 4), (3820, 9), (4060, 2), (4300, 7), (4520, 2), (4760, 13), (4960, 27), (5160, 17), (5360, 21), (5560, 8), (5700, 4), (5800, 4)]
MU_ANCHO = [(0, 17), (60, 17), (140, 16.5), (3180, 16.5), (3260, 18), (3560, 18), (3640, 16.5), (5700, 16.5), (5800, 17)]


def mu(): return Traza(MU_CURVAS, MU_ALTURA, MU_ANCHO, MU_LARGO, 0, ((0, ARCEN),))


# (Rev 2.15.89) LEVANTE: de Murcia a Valencia por la costa, con el mar a la derecha
LV_LARGO = 6000
LV_RIO = 4560                                                   # el Jucar (centro del puente)
LV_PUENTE = (4510, 4610)
LV_CURVAS = [(0.280, 58, 150), (0.500, -76, 125), (0.730, 62, 130), (0.930, -40, 160),        # el palmeral de Elche
             (1.150, -84, 118), (1.390, 92, 115), (1.640, -62, 135), (1.860, 58, 140),          # Alicante, su castillo y el puerto
             (2.100, -92, 115), (2.340, 84, 120), (2.590, -56, 140),                            # Benidorm
             (2.840, 94, 118), (3.080, -86, 118), (3.330, 64, 130),                             # Ifach y Altea
             (3.570, -90, 115), (3.820, 80, 120), (4.050, -54, 140), (4.270, 46, 160),          # Denia y el Montgo
             (4.720, -86, 118), (4.950, 82, 122), (5.200, -60, 135), (5.430, 44, 165), (5.640, -20, 260)]     # Cullera y la Albufera
LV_ALTURA = [(0, 0), (60, 0), (240, 6), (440, 1), (660, 11), (880, 4), (1080, 9), (1300, 1), (1560, 2), (1780, 10), (2000, 5), (2260, 14), (2480, 7), (2700, 17), (2900, 25), (3120, 14), (3320, 23), (3540, 12), (3740, 19), (3960, 8), (4180, 13),
             (4400, 2), (4500, 0), (4620, 0), (4800, 9), (5000, 1), (5220, 5), (5450, 0), (5700, 3), (5900, 1), (6000, 1)]
LV_ANCHO = [(0, 17), (60, 17), (140, 16.5), (5900, 16.5), (6000, 17)]


def lv(): return Traza(LV_CURVAS, LV_ALTURA, LV_ANCHO, LV_LARGO, 0, ((0, ARCEN),))


# (Rev 2.15.89) VALENCIA: la Ciudad de las Artes, el centro, el Turia y la playa
VA_LARGO = 6200
VA_RIO = 4530                                                   # el jardin del Turia (centro del puente)
VA_PUENTE = (4470, 4590)
VA_CIUDAD = (1900, 5180)                                        # entre casas
VA_CURVAS = [(0.260, -52, 160), (0.470, 80, 122), (0.740, -76, 125), (0.990, 88, 118), (1.250, -84, 120), (1.500, 60, 140), (1.720, -72, 125),     # la Ciudad de las Artes
             (2.020, 74, 120), (2.260, -90, 115), (2.500, 66, 125), (2.730, -84, 118),          # Colon, la estacion y los toros
             (3.060, 92, 115), (3.290, -70, 122), (3.520, 78, 118), (3.760, -92, 115), (4.010, 64, 125),        # el Ayuntamiento, el Mercado, la Lonja, el Micalet
             (4.240, -58, 135), (4.700, 86, 118), (4.930, -74, 122),                            # Quart, Serranos y Mestalla
             (5.250, 70, 128), (5.480, -84, 118), (5.720, 52, 150), (5.920, -22, 230)]          # el puerto y la Malvarrosa
VA_ALTURA = [(0, 0), (60, 0), (240, 5), (430, 1), (640, 9), (860, 3), (1080, 10), (1320, 3), (1560, 9), (1800, 2), (2050, 7), (2300, 1), (2540, 8), (2780, 2), (2960, 3), (3200, 9), (3420, 2), (3640, 8), (3880, 2), (4100, 7), (4360, 1), (4470, 0), (4590, 0),
             (4780, 8), (5000, 2), (5180, 7), (5400, 2), (5620, 9), (5840, 3), (6100, 2), (6200, 2)]
VA_ANCHO = [(0, 17), (60, 17), (140, 16.5), (6100, 16.5), (6200, 17)]


def va(): return Traza(VA_CURVAS, VA_ALTURA, VA_ANCHO, VA_LARGO, 0, ((0, ARCEN),))


# (Rev 2.15.92) LA COSTA DORADA: de Valencia a Barcelona, con el mar a la derecha
DO_LARGO = 6200
DO_RIO = 2550                                                   # el Ebro (centro del puente)
DO_PUENTE = (2495, 2605)
DO_CURVAS = [(0.270, -58, 150), (0.510, 84, 120), (0.760, -72, 128), (0.980, 52, 150),          # los naranjos de Castellon y Peniscola
             (1.210, 80, 120), (1.450, -90, 115), (1.690, 62, 135), (1.920, -50, 150), (2.290, -48, 160),      # el Maestrat y el delta
             (2.790, 82, 120), (3.030, -88, 116), (3.270, 64, 130), (3.520, -80, 120),            # Tarragona y el acueducto
             (3.760, 92, 115), (4.000, -60, 140), (4.240, 74, 122), (4.480, -86, 118),            # el arco de Bera y el Penedes
             (4.720, 66, 128), (4.970, -92, 115), (5.210, 84, 118), (5.450, -70, 125), (5.690, 54, 150), (5.900, -22, 230)]      # Sitges y el Garraf
DO_ALTURA = [(0, 0), (60, 0), (250, 6), (460, 2), (680, 12), (900, 5), (1120, 13), (1340, 4), (1560, 11), (1780, 3), (2000, 1), (2250, 5), (2440, 1), (2495, 0), (2605, 0), (2800, 8), (3010, 2), (3230, 10), (3450, 4), (3680, 14), (3900, 7),
             (4120, 17), (4360, 8), (4580, 15), (4780, 4), (4960, 13), (5130, 23), (5320, 12), (5500, 22), (5700, 9), (5900, 3), (6100, 1), (6200, 1)]
DO_ANCHO = [(0, 17), (60, 17), (140, 16.5), (6100, 16.5), (6200, 17)]


def do(): return Traza(DO_CURVAS, DO_ALTURA, DO_ANCHO, DO_LARGO, 0, ((0, ARCEN),))


# (Rev 2.15.93) BARCELONA: el Llobregat, el puerto, la Barceloneta y, tierra adentro, el Ensanche hasta la plaza de Espana. De noche
BA_LARGO = 6200
BA_RIO = 520                                                    # el Llobregat (centro del puente)
BA_PUENTE = (464, 576)
BA_CIUDAD = (1180, 6194)                                        # entre casas
BA_CURVAS = [(0.240, 40, 170), (0.690, -78, 122), (0.930, 74, 125), (1.170, -58, 135),           # el Llobregat, Montjuic y las gruas del puerto
             (1.400, 84, 118), (1.640, -88, 116), (1.880, 62, 130),                             # Colon, la Boqueria y la catedral
             (2.110, -92, 115), (2.350, 70, 125), (2.590, -54, 145), (2.810, 86, 118),          # el Palau de la Musica, el puerto olimpico y la Barceloneta
             (3.060, -80, 120), (3.300, 90, 116), (3.550, -84, 118), (3.790, 66, 128),          # la torre Glories, la Sagrada Familia, el arco de Triunfo y la casa Batllo
             (4.030, -90, 115), (4.270, 78, 120), (4.510, -62, 132), (4.750, 88, 116),          # la Pedrera, el parque Guell, el Tibidabo y la plaza de Cataluna
             (4.990, -76, 122), (5.230, 58, 138), (5.470, -86, 118), (5.720, 48, 155), (5.920, -20, 240)]      # las Arenas, la torre de Montjuic y las torres venecianas
BA_ALTURA = [(0, 0), (60, 0), (220, 4), (420, 0), (464, 0), (576, 0), (760, 9), (960, 3), (1160, 10), (1380, 2), (1600, 8), (1830, 2), (2060, 7), (2300, 1), (2540, 6), (2780, 1), (3000, 7), (3240, 2), (3480, 10), (3720, 3),
             (3960, 11), (4180, 5), (4400, 16), (4640, 7), (4880, 13), (5120, 4), (5360, 10), (5600, 3), (5840, 7), (6080, 2), (6200, 2)]
BA_ANCHO = [(0, 17), (60, 17), (140, 16.5), (6100, 16.5), (6200, 17)]


def ba(): return Traza(BA_CURVAS, BA_ALTURA, BA_ANCHO, BA_LARGO, 0, ((0, ARCEN), (6040, ARCEN), (6140, 0)))
