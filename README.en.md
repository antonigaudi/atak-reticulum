<div align="center">

# atak-reticulum

**ATAK with no internet, no server and no coverage.<br>
ATAK positions, GeoChat and markers over LoRa radio on [Reticulum](https://reticulum.network/).**

[🇪🇸 Español](README.md) · 🇬🇧 English

![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0--or--later-blue?style=for-the-badge)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Status: tested over the air](https://img.shields.io/badge/status-tested_over_the_air-2ea44f?style=for-the-badge)

![ATAK-CIV 4.6](https://img.shields.io/badge/ATAK--CIV-4.6-6b7d2b?style=flat-square)
![Reticulum 1.6.2](https://img.shields.io/badge/Reticulum-1.6.2-8a4fbe?style=flat-square)
![RNode LoRa 433 / 868 / 915](https://img.shields.io/badge/RNode_LoRa-433,_868,_915_MHz-orange?style=flat-square)
![ATAK unmodified](https://img.shields.io/badge/ATAK-unmodified-555?style=flat-square)

<img src="docs/img/atak-geochat-lora.png" width="100%" alt="ATAK-CIV showing contact BRAVO-1 on the map and its GeoChat message received over LoRa 433 MHz">

<sub>Real ATAK-CIV on Waydroid: BRAVO-1 shows up on the map and its GeoChat arrives over LoRa 433 MHz via Reticulum (test of 16 Dec 2026).</sub>

Docs (Spanish): [Architecture](docs/ARQUITECTURA.md) · [Packet format](docs/FORMATO.md) · [Tests](docs/PRUEBAS.md) · [Amateur radio](docs/RADIOAFICIONADO.md)

</div>

## The idea

ATAK needs a **TAK Server** (or a multicast IP network) to share positions and messages. Out in the field, with no
coverage, there isn't one. Reticulum works there: it is an encrypted, infrastructure-free network stack that runs
just as well over LoRa, packet radio, serial or TCP.

**atak-reticulum** is a **bridge**. It acts as a local mini TAK Server for ATAK and carries every CoT event over
Reticulum, compressed to fit in a single radio packet.

<p align="center"><img src="docs/img/architecture.en.png" width="100%" alt="Diagram: ATAK connects over TCP to puente.py, which compresses each CoT event from 685 to 111 B and sends it over Reticulum and a LoRa RNode to the other device"></p>

- **ATAK is not modified.** It connects as it would to any TAK server, over plain TCP.
- **Encrypted over the air.** AES-256 + HMAC with a key shared by the network, like a Meshtastic channel PSK.
  Without the key, positions and chats cannot be read.
- **One event, one packet.** An ATAK PLI is ~685 B of XML and goes on air as **111 B**.
- **Built for slow links.** Own positions are rate-limited (one every 30 s, sooner if you move more than 50 m), and
  ATAK pings are answered locally so they never reach the air.
- **LoRa on 433, 868/869 and 915 MHz** with any RNode, and **any other Reticulum interface**: KISS/Direwolf at 1200 baud, serial, TCP, I2P…

## Status

Tested on **16 December 2026** with two RNodes (Heltec LoRa32 v2) on 433.575 MHz (BW 125 kHz, SF8, CR 4/5, 10 dBm)
and real ATAK-CIV 4.6 on Waydroid:

| Test | Result |
|---|---|
| PLI A → B and B → A | ✅ contact shows on the other map |
| GeoChat (*All Chat Rooms*) | ✅ |
| Markers (hostile points, etc.) | ✅ |
| ATAK ping/pong answered locally | ✅ no airtime used |
| PLI rate limiting (30 s / 50 m) | ✅ |
| Cache for late clients (honours `stale`) | ✅ |
| AES-256 encryption over the air; a node with another key receives nothing (2026-12-19) | ✅ [screenshots](docs/PRUEBAS.md#cifrado-19-12-2026) |
| Link | RSSI −52…−57 dBm, SNR ≈ 12 dB |

| CoT event | ATAK XML | Compressed | On air, encrypted |
|---|---:|---:|---:|
| Position (PLI) | 685 B | **111 B** | 160 B |
| GeoChat | 916 B | **188 B** | 240 B |
| Marker | 613 B | **213 B** | 272 B |

A compressed event can be up to 383 B when encrypted (464 B unencrypted). Encryption adds 48–64 B: IV, padding and
HMAC.

## Quick start

You need Python 3.11+ and at least one [RNode](https://unsigned.io/rnode/) (or any Reticulum interface).

```bash
git clone https://github.com/antonigaudi/atak-reticulum.git
cd atak-reticulum
python3 -m venv venv
venv/bin/pip install -r requirements.txt

# Create the network key ONCE and copy it to every device (USB, scp…; never over the air)
venv/bin/python puente.py --generar-clave red.clave

# Check the serial port and frequency in nodos/nodoA/config
venv/bin/python puente.py --rnsconfig nodos/nodoA --port 8087 --clave red.clave
```

Every bridge on the network must use **the same key file**. A bridge with a different key uses a different
Reticulum address and does not see the traffic. `*.clave` files are in `.gitignore`.

In ATAK: **Settings → Network → TAK Servers → Add**, with the PC's IP, port `8087` and protocol **TCP**. You can also
import [`atak/puente-reticulum.pref`](atak/puente-reticulum.pref) with *Import → Local SD* (edit the IP first).

To test on one PC with two RNodes, [`arrancar.sh`](arrancar.sh) starts nodes A (`:8087`) and B (`:8088`) with the
key `nodos/red.clave` (created if missing), and
[`pruebas/cliente_prueba.py`](pruebas/cliente_prueba.py) acts as a second ATAK:

```bash
./arrancar.sh
venv/bin/python pruebas/cliente_prueba.py --port 8088 --send pli,chat,marker --callsign BRAVO-1
```

### `puente.py` options

| Option | Default | What it does |
|---|---|---|
| `--clave FILE` | | Network key: encrypts everything sent over the air |
| `--generar-clave FILE` | | Creates a new key (never overwrites) and exits |
| `--sin-cifrar` | | No encryption, for amateur bands only |
| `--rnsconfig DIR` | `~/.reticulum` | Reticulum config used by the bridge |
| `--host`, `--port` | `0.0.0.0`, `8087` | Where it listens for ATAK |
| `--pli-interval S` | `30` | Minimum seconds between own positions |
| `--pli-distance M` | `50` | Metres moved that send the position early |
| `--stats-interval S` | `300` | How often stats are logged (0 = never) |
| `-v` | | Verbose logging |

You must pass either `--clave` or `--sin-cifrar`: the bridge never runs unencrypted by accident.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Codec tests need no radio.

## LoRa bands

The bridge does not care about the frequency: Reticulum handles the radio. It works on the three common LoRa bands;
you just need an RNode for that band (boards come in 433 or 868/915 MHz versions) and to change `frequency` and
`txpower` in the node config.

| Band | Region | Example `frequency` | Notes |
|---|---|---|---|
| **433 MHz** | Europe and others | `433575000` | SRD 10 mW, or amateur radio with a licence. **Tested band.** |
| **868/869 MHz** | Europe (EU868) | `869525000` | 869.4–869.65 MHz sub-band: up to 500 mW, 10 % duty cycle |
| **915 MHz** | Americas, Australia (ISM 902–928) | `914875000` | Higher power allowed; check your local rules |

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

Every node on the network must use the same frequency, bandwidth, SF and CR.

## Encryption

ISM/SRD bands (433 MHz SRD, 868/869 MHz, 915 MHz) allow encryption, just as Meshtastic and MeshCore use it. With
`--clave`, the bridge uses a Reticulum **GROUP** destination: every packet is encrypted with AES-256-CBC and
authenticated with HMAC-SHA256. Packets with a different key, or tampered ones, are dropped.

- **What it protects:** the content (positions, callsigns, chats, markers).
- **What it does not:** the fact that someone is transmitting, or packet sizes. The ATAK → bridge hop is TCP without
  TLS: keep it on the same device or a trusted local network.
- **The key is everything:** whoever has it can read and send on the network. If a device is lost, generate a new
  one and redistribute it.

Tested on **19 December 2026** with both RNodes on 433.575 MHz. With the same key, all 6 test events arrive in both
directions. When one node is restarted with another key, it receives nothing, even on the same radio and frequency.

<img src="docs/img/pruebas/atak-cifrado-mapa-chat.png" width="100%" alt="ATAK-CIV showing BRAVO-1 and its marker on the Madrid map, and the GeoChat with messages received over encrypted LoRa">

<sub>ATAK-CIV on Waydroid: BRAVO-1, its marker and its GeoChat messages arrive over LoRa 433 MHz, AES-256 encrypted.</sub>

<img src="docs/img/pruebas/cifrado-lora-433.png" width="100%" alt="Logs of both bridges: 6 of 6 events received with the same key, 0 with a different key">

<sub>Logs from both nodes (in Spanish). At the bottom, node B with another key receives nothing. More details in
[docs/PRUEBAS.md](docs/PRUEBAS.md#cifrado-19-12-2026).</sub>

## Amateur radio

On amateur bands **encryption is not allowed** and you **must identify with your callsign**. There, use
`--sin-cifrar` (a **PLAIN** destination), do not enable ATAK encryption, and set `id_callsign` on the interface.

> [!WARNING]
> Only use frequencies and power levels allowed in your country and by your licence. Each band has its own power
> and duty-cycle limits, and at 433 MHz they differ for SRD and amateur radio.

## Roadmap

- [x] CoT ↔ Reticulum bridge with a compact codec
- [x] Tested with two LoRa RNodes and real ATAK
- [ ] Quansheng UV-K5 handheld via Direwolf (AFSK 1200, KISS) with callsign ID
- [ ] Direct messages and chat groups per destination
- [ ] Large events (drawings, routes) split into Reticulum resources
- [ ] **ATAK plugin** that runs the bridge on the phone (RNode over USB/Bluetooth)
- [ ] Package for Raspberry Pi / Termux

## Credits

- [Reticulum](https://reticulum.network/) and [RNode](https://unsigned.io/rnode/) by Mark Qvist.
- [ATAK-CIV](https://tak.gov/) by the TAK Product Center. This project is not affiliated with or endorsed by either.

## License

[GPL-3.0-or-later](LICENSE).
