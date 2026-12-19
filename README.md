<div align="center">

# atak-reticulum

**ATAK sin internet, sin servidor y sin cobertura.<br>
Posiciones, GeoChat y marcadores de ATAK por radio LoRa sobre [Reticulum](https://reticulum.network/).**

🇪🇸 Español · [🇬🇧 English](README.en.md)

![Licencia: GPL-3.0](https://img.shields.io/badge/licencia-GPL--3.0--or--later-blue?style=for-the-badge)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Estado: probado por radio](https://img.shields.io/badge/estado-probado_por_radio-2ea44f?style=for-the-badge)

![ATAK-CIV 4.6](https://img.shields.io/badge/ATAK--CIV-4.6-6b7d2b?style=flat-square)
![Reticulum 1.6.2](https://img.shields.io/badge/Reticulum-1.6.2-8a4fbe?style=flat-square)
![RNode LoRa 433 / 868 / 915](https://img.shields.io/badge/RNode_LoRa-433,_868,_915_MHz-orange?style=flat-square)
![Sin dependencias en ATAK](https://img.shields.io/badge/ATAK-sin_modificar-555?style=flat-square)

<img src="docs/img/atak-geochat-lora.png" width="100%" alt="ATAK-CIV mostrando el contacto BRAVO-1 en el mapa y su mensaje de GeoChat recibido por LoRa 433 MHz">

<sub>ATAK-CIV real en Waydroid: BRAVO-1 aparece en el mapa y su GeoChat llega por LoRa 433 MHz a través de Reticulum (prueba del 16-12-2026).</sub>

[Arquitectura](docs/ARQUITECTURA.md) · [Formato del paquete](docs/FORMATO.md) · [Pruebas](docs/PRUEBAS.md) · [Bandas](#bandas-lora) · [Radioaficionados](docs/RADIOAFICIONADO.md) · [Hoja de ruta](#hoja-de-ruta)

</div>

## La idea

ATAK necesita un **TAK Server** (o una red IP multicast) para compartir posiciones y mensajes. En el monte, sin
cobertura, eso no existe. Reticulum sí funciona ahí: es una pila de red cifrada y sin infraestructura que va igual
de bien sobre LoRa, packet radio, serie o TCP.

**atak-reticulum** es un **puente**: hace de mini TAK Server local para ATAK y lleva cada evento CoT por Reticulum,
comprimido para que quepa en un solo paquete de radio.

<p align="center"><img src="docs/img/arquitectura.png" width="100%" alt="Diagrama: ATAK se conecta por TCP a puente.py, que comprime cada evento CoT de 685 a 111 B y lo envía por Reticulum y un RNode LoRa al otro equipo"></p>

- **ATAK no se modifica.** Se conecta como a cualquier servidor TAK, por TCP y sin TLS.
- **Cifrado de extremo a extremo por radio.** AES-256 + HMAC con una clave compartida por la red, como el canal con
  PSK de Meshtastic. Sin la clave no se leen ni las posiciones ni los chats.
- **Cada evento cabe en un paquete.** Un PLI de ATAK ocupa ~685 B en XML y sale por radio en **111 B**.
- **Pensado para enlaces lentos.** Limita las posiciones propias (1 cada 30 s, o antes si te mueves más de 50 m) y
  responde a los pings de ATAK en local para que no salgan al aire.
- **LoRa en 433, 868/869 y 915 MHz** con cualquier RNode, y **cualquier otra interfaz de Reticulum**: KISS/Direwolf a 1200 baudios, serie, TCP, I2P…

## Estado

Probado el **16 de diciembre de 2026** con dos RNode (Heltec LoRa32 v2) en 433,575 MHz (BW 125 kHz, SF8, CR 4/5,
10 dBm) y ATAK-CIV 4.6 real en Waydroid:

| Prueba | Resultado |
|---|---|
| PLI A → B y B → A | ✅ el contacto aparece en el mapa del otro lado |
| GeoChat (*All Chat Rooms*) | ✅ |
| Marcadores (puntos hostiles, etc.) | ✅ |
| Ping/pong de ATAK resuelto en local | ✅ no ocupa la radio |
| Limitación de PLI (30 s / 50 m) | ✅ |
| Caché para clientes que se conectan tarde (respeta `stale`) | ✅ |
| Cifrado AES-256 por radio; un nodo con otra clave no recibe nada (19-12-2026) | ✅ [capturas](docs/PRUEBAS.md#cifrado-19-12-2026) |
| Enlace | RSSI −52…−57 dBm, SNR ≈ 12 dB |

| Evento CoT | XML de ATAK | Comprimido | Por radio, cifrado |
|---|---:|---:|---:|
| Posición (PLI) | 685 B | **111 B** | 160 B |
| GeoChat | 916 B | **188 B** | 240 B |
| Marcador | 613 B | **213 B** | 272 B |

El evento comprimido puede ocupar hasta 383 B cifrado (464 B sin cifrar). El cifrado añade 48–64 B: IV, relleno y
HMAC.

## Inicio rápido

Necesitas Python 3.11 o superior y al menos un [RNode](https://unsigned.io/rnode/) (o cualquier interfaz de
Reticulum).

```bash
git clone https://github.com/antonigaudi/atak-reticulum.git
cd atak-reticulum
python3 -m venv venv
venv/bin/pip install -r requirements.txt

# Crea la clave de la red UNA vez y cópiala a cada equipo (USB, scp…; nunca por radio)
venv/bin/python puente.py --generar-clave red.clave

# Revisa el puerto serie y la frecuencia en nodos/nodoA/config
venv/bin/python puente.py --rnsconfig nodos/nodoA --port 8087 --clave red.clave
```

Todos los puentes de la red tienen que usar **el mismo fichero de clave**. Un puente con otra clave usa otra
dirección de Reticulum y no ve el tráfico. Los ficheros `*.clave` están en `.gitignore`.

En ATAK: **Ajustes → Red → Servidores TAK → Añadir**, con la IP del PC, puerto `8087` y protocolo **TCP**. También
puedes importar [`atak/puente-reticulum.pref`](atak/puente-reticulum.pref) con *Import → Local SD* (cambia antes la IP).

Para probar en un solo PC con dos RNode, [`arrancar.sh`](arrancar.sh) levanta los nodos A (`:8087`) y B (`:8088`)
con la clave `nodos/red.clave` (la crea si no existe), y
[`pruebas/cliente_prueba.py`](pruebas/cliente_prueba.py) simula un segundo ATAK:

```bash
./arrancar.sh
venv/bin/python pruebas/cliente_prueba.py --port 8088 --send pli,chat,marker --callsign BRAVO-1
```

### Opciones de `puente.py`

| Opción | Por defecto | Qué hace |
|---|---|---|
| `--clave FICHERO` | | Clave de la red: cifra todo lo que va por radio |
| `--generar-clave FICHERO` | | Crea una clave nueva (no sobrescribe) y sale |
| `--sin-cifrar` | | Sin cifrado, solo para bandas de radioaficionado |
| `--rnsconfig DIR` | `~/.reticulum` | Configuración de Reticulum que usa el puente |
| `--host`, `--port` | `0.0.0.0`, `8087` | Dónde escucha a ATAK |
| `--pli-interval S` | `30` | Segundos mínimos entre posiciones propias |
| `--pli-distance M` | `50` | Metros que adelantan el envío de la posición |
| `--stats-interval S` | `300` | Cada cuánto escribe estadísticas (0 = nunca) |
| `-v` | | Registro detallado |

Es obligatorio indicar `--clave` o `--sin-cifrar`: el puente no arranca sin cifrar por descuido.

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```

Las pruebas del códec no necesitan radio. Las pruebas con hardware están en [docs/PRUEBAS.md](docs/PRUEBAS.md).

## Bandas LoRa

El puente no depende de la frecuencia: la radio la gestiona Reticulum. Funciona en las tres bandas habituales de
LoRa, solo hay que usar un RNode de esa banda (las placas vienen en versión 433 o 868/915 MHz) y cambiar
`frequency` y `txpower` en la configuración del nodo.

| Banda | Región | Ejemplo de `frequency` | Notas |
|---|---|---|---|
| **433 MHz** | Europa y otras | `433575000` | SRD 10 mW, o radioaficionado con licencia. **Banda probada.** |
| **868/869 MHz** | Europa (EU868) | `869525000` | Sub-banda 869,4–869,65 MHz: hasta 500 mW y 10 % de ciclo de trabajo |
| **915 MHz** | América, Australia (ISM 902–928) | `914875000` | Más potencia permitida; revisa la norma de tu país |

```ini
[[RNode LoRa 869]]
  type = RNodeInterface
  port = /dev/ttyUSB0
  frequency = 869525000
  bandwidth = 125000
  txpower = 14
  spreadingfactor = 8
  codingrate = 5
```

Todos los nodos de la red tienen que usar la misma frecuencia, ancho de banda, SF y CR.

## Cifrado

En las bandas ISM/SRD (433 MHz SRD, 868/869 MHz, 915 MHz) se puede cifrar, igual que hacen Meshtastic y MeshCore.
Con `--clave`, el puente usa un destino Reticulum **GROUP**: cada paquete va cifrado con AES-256-CBC y autenticado
con HMAC-SHA256. Un paquete con otra clave, o manipulado, se descarta.

- **Qué protege:** el contenido (posiciones, callsigns, chats, marcadores).
- **Qué no protege:** que alguien vea que hay transmisiones, ni su tamaño. El tramo ATAK → puente es TCP sin TLS:
  mantenlo en el mismo equipo o en una red local de confianza.
- **La clave lo es todo:** quien la tenga lee y envía en la red. Si se pierde un equipo, genera otra y repártela.

Probado el **19 de diciembre de 2026** con los dos RNode en 433,575 MHz. Con la misma clave llegan los 6 eventos de
prueba en los dos sentidos. Al reiniciar un nodo con otra clave, no recibe nada, aunque use la misma radio y la misma
frecuencia.

<img src="docs/img/pruebas/atak-cifrado-mapa-chat.png" width="100%" alt="ATAK-CIV con BRAVO-1 y su marcador en el mapa de Madrid y el GeoChat con los mensajes recibidos por LoRa cifrada">

<sub>ATAK-CIV en Waydroid: BRAVO-1, su marcador y sus GeoChat llegan por LoRa 433 MHz cifrados con AES-256.</sub>

<img src="docs/img/pruebas/cifrado-lora-433.png" width="100%" alt="Registros de los dos puentes: 6 de 6 eventos recibidos con la misma clave y 0 con otra clave">

<sub>Registros de los dos nodos. Abajo, el nodo B con otra clave no recibe nada. Más detalles en
[docs/PRUEBAS.md](docs/PRUEBAS.md#cifrado-19-12-2026).</sub>

## Radioaficionados

En las bandas de radioaficionado **no se puede cifrar** y hay que **identificarse con el indicativo**. Ahí usa
`--sin-cifrar` (destino **PLAIN**), no actives el cifrado de ATAK y configura `id_callsign` en la interfaz. Más
detalles en [docs/RADIOAFICIONADO.md](docs/RADIOAFICIONADO.md).

> [!WARNING]
> Usa solo frecuencias y potencias permitidas en tu país y con tu licencia. Cada banda tiene sus límites de
> potencia y ciclo de trabajo, y en 433 MHz también son distintos para SRD y para radioaficionado.

## Hoja de ruta

- [x] Puente CoT ↔ Reticulum con códec compacto
- [x] Probado con dos RNode LoRa y ATAK real
- [x] Cifrado por radio con clave de red (AES-256 + HMAC)
- [ ] Walkie Quansheng UV-K5 con Direwolf (AFSK 1200, KISS) e identificación con indicativo
- [ ] Mensajes directos y grupos de chat por destino
- [ ] Eventos grandes (dibujos, rutas) troceados en recursos de Reticulum
- [ ] **Plugin de ATAK** que lleve el puente dentro del móvil (RNode por USB/Bluetooth)
- [ ] Paquete para Raspberry Pi / Termux

## Créditos

- [Reticulum](https://reticulum.network/) y [RNode](https://unsigned.io/rnode/), de Mark Qvist.
- [ATAK-CIV](https://tak.gov/), del TAK Product Center. Este proyecto no está afiliado ni respaldado por ninguno de
  ellos.

## Licencia

[GPL-3.0-or-later](LICENSE).
