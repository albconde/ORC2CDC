# RUTA ESPANOLA (carrera propia de RetroCars)

En el juego se llama **GUIA BLOTEMPSA** desde la Rev 2.15.91 (nombre del autor del port); en el codigo y aqui sigue siendo la ruta espanola.

Una carrera sin bifurcaciones que empieza en MADRID DREAM (docs/MADRID_DREAM.md), sigue por la A-3 a Murcia y, por la costa de Levante, llega a Valencia. No sustituye nada del juego: las campanas,
las etapas sueltas y sus records son los de siempre. Plan del usuario: Madrid, A-3 por La Mancha, Murcia, carretera a Valencia, Valencia,
carretera a Barcelona y Barcelona. **Hechas (Rev 2.15.90): las cinco primeras** (34,5 km), con una meta provisional a la salida de Valencia. Ocupa en el disco y en el menu
principal el sitio del port de OutRunners, que se quito a peticion del autor del port.

## Donde esta
En el menu principal, tercera opcion: GUIA BLOTEMPSA (abre el tablero con ella ya elegida; `tb_directo`). Tambien en OUTRUN, tablero de cursos, una posicion a la derecha de MADRID DREAM (la ultima). No guarda records ni toca el formato de la VMU.

## Las etapas
| Nodo | Etapa | Ficheros | Tiempo |
|---|---|---|---|
| 0 | MADRID DREAM, de dia (10,5 km) | SEG66, COL66 | 110 s, y 95 mas en el control de los 5.150 m |
| 1 | A-3, Castilla-La Mancha (6 km) | SEG68, COL68 | 20 s al entrar |
| 2 | Murcia (5,8 km) | SEG69, COL69 | 80 s al entrar |
| 3 | Costa de Levante (6 km) | SEG70, COL70 | 80 s al entrar |
| 4 | Valencia (6,2 km) | SEG71, COL71 | 82 s al entrar |

Uniones: BK904, de Madrid a la A-3, es un tunel (`madrid_union.py`, colision COLBK90), con el de la M-30 los unicos de la ruta. (Rev 2.15.90) BK905, de la A-3 a
Murcia, BK906, a Levante, y BK907, a Valencia, van al aire libre (`ruta_union.py`, COLBK91 a COLBK93): 1.560 m de curvas entre lomas que tapan la etapa que se deja y la que
llega, con el portico de adonde se va y el paisaje cambiando de una tierra a la otra. En todas se lee y se cambia de etapa en marcha, sin pantalla de carga. Meta provisional: BK908 (`BK_META`), con la Ciudad de las Artes al fondo.

## La hora (`tools/ruta_luz.py`, Rev 2.15.90)
Madrid y la A-3, de dia; Murcia, luz calida de tarde; Levante, tarde avanzada; Valencia, atardecer. La noche se guarda para Barcelona. Medidas en Flycast: 40 FPS casi siempre, de 32 a 35 en las uniones a Levante y Valencia, y un minimo de 27 a 30 los dos o tres segundos que tarda en leerse la etapa siguiente. Se tinen los vertices, la niebla y las luces
de CURSO.DAT a lo largo de cada etapa y de cada union (`HORAS`), y el cielo de Levante y el de Valencia son propios (`CIELOS`), con el sol bajo delante a la izquierda. No cambia el motor.

## La A-3 (m)
0 salida del tunel · 210 portico A-3 VALENCIA · 610 paso superior · 700 Tarancon, de frente · 1.150 viaducto del Tajo y puente de hierro ·
1.290 torre en su cerro · 1.500 bodega y vinedos · 1.740 pueblo en la ladera · 1.960 toro · 2.640 tres molinos de frente · 2.850 Quijote y Sancho ·
2.880-3.220 vuelta al cerro de los molinos (ocho en total) · 3.480 paso superior · 3.665 area de servicio y girasoles · 3.330-3.880 aerogeneradores ·
3.930 pueblo · 4.540 castillo · 4.900 paso superior · 5.030 dos molinos · 5.210 pueblo · 5.420 salida a Murcia (A-31) · 6.000 union.

(Rev 2.15.87, pedido del autor del port) Veintidos curvas de 115 a 200 m de radio (241 grados por km; antes 119, y de 144 a 177 las
etapas del juego que se midieron: SEG08, 13, 22, 29 y 41), rasante con lomas de hasta el 10 %, calzada de 16,5 m (antes 22) y mediana estrecha. Los hitos se colocan de frente a la entrada de cada curva (`sitio`: a unos 160 m por la tangente, que
quedan a 75 m de la calzada) y la orilla lleva arboledas y casas de labor. Texturas con mas contraste, asfalto propio y cielo dorado abajo.
Es una recreacion: los sitios estan inspirados en los de verdad y juntos en 6 km. El toro es un dibujo propio, sin marca.

## Murcia (m)
0 llegada, entre naranjos, limoneros y palmeras · 290 Monteagudo, con su castillo y la estatua · 500 barracas · 710 noria y acueducto ·
930 pueblo de la huerta · 1.250 entrada a la ciudad · 1.430 puente sobre el Segura, el puente viejo y la sardina · 1.560 ayuntamiento · 1.800 palacio
episcopal · 2.030 iglesia de dos torres · 2.100-2.360 la calle recta con la catedral y su torre al fondo · 2.830 teatro Romea · 3.180-3.640 Gran Via, con
palmeras · 3.640 plaza redonda con su fuente · 4.330 plaza de toros · 4.640 otra vez la huerta · 4.830 pinar de la sierra · 5.030 santuario de la
Fuensanta en su cerro · 5.560 huerta · 5.800 union.

(Rev 2.15.88) Veintiuna curvas de 115 a 200 m de radio (253 grados por km) y rampas de hasta el 9 %. Es una recreacion inspirada en los sitios de verdad, juntos y cambiados de escala: ni las
distancias ni las fachadas son las reales, y se dibujo sin fotografias de referencia. Texturas propias en `tools/ruta_tex_mu.py`.

## La costa de Levante (m)
Huerta y basilica de Elche con su palmeral y la Dama · Alicante: castillo de Santa Barbara, la Explanada, el edificio Carbonell, el puerto y su faro ·
Benidorm: rascacielos, playa y las torres gemelas del Intempo · Altea y su cupula azul · el Puig Campana y el Montgo al fondo · el penon de Ifach, en el
mar · Denia, castillo · molinos · Xativa, castillo · puente del Jucar · Cullera, con su castillo y sus letras en la ladera · arrozales, la Albufera, sus
velas latinas y las barracas · 6.000 union. El mar queda siempre a la derecha.

## Valencia (m)
260 barracas · 470 Palau de les Arts · 740 Hemisferic · 990 museo de las Ciencias · 1.250 Agora y puente de los tirantes · 1.500 Oceanografic · 1.720 torres ·
1.900 entrada al ensanche · 2.020 mercado de Colon · 2.260 estacion del Norte · 2.500 plaza de toros · 2.730 Ayuntamiento · 3.060 la falla ·
3.290 mercado Central · 3.520 Lonja · 3.760 catedral y Micalet · 4.010 Santa Catalina · 4.240 torres de Quart · 4.470-4.590 puente sobre el jardin del Turia ·
4.700 torres de Serranos · 4.930 el estadio (sin escudos) · 5.250 edificio del Reloj · 5.480 Veles e Vents · 5.420-6.060 playa de la Malvarrosa · 6.200 meta.

(Rev 2.15.89) Como las otras, recreaciones inspiradas en los sitios de verdad, juntos y a otra escala, dibujadas sin fotografias de referencia. Rampas de
hasta el 7 % en Levante y el 6 % en Valencia. Texturas en `tools/ruta_tex_lv.py` y `tools/ruta_tex_va.py`.

La falla (`tools/mascleta.py`, Rev 2.15.91) es el ninot del autor del port, La mascleta dels 16 bits: un relieve frontal de 264 vertices con su peana de ceramica, a escala 3,6 (44 m) en la
plaza, de frente a la recta por la que se llega, y a 1,75 en la meta. Sus imagenes llegan del paquete cifrado (`imagenes_ruta`, windows/outrun_taxi.py; variable `MASCLETA`).

Las plantas de las etapas (naranjos, limoneros, palmeras, olivos, encinas, pinos, chopos, cepas, girasoles, adelfas, canas y los
cultivos vistos desde arriba) las dibuja `tools/ruta_planta.py`: copas en volumen, hoja a hoja, con luz y sombra interior, a 128 x 128.

## Ficheros
- `tools/ruta_traza.py`: planta, rasante y ancho. `tools/ruta_tex.py`: las texturas, dibujadas por codigo. `tools/ruta_mancha.py`: el terreno
  (una rejilla de 40 m con cerros y parcelas), la autovia y lo que se ve. `tools/ruta_murcia.py` y `tools/ruta_tex_mu.py`: Murcia y sus texturas. `tools/ruta_levante.py`: la costa (el terreno `Costa`, el mar, la playa y los viaductos, que tambien usa Valencia). `tools/ruta_valencia.py`: Valencia. `tools/ruta_menu.py`: el rotulo y la portada del menu principal. `tools/ruta.py`: etapa, colision, union, meta, trafico y arbol 404.
- Lo llama `tools/madrid.py`: se hace todo de una vez. La visibilidad ya calculada va en `tools/madrid_vis.bin` (seis bloques).
- Horizonte en dos capas: lomas a unos 520 m siguiendo el terreno y sierra en un anillo convexo (desde dentro no se pliega).
- Bordillos, tunel, cielo, publico y barreras salen del disco de quien la genera, como en MADRID DREAM.
- Motor: `ES_RUTA`, `RUTA_T` y `ruta_casillas` en demo/main.c; `TB_RUTA` y `menu_ruta` en comun/menu.c; la tarjeta es la tercera de MADCART.DAT.

## Anadir una etapa
Su trazado y su modulo, una fila en `ruta.ETAPAS` y otra en `ruta.TRAFICO` (la union, el nodo, la colision y la tabla de TAPD.DAT salen de ahi), el cartel del
tunel en `ruta_tex.TUNELES`, sus segundos en `RUTA_T`, su zona en `zona_nombre` (demo/main.c), su
nombre en el tablero (comun/menu.c), los modulos en tools/preflight.py y los ficheros en `MADRID` y `RUTA_ZDEF` (windows/outrun_taxi.py).
