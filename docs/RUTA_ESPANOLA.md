# RUTA ESPANOLA (carrera propia de RetroCars)

Una carrera sin bifurcaciones que empieza en MADRID DREAM (docs/MADRID_DREAM.md) y sigue por la A-3. No sustituye a nada: las campanas,
las etapas sueltas y sus records son los de siempre. Plan del usuario: Madrid, A-3 por La Mancha, Murcia, carretera a Valencia, Valencia,
carretera a Barcelona y Barcelona. **Hechas (Rev 2.15.86): las dos primeras**, con una meta provisional en La Mancha.

## Donde esta
OUTRUN, tablero de cursos, una posicion a la derecha de MADRID DREAM (la ultima). No guarda records ni toca el formato de la VMU.

## Las etapas
| Nodo | Etapa | Ficheros | Tiempo |
|---|---|---|---|
| 0 | MADRID DREAM, de dia (10,5 km) | SEG66, COL66 | 110 s, y 95 mas en el control de los 5.150 m |
| 1 | A-3, Castilla-La Mancha (6 km) | SEG68, COL68 | 75 s al entrar |

Union de Madrid con la A-3: BK904 (el tunel de `madrid_union.py`, con su rotulo y la salida al campo) y la colision COLBK90. Se lee y se
cambia de etapa dentro del tunel, sin pantalla de carga. Meta provisional: BK906.

## La A-3 (m)
0 salida del tunel · 210 portico A-3 VALENCIA · 560 paso superior · 1.150 viaducto del Tajo y puente de hierro · 1.290 torre en su cerro ·
1.360 pueblo · 1.700 bodega y vinedos · 2.430 toro · 2.840 Quijote y Sancho · 2.900-3.230 siete molinos · 3.560 paso superior ·
3.830 area de servicio y girasoles · 3.400-4.000 aerogeneradores · 4.600 castillo · 5.120 paso superior · 5.330 salida a Murcia (A-31) · 6.000 meta.
Es una recreacion: los sitios estan inspirados en los de verdad y juntos en 6 km. El toro es un dibujo propio, sin marca.

## Ficheros
- `tools/ruta_traza.py`: planta, rasante y ancho. `tools/ruta_tex.py`: las texturas, dibujadas por codigo. `tools/ruta_mancha.py`: el terreno
  (una rejilla de 40 m con cerros y parcelas), la autovia y lo que se ve. `tools/ruta.py`: etapa, colision, union, meta, trafico y arbol 404.
- Lo llama `tools/madrid.py`: se hace todo de una vez. La visibilidad ya calculada va en `tools/madrid_vis.bin` (tres bloques).
- Horizonte en dos capas: lomas a unos 520 m siguiendo el terreno y sierra en un anillo convexo (desde dentro no se pliega).
- Asfalto, bordillos, tunel, cielo, publico y barreras salen del disco de quien la genera, como en MADRID DREAM.
- Motor: `ES_RUTA`, `RUTA_T` y `ruta_casillas` en demo/main.c; `TB_RUTA` y `menu_ruta` en comun/menu.c; la tarjeta es la tercera de MADCART.DAT.

## Anadir una etapa
Su trazado y su modulo, su union (BK) y su nodo en `ruta.arbol`, sus segundos en `RUTA_T`, su zona en `zona_nombre` (demo/main.c), su
trafico (una tabla mas en TAPD.DAT), y los ficheros en `MADRID` y `RUTA_ZDEF` (windows/outrun_taxi.py).
