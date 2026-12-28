# RUTA ESPANOLA (carrera propia de RetroCars)

Una carrera sin bifurcaciones que empieza en MADRID DREAM (docs/MADRID_DREAM.md), sigue por la A-3 y llega a Murcia. No sustituye a nada: las campanas,
las etapas sueltas y sus records son los de siempre. Plan del usuario: Madrid, A-3 por La Mancha, Murcia, carretera a Valencia, Valencia,
carretera a Barcelona y Barcelona. **Hechas (Rev 2.15.88): las tres primeras**, con una meta provisional a la salida de Murcia.

## Donde esta
OUTRUN, tablero de cursos, una posicion a la derecha de MADRID DREAM (la ultima). No guarda records ni toca el formato de la VMU.

## Las etapas
| Nodo | Etapa | Ficheros | Tiempo |
|---|---|---|---|
| 0 | MADRID DREAM, de dia (10,5 km) | SEG66, COL66 | 110 s, y 95 mas en el control de los 5.150 m |
| 1 | A-3, Castilla-La Mancha (6 km) | SEG68, COL68 | 20 s al entrar |
| 2 | Murcia (5,8 km) | SEG69, COL69 | 80 s al entrar |

Uniones: BK904, de Madrid a la A-3, y BK905, de la A-3 a Murcia (el tunel de `madrid_union.py`, con su rotulo y la salida al campo) y la colision COLBK90. Se lee y se
cambia de etapa dentro del tunel, sin pantalla de carga. Meta provisional: BK906, siempre detras de la ultima etapa.

## La A-3 (m)
0 salida del tunel · 210 portico A-3 VALENCIA · 610 paso superior · 700 Tarancon, de frente · 1.150 viaducto del Tajo y puente de hierro ·
1.290 torre en su cerro · 1.500 bodega y vinedos · 1.740 pueblo en la ladera · 1.960 toro · 2.640 tres molinos de frente · 2.850 Quijote y Sancho ·
2.880-3.220 vuelta al cerro de los molinos (ocho en total) · 3.480 paso superior · 3.665 area de servicio y girasoles · 3.330-3.880 aerogeneradores ·
3.930 pueblo · 4.540 castillo · 4.900 paso superior · 5.030 dos molinos · 5.210 pueblo · 5.420 salida a Murcia (A-31) · 6.000 tunel.

(Rev 2.15.87, pedido del autor del port) Veintidos curvas de 115 a 200 m de radio (241 grados por km; antes 119, y de 144 a 177 las
etapas del juego que se midieron: SEG08, 13, 22, 29 y 41), rasante con lomas de hasta el 10 %, calzada de 16,5 m (antes 22) y mediana estrecha. Los hitos se colocan de frente a la entrada de cada curva (`sitio`: a unos 160 m por la tangente, que
quedan a 75 m de la calzada) y la orilla lleva arboledas y casas de labor. Texturas con mas contraste, asfalto propio y cielo dorado abajo.
Es una recreacion: los sitios estan inspirados en los de verdad y juntos en 6 km. El toro es un dibujo propio, sin marca.

## Murcia (m)
0 salida del tunel, entre naranjos, limoneros y palmeras · 290 Monteagudo, con su castillo y la estatua · 500 barracas · 710 noria y acueducto ·
930 pueblo de la huerta · 1.250 entrada a la ciudad · 1.430 puente sobre el Segura, el puente viejo y la sardina · 1.560 ayuntamiento · 1.800 palacio
episcopal · 2.030 iglesia de dos torres · 2.100-2.360 la calle recta con la catedral y su torre al fondo · 2.830 teatro Romea · 3.180-3.640 Gran Via, con
palmeras · 3.640 plaza redonda con su fuente · 4.330 plaza de toros · 4.640 otra vez la huerta · 4.830 pinar de la sierra · 5.030 santuario de la
Fuensanta en su cerro · 5.560 huerta · 5.800 meta.

(Rev 2.15.88) Veintiuna curvas de 115 a 200 m de radio (253 grados por km) y rampas de hasta el 9 %. Es una recreacion inspirada en los sitios de verdad, juntos y cambiados de escala: ni las
distancias ni las fachadas son las reales, y se dibujo sin fotografias de referencia. Texturas propias en `tools/ruta_tex_mu.py`.

Las plantas de las dos etapas (naranjos, limoneros, palmeras, olivos, encinas, pinos, chopos, cepas, girasoles, adelfas, canas y los
cultivos vistos desde arriba) las dibuja `tools/ruta_planta.py`: copas en volumen, hoja a hoja, con luz y sombra interior, a 128 x 128.

## Ficheros
- `tools/ruta_traza.py`: planta, rasante y ancho. `tools/ruta_tex.py`: las texturas, dibujadas por codigo. `tools/ruta_mancha.py`: el terreno
  (una rejilla de 40 m con cerros y parcelas), la autovia y lo que se ve. `tools/ruta_murcia.py` y `tools/ruta_tex_mu.py`: Murcia y sus texturas. `tools/ruta.py`: etapa, colision, union, meta, trafico y arbol 404.
- Lo llama `tools/madrid.py`: se hace todo de una vez. La visibilidad ya calculada va en `tools/madrid_vis.bin` (cuatro bloques).
- Horizonte en dos capas: lomas a unos 520 m siguiendo el terreno y sierra en un anillo convexo (desde dentro no se pliega).
- Bordillos, tunel, cielo, publico y barreras salen del disco de quien la genera, como en MADRID DREAM.
- Motor: `ES_RUTA`, `RUTA_T` y `ruta_casillas` en demo/main.c; `TB_RUTA` y `menu_ruta` en comun/menu.c; la tarjeta es la tercera de MADCART.DAT.

## Anadir una etapa
Su trazado y su modulo, una fila en `ruta.ETAPAS` y otra en `ruta.TRAFICO` (la union, el nodo, la colision y la tabla de TAPD.DAT salen de ahi), el cartel del
tunel en `ruta_tex.TUNELES`, sus segundos en `RUTA_T`, su zona en `zona_nombre` (demo/main.c), su
nombre en el tablero (comun/menu.c), los modulos en tools/preflight.py y los ficheros en `MADRID` y `RUTA_ZDEF` (windows/outrun_taxi.py).
