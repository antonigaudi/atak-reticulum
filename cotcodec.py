"""Codificación compacta de eventos CoT para enviarlos por Reticulum.

Formato del paquete (versión 1):

    byte 0      : versión (1)
    int32       : latitud  * 1e7
    int32       : longitud * 1e7
    int32       : hae en decímetros (0x7FFFFFFF = desconocido)
    uint16      : ce en metros (65535 = 9999999)
    uint16      : le en metros (65535 = 9999999)
    uint32      : segundos hasta stale
    resto       : zlib (diccionario prefijado) de "uid\\0type\\0how\\0<detail>"

Al recibir se reconstruye el evento con time/start = ahora y
stale = ahora + segundos.
"""

import re
import struct
import time
import zlib
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

VERSION = 1
HDR = struct.Struct(">BiiiHHI")
UNKNOWN_HAE = 0x7FFFFFFF

# Cadenas frecuentes en CoT de ATAK: mejoran mucho la compresión de
# paquetes pequeños. NO cambiar sin subir VERSION (rompe la compatibilidad).
ZDICT = (
    b'<detail><contact callsign="" endpoint="*:-1:stcp"/>'
    b'<__group name="Cyan" role="Team Member"/><status battery="100"/>'
    b'<track course="0.0" speed="0.0"/><uid Droid=""/>'
    b'<precisionlocation altsrc="GPS" geopointsrc="GPS"/>'
    b'<__chat parent="RootContactGroup" groupOwner="false" messageId="" '
    b'chatroom="All Chat Rooms" id="All Chat Rooms" senderCallsign="">'
    b'<chatgrp uid0="" uid1="All Chat Rooms" id="All Chat Rooms"/></__chat>'
    b'<link uid="" type="a-f-G-U-C" relation="p-p"/>'
    b'<remarks source="BAO.F.ATAK." to="All Chat Rooms" time="">'
    b'</remarks><__serverdestination destinations=""/>'
    b'<marti><dest callsign=""/></marti>'
    b'<color argb="-1"/><usericon iconsetpath="COT_MAPPING_2525B/a-u/a-u-G"/>'
    b'<archive/><link_attr/><strokeColor value=""/><strokeWeight value="3.0"/>'
    b'<fillColor value=""/><labels_on value="false"/>'
    b'<_medevac_ medline_remarks="" zone_prot_selection="0"/>'
    b'</detail>GeoChat.ANDROID-b-t-fa-f-G-U-Ch-gm-gh-e'
)

# Elementos que no aportan nada al otro lado y ocupan mucho aire.
DROP_TAGS = {"takv", "_flow-tags_", "__serverdestination"}

PING_TYPES = ("t-x-c-t", "t-x-takp")


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def _parse_time(s):
    try:
        s = s.rstrip("Z")
        if "." in s:
            base, frac = s.split(".", 1)
            dt = datetime.strptime(base, "%Y-%m-%dT%H:%M:%S")
            dt = dt.replace(microsecond=int((frac + "000000")[:6]))
        else:
            dt = datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")
        return dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _num(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _enc_err(v):
    if v >= 65535 or v < 0:
        return 65535
    return int(round(v))


def _dec_err(v):
    return 9999999.0 if v == 65535 else float(v)


def is_ping(ev):
    return ev.get("type", "").startswith(PING_TYPES)


def strip_detail(detail):
    """Quita elementos inútiles y neutraliza el endpoint de contacto."""
    if detail is None:
        return
    for child in list(detail):
        if child.tag in DROP_TAGS:
            detail.remove(child)
        elif child.tag == "contact" and "endpoint" in child.attrib:
            # La IP del cliente no sirve al otro lado de la radio: que ATAK
            # envíe los mensajes directos al "servidor" (el puente).
            child.set("endpoint", "*:-1:stcp")


def encode(xml_bytes, min_stale=None):
    """XML de un evento CoT -> bytes compactos. Devuelve (bytes, Element)."""
    ev = ET.fromstring(xml_bytes)
    if ev.tag != "event":
        raise ValueError("no es un <event>")
    pt = ev.find("point")
    lat = _num(pt.get("lat") if pt is not None else None, 0.0)
    lon = _num(pt.get("lon") if pt is not None else None, 0.0)
    hae = _num(pt.get("hae") if pt is not None else None, 9999999.0)
    ce = _num(pt.get("ce") if pt is not None else None, 9999999.0)
    le = _num(pt.get("le") if pt is not None else None, 9999999.0)

    now = datetime.now(timezone.utc)
    stale = _parse_time(ev.get("stale", "")) or now + timedelta(minutes=2)
    stale_s = max(0, int((stale - now).total_seconds()))
    if min_stale:
        stale_s = max(stale_s, int(min_stale))
    stale_s = min(stale_s, 0xFFFFFFFF)

    hae_dm = UNKNOWN_HAE if abs(hae) >= 9999999 else int(round(hae * 10))

    detail = ev.find("detail")
    strip_detail(detail)
    detail_xml = ET.tostring(detail, encoding="utf-8") if detail is not None else b""
    detail_xml = re.sub(rb">\s+<", b"><", detail_xml)

    body = b"\0".join([
        ev.get("uid", "").encode(),
        ev.get("type", "").encode(),
        ev.get("how", "h-g-i-g-o").encode(),
        detail_xml,
    ])
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9, zlib.Z_DEFAULT_STRATEGY, ZDICT)
    z = c.compress(body) + c.flush()

    hdr = HDR.pack(VERSION, int(round(lat * 1e7)), int(round(lon * 1e7)),
                   hae_dm, _enc_err(ce), _enc_err(le), stale_s)
    return hdr + z, ev


def decode(data):
    """bytes compactos -> XML del evento CoT (bytes, con time = ahora)."""
    if len(data) < HDR.size:
        raise ValueError("paquete demasiado corto")
    ver, lat, lon, hae_dm, ce, le, stale_s = HDR.unpack_from(data)
    if ver != VERSION:
        raise ValueError(f"versión de paquete desconocida: {ver}")
    d = zlib.decompressobj(-15, ZDICT)
    body = d.decompress(data[HDR.size:]) + d.flush()
    uid, typ, how, detail_xml = body.split(b"\0", 3)

    now = datetime.now(timezone.utc)
    ev = ET.Element("event", {
        "version": "2.0",
        "uid": uid.decode(),
        "type": typ.decode(),
        "how": how.decode(),
        "time": _iso(now),
        "start": _iso(now),
        "stale": _iso(now + timedelta(seconds=stale_s)),
    })
    hae = 9999999.0 if hae_dm == UNKNOWN_HAE else hae_dm / 10.0
    ET.SubElement(ev, "point", {
        "lat": f"{lat / 1e7:.7f}",
        "lon": f"{lon / 1e7:.7f}",
        "hae": f"{hae:.1f}",
        "ce": f"{_dec_err(ce):.1f}",
        "le": f"{_dec_err(le):.1f}",
    })
    if detail_xml:
        ev.append(ET.fromstring(detail_xml))
    return ET.tostring(ev, encoding="utf-8")


def make_pong(now=None):
    now = now or datetime.now(timezone.utc)
    return (
        '<event version="2.0" uid="takPong" type="t-x-c-t-r" how="h-g-i-g-o" '
        f'time="{_iso(now)}" start="{_iso(now)}" '
        f'stale="{_iso(now + timedelta(seconds=20))}">'
        '<point lat="0.0" lon="0.0" hae="0.0" ce="9999999.0" le="9999999.0"/>'
        '<detail/></event>'
    ).encode()


class CotStreamSplitter:
    """Separa un flujo TCP de ATAK en eventos <event>...</event> completos."""

    END = b"</event>"
    MAX_BUF = 1 << 20

    def __init__(self):
        self.buf = b""

    def feed(self, data):
        self.buf += data
        out = []
        while True:
            start = self.buf.find(b"<event")
            if start < 0:
                # Conservar un posible inicio cortado ("<eve")
                self.buf = self.buf[-8:]
                break
            end = self.buf.find(self.END, start)
            if end < 0:
                self.buf = self.buf[start:]
                if len(self.buf) > self.MAX_BUF:
                    self.buf = b""
                break
            end += len(self.END)
            out.append(self.buf[start:end])
            self.buf = self.buf[end:]
        return out


def now_ts():
    return time.monotonic()
