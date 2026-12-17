# Formato del paquete (versión 1)

Todos los enteros son *big-endian*.

| Desplazamiento | Tipo | Campo |
|---:|---|---|
| 0 | `uint8` | Versión (`1`) |
| 1 | `int32` | Latitud × 10⁷ |
| 5 | `int32` | Longitud × 10⁷ |
| 9 | `int32` | Altura (HAE) en decímetros; `0x7FFFFFFF` = desconocida |
| 13 | `uint16` | CE en metros; `65535` = 9999999 |
| 15 | `uint16` | LE en metros; `65535` = 9999999 |
| 17 | `uint32` | Segundos hasta `stale` |
| 21 | bytes | DEFLATE crudo (con diccionario) de `uid \0 type \0 how \0 <detail>` |

## Compresión

- `zlib` nivel 9, ventana de 32 KiB, **sin cabecera** (`wbits = -15`) y con un **diccionario prefijado** (`ZDICT`)
  con las cadenas que más repite ATAK (`<contact callsign=`, `__group`, `__chat`, `All Chat Rooms`, `a-f-G-U-C`…).
  En paquetes de 100-200 B el diccionario es lo que más ahorra.
- Antes de comprimir se quitan `takv`, `_flow-tags_` y `__serverdestination`, que no sirven al otro lado.
- `time` y `start` no viajan: el receptor pone la hora de llegada. `stale` viaja como segundos relativos, así que
  los relojes no tienen que estar sincronizados.

> [!IMPORTANT]
> Cambiar `ZDICT` o la cabecera rompe la compatibilidad: hay que subir `VERSION`. El receptor descarta las
> versiones que no conoce.

## Tamaños medidos

| Evento | XML | Paquete |
|---|---:|---:|
| PLI | 685 B | 111 B |
| GeoChat | 916 B | 188 B |
| Marcador | 613 B | 213 B |

A 1200 baudios (AFSK), un PLI de 111 B más la cabecera de Reticulum ocupa el canal alrededor de un segundo; con
LoRa SF8/125 kHz, unos 300 ms.
