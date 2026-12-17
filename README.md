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

```
  ATAK (móvil / Waydroid)                                            ATAK (otro equipo)
        │  CoT XML por TCP                                                  ▲
        ▼                                                                   │
  ┌──────────────┐   ~110 B    ┌────────┐    LoRa    ┌────────┐   ~110 B   ┌──────────────┐
  │  puente.py   │ ──────────► │ RNode  │ ))))  (((( │ RNode  │ ─────────► │  puente.py   │
  │ (TAK Server) │  Reticulum  └────────┘            └────────┘ Reticulum  │ (TAK Server) │
  └──────────────┘                                                         └──────────────┘
```

- **ATAK no se modifica.** Se conecta como a cualquier servidor TAK, por TCP y sin TLS.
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
| Enlace | RSSI −52…−57 dBm, SNR ≈ 12 dB |

| Evento CoT | XML de ATAK | Por radio | Límite RNS (sin cifrar) |
|---|---:|---:|---:|
| Posición (PLI) | 685 B | **111 B** | 464 B |
| GeoChat | 916 B | **188 B** | 464 B |
| Marcador | 613 B | **213 B** | 464 B |

## Inicio rápido

Necesitas Python 3.11 o superior y al menos un [RNode](https://unsigned.io/rnode/) (o cualquier interfaz de
Reticulum).

```bash
git clone https://github.com/antonigaudi/atak-reticulum.git
cd atak-reticulum
python3 -m venv venv
venv/bin/pip install -r requirements.txt

# Revisa el puerto serie y la frecuencia en nodos/nodoA/config
venv/bin/python puente.py --rnsconfig nodos/nodoA --port 8087
```

En ATAK: **Ajustes → Red → Servidores TAK → Añadir**, con la IP del PC, puerto `8087` y protocolo **TCP**. También
puedes importar [`atak/puente-reticulum.pref`](atak/puente-reticulum.pref) con *Import → Local SD* (cambia antes la IP).

Para probar en un solo PC con dos RNode, [`arrancar.sh`](arrancar.sh) levanta los nodos A (`:8087`) y B (`:8088`), y
[`pruebas/cliente_prueba.py`](pruebas/cliente_prueba.py) simula un segundo ATAK:

```bash
./arrancar.sh
venv/bin/python pruebas/cliente_prueba.py --port 8088 --send pli,chat,marker --callsign BRAVO-1
```

### Opciones de `puente.py`

| Opción | Por defecto | Qué hace |
|---|---|---|
| `--rnsconfig DIR` | `~/.reticulum` | Configuración de Reticulum que usa el puente |
| `--host`, `--port` | `0.0.0.0`, `8087` | Dónde escucha a ATAK |
| `--pli-interval S` | `30` | Segundos mínimos entre posiciones propias |
| `--pli-distance M` | `50` | Metros que adelantan el envío de la posición |
| `--stats-interval S` | `300` | Cada cuánto escribe estadísticas (0 = nunca) |
| `-v` | | Registro detallado |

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

## Radioaficionados

En las bandas de radioaficionado **no se puede cifrar** y hay que **identificarse con el indicativo**. Por eso el
puente usa un destino Reticulum **PLAIN** (sin cifrar). No actives el cifrado de ATAK y configura `id_callsign` en
la interfaz. Más detalles en [docs/RADIOAFICIONADO.md](docs/RADIOAFICIONADO.md).

> [!WARNING]
> Usa solo frecuencias y potencias permitidas en tu país y con tu licencia. Cada banda tiene sus límites de
> potencia y ciclo de trabajo, y en 433 MHz también son distintos para SRD y para radioaficionado.

## Hoja de ruta

- [x] Puente CoT ↔ Reticulum con códec compacto
- [x] Probado con dos RNode LoRa y ATAK real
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
