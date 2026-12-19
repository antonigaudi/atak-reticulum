#!/usr/bin/env python3
"""Puente CoT <-> Reticulum ("mini TAK Server").

ATAK se conecta por TCP sin TLS (Ajustes > Red > Servidores TAK, protocolo
TCP) a este puente. Cada evento CoT que llega de ATAK:
  - se reenvía al resto de clientes ATAK conectados a este mismo puente;
  - se comprime (cotcodec) y se difunde por Reticulum.
Lo que llega por Reticulum se descomprime y se entrega a todos los clientes.

Por defecto el tráfico de radio va cifrado (destino GROUP, AES-256 + HMAC) con
una clave compartida por todos los puentes de la red. Con --sin-cifrar usa un
destino PLAIN, obligatorio en bandas de radioaficionado.

Uso:
    venv/bin/python puente.py --generar-clave red.clave   # una vez; copiar a cada nodo
    venv/bin/python puente.py --rnsconfig nodos/nodoA --port 8087 --clave red.clave
"""

import argparse
import asyncio
import logging
import math
import os
import signal
import sys
import threading
import time

import RNS

import cotcodec

APP_NAME = "atakcot"
ASPECT = "broadcast"

log = logging.getLogger("puente")

KEY_LEN = 64  # AES-256-CBC + HMAC-SHA256 (RNS Token)


def generate_key(path):
    """Crea un fichero de clave nuevo (hex, solo legible por el dueño)."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(os.urandom(KEY_LEN).hex() + "\n")


def group_identity(key):
    """Identidad RNS determinista a partir de la clave de red.

    Solo sirve para que el hash del destino GROUP sea común a todos los puentes;
    el cifrado lo hace la propia clave (RNS Token). Se usa HKDF para que la
    identidad no revele nada de la clave.
    """
    prv = RNS.Cryptography.hkdf(length=64, derive_from=key, salt=b"atakcot-group-identity")
    return RNS.Identity.from_bytes(prv)


def load_key(path):
    with open(path) as f:
        txt = f.read().strip()
    try:
        key = bytes.fromhex(txt)
    except ValueError:
        raise ValueError(f"{path}: la clave debe estar en hexadecimal")
    if len(key) != KEY_LEN:
        raise ValueError(f"{path}: la clave debe tener {KEY_LEN} bytes ({KEY_LEN * 2} caracteres hex)")
    return key


def dist_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


class Bridge:
    def __init__(self, args):
        self.args = args
        self.loop = None
        self.clients = set()          # asyncio.StreamWriter
        self.cache = {}               # uid -> xml recibido por radio (para nuevos clientes)
        self.pli_state = {}           # uid -> (t_envío, lat, lon)
        self.pli_pending = {}         # uid -> (xml, lat, lon) retenido por limitación
        self.stats = {"rx_tcp": 0, "tx_rns": 0, "rx_rns": 0, "drop_big": 0,
                      "throttled": 0, "bytes_tx": 0}
        self.tx_lock = threading.Lock()

    # ---------------- Reticulum ----------------
    def start_rns(self):
        self.reticulum = RNS.Reticulum(configdir=self.args.rnsconfig,
                                       loglevel=self.args.rnsloglevel)
        # Todos los puentes de una red deben compartir el mismo hash de destino.
        # PLAIN: sin identidad, el hash depende solo del nombre y va en claro.
        # GROUP: cifra con la clave común; RNS le exige una identidad, que se
        # deriva de la clave (misma clave -> misma identidad -> mismo hash; otra
        # clave -> otro destino, así que redes distintas no se ven entre sí).
        key = self.args.key
        if key is None:
            dtype, ident = RNS.Destination.PLAIN, None
        else:
            dtype, ident = RNS.Destination.GROUP, group_identity(key)
        self.rx_dest = RNS.Destination(ident, RNS.Destination.IN, dtype, APP_NAME, ASPECT)
        self.tx_dest = RNS.Destination(ident, RNS.Destination.OUT, dtype, APP_NAME, ASPECT)
        if key is not None:
            self.rx_dest.load_private_key(key)
            self.tx_dest.load_private_key(key)
            self.mdu = RNS.Packet.ENCRYPTED_MDU
        else:
            self.mdu = RNS.Packet.PLAIN_MDU
        self.rx_dest.set_packet_callback(self.on_rns_packet)
        log.info("Destino RNS %s (%s, máx. %d B)  interfaces: %s",
                 RNS.prettyhexrep(self.rx_dest.hash),
                 "SIN CIFRAR" if key is None else "cifrado AES-256", self.mdu,
                 ", ".join(str(i) for i in RNS.Transport.interfaces))

    def rns_send(self, payload, uid):
        if len(payload) > self.mdu:
            self.stats["drop_big"] += 1
            log.warning("Evento %s demasiado grande (%d B > %d), descartado",
                        uid, len(payload), self.mdu)
            return
        with self.tx_lock:
            RNS.Packet(self.tx_dest, payload, create_receipt=False).send()
        self.stats["tx_rns"] += 1
        self.stats["bytes_tx"] += len(payload)
        log.info("-> RNS %s (%d B)", uid, len(payload))

    def on_rns_packet(self, data, packet):
        try:
            xml = cotcodec.decode(data)
        except Exception as e:
            log.warning("Paquete RNS no válido (%d B): %s", len(data), e)
            return
        self.stats["rx_rns"] += 1
        rssi = getattr(packet, "rssi", None)
        snr = getattr(packet, "snr", None)
        uid = xml.split(b'uid="', 1)[1].split(b'"', 1)[0].decode(errors="replace")
        log.info("<- RNS %s (%d B, RSSI %s, SNR %s)", uid, len(data), rssi, snr)
        if b'type="t-x-d-d"' in xml:
            self.cache.pop(uid, None)
        else:
            stale = xml.split(b'stale="', 1)[1].split(b'"', 1)[0].decode()
            st = cotcodec._parse_time(stale)
            self.cache[uid] = (xml, st.timestamp() if st else time.time() + 120)
        self.loop.call_soon_threadsafe(self.fanout, xml, None)

    # ---------------- TCP / ATAK ----------------
    def fanout(self, xml, origin):
        for w in list(self.clients):
            if w is origin:
                continue
            try:
                w.write(xml)
            except Exception:
                self.clients.discard(w)

    async def handle_client(self, reader, writer):
        peer = writer.get_extra_info("peername")
        log.info("Cliente ATAK conectado: %s", peer)
        self.clients.add(writer)
        # Estado conocido de la radio para el cliente nuevo
        now = time.time()
        for uid, (xml, stale) in list(self.cache.items()):
            if stale < now:
                self.cache.pop(uid, None)
            else:
                writer.write(xml)
        splitter = cotcodec.CotStreamSplitter()
        try:
            while True:
                data = await reader.read(65536)
                if not data:
                    break
                for raw in splitter.feed(data):
                    self.handle_event(raw, writer)
                await writer.drain()
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        finally:
            self.clients.discard(writer)
            writer.close()
            log.info("Cliente ATAK desconectado: %s", peer)

    def handle_event(self, raw, writer):
        self.stats["rx_tcp"] += 1
        try:
            payload, ev = cotcodec.encode(raw)
        except Exception as e:
            log.warning("CoT no válido desde ATAK: %s", e)
            return
        uid, typ = ev.get("uid", ""), ev.get("type", "")
        if cotcodec.is_ping(ev):
            if typ == "t-x-c-t":
                writer.write(cotcodec.make_pong())
            return
        log.debug("<- TCP %s %s", typ, uid)
        self.fanout(raw, writer)

        # Limitación de posiciones propias (PLI: a-*, how m-g/h-e con <contact endpoint>)
        if typ.startswith("a-f-") and ev.find("detail/contact[@endpoint]") is not None:
            pt = ev.find("point")
            lat, lon = float(pt.get("lat")), float(pt.get("lon"))
            last = self.pli_state.get(uid)
            now = time.monotonic()
            if last and now - last[0] < self.args.pli_interval and \
                    dist_m(lat, lon, last[1], last[2]) < self.args.pli_distance:
                self.pli_pending[uid] = (payload, lat, lon)
                self.stats["throttled"] += 1
                return
            self.pli_pending.pop(uid, None)
            self.pli_state[uid] = (now, lat, lon)
        self.rns_send(payload, uid)

    async def pli_flusher(self):
        while True:
            await asyncio.sleep(1)
            now = time.monotonic()
            for uid, (payload, lat, lon) in list(self.pli_pending.items()):
                last = self.pli_state.get(uid)
                if not last or now - last[0] >= self.args.pli_interval:
                    del self.pli_pending[uid]
                    self.pli_state[uid] = (now, lat, lon)
                    self.rns_send(payload, uid)

    async def stats_logger(self):
        while True:
            await asyncio.sleep(self.args.stats_interval)
            log.info("Estadísticas: %s clientes=%d", self.stats, len(self.clients))

    async def run(self):
        self.loop = asyncio.get_running_loop()
        self.start_rns()
        server = await asyncio.start_server(self.handle_client, self.args.host, self.args.port)
        log.info("Escuchando CoT TCP en %s:%d", self.args.host, self.args.port)
        stop = asyncio.Event()
        for s in (signal.SIGINT, signal.SIGTERM):
            self.loop.add_signal_handler(s, stop.set)
        tasks = [asyncio.create_task(self.pli_flusher())]
        if self.args.stats_interval > 0:
            tasks.append(asyncio.create_task(self.stats_logger()))
        async with server:
            await stop.wait()
        for t in tasks:
            t.cancel()
        log.info("Saliendo. %s", self.stats)
        RNS.Reticulum.exit_handler()


def main():
    ap = argparse.ArgumentParser(description="Puente CoT (ATAK) <-> Reticulum")
    ap.add_argument("--rnsconfig", default=None, help="Directorio de configuración RNS")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8087)
    ap.add_argument("--pli-interval", type=float, default=30.0,
                    help="Segundos mínimos entre posiciones propias por radio")
    ap.add_argument("--pli-distance", type=float, default=50.0,
                    help="Metros de movimiento que fuerzan enviar la posición antes")
    ap.add_argument("--stats-interval", type=float, default=300.0)
    ap.add_argument("--rnsloglevel", type=int, default=RNS.LOG_NOTICE)
    ap.add_argument("-v", "--verbose", action="store_true")
    cif = ap.add_mutually_exclusive_group()
    cif.add_argument("--clave", metavar="FICHERO",
                     help="Clave de la red (la misma en todos los puentes); cifra la radio")
    cif.add_argument("--sin-cifrar", action="store_true",
                     help="No cifrar (obligatorio en bandas de radioaficionado)")
    cif.add_argument("--generar-clave", metavar="FICHERO",
                     help="Crea un fichero de clave nuevo y sale")
    args = ap.parse_args()
    if args.generar_clave:
        try:
            generate_key(args.generar_clave)
        except FileExistsError:
            ap.error(f"{args.generar_clave} ya existe; no se sobrescribe")
        print(f"Clave creada en {args.generar_clave}. Cópiala a cada puente de la red "
              "por un medio seguro (no por radio).")
        sys.exit(0)
    if args.clave:
        try:
            args.key = load_key(args.clave)
        except (OSError, ValueError) as e:
            ap.error(str(e))
    elif args.sin_cifrar:
        args.key = None
    else:
        ap.error("indica --clave FICHERO (crea una con --generar-clave) o --sin-cifrar "
                 "(solo para bandas de radioaficionado)")
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    try:
        asyncio.run(Bridge(args).run())
    except KeyboardInterrupt:
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
