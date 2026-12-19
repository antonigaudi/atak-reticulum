#!/usr/bin/env python3
"""Genera el diagrama de arquitectura del README (español e inglés).

Uso: python3 docs/img/make_diagram.py
Salida: docs/img/arquitectura.png y docs/img/architecture.en.png
Necesita Pillow y la fuente Noto Sans / Noto Sans Mono (variables) del sistema.
"""
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
S = 3                      # supersampling
W, H = 1600, 900           # unidades de diseño
OUT_W = 2400               # ancho final del PNG

BG = (13, 17, 23)
PANEL = (22, 27, 34)
PANEL2 = (28, 34, 43)
BORDER = (48, 54, 61)
TEXT = (230, 237, 243)
MUTED = (139, 148, 158)
ATAK = (155, 190, 90)
BRIDGE = (86, 196, 150)
RNS = (163, 113, 247)
RADIO = (240, 136, 62)

TXT = {
    "es": {
        "title": "Cómo funciona atak-reticulum",
        "subtitle": "ATAK sin servidor ni internet: cada evento CoT viaja por Reticulum en un solo paquete de radio",
        "side_a": "EQUIPO A", "side_b": "EQUIPO B", "air": "EL PAQUETE",
        "atak_sub": "CIV · iTAK · WinTAK — sin modificar",
        "tcp": "CoT XML por TCP · ~685 B",
        "bridge_sub": "mini TAK Server local",
        "chips": ["Códec: XML a binario + zlib", "Limita PLI: 30 s / 50 m", "Responde pings en local",
                  "Caché hasta «stale»"],
        "pkt": "1 evento = 1 paquete · ~111 B",
        "rns_sub": "destino cifrado AES-256 atakcot.broadcast",
        "rnode_sub": "módem LoRa por USB",
        "bands": "LoRa 433 · 868 · 915 MHz",
        "size_t": "Tamaño de una posición (PLI)",
        "xml": "XML de ATAK", "radio": "Por radio",
        "fmt_t": "Paquete por radio",
        "hdr": "cabecera 21 B", "hdr2": "lat · lon · alt · error · stale",
        "body": "detalle comprimido ~90 B", "body2": "zlib + diccionario de CoT",
        "test": "Prueba real · 433,575 MHz · SF8 · RSSI −54 dBm · SNR 12 dB",
        "other": "También: KISS / Direwolf, serie, TCP, I2P…",
        "out": "arquitectura.png",
    },
    "en": {
        "title": "How atak-reticulum works",
        "subtitle": "ATAK with no server or internet: every CoT event travels over Reticulum in a single radio packet",
        "side_a": "DEVICE A", "side_b": "DEVICE B", "air": "THE PACKET",
        "atak_sub": "CIV · iTAK · WinTAK — unmodified",
        "tcp": "CoT XML over TCP · ~685 B",
        "bridge_sub": "local mini TAK Server",
        "chips": ["Codec: XML to binary + zlib", "PLI limit: 30 s / 50 m", "Answers pings locally",
                  "Cache until “stale”"],
        "pkt": "1 event = 1 packet · ~111 B",
        "rns_sub": "AES-256 encrypted atakcot.broadcast",
        "rnode_sub": "LoRa modem over USB",
        "bands": "LoRa 433 · 868 · 915 MHz",
        "size_t": "Size of one position (PLI)",
        "xml": "ATAK XML", "radio": "On air",
        "fmt_t": "Radio packet",
        "hdr": "header 21 B", "hdr2": "lat · lon · alt · error · stale",
        "body": "compressed detail ~90 B", "body2": "zlib + CoT dictionary",
        "test": "Real test · 433.575 MHz · SF8 · RSSI −54 dBm · SNR 12 dB",
        "other": "Also: KISS / Direwolf, serial, TCP, I2P…",
        "out": "architecture.en.png",
    },
}


def fpath(q):
    return subprocess.check_output(["fc-match", "-f", "%{file}", q]).decode()


SANS = fpath("Noto Sans")
MONO = fpath("Noto Sans Mono")
_fonts = {}


def font(size, weight=400, mono=False):
    key = (size, weight, mono)
    if key not in _fonts:
        f = ImageFont.truetype(MONO if mono else SANS, int(size * S))
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        _fonts[key] = f
    return _fonts[key]


class Canvas:
    def __init__(self):
        self.im = Image.new("RGB", (W * S, H * S), BG)
        self.d = ImageDraw.Draw(self.im)

    def s(self, *v):
        return [x * S for x in v]

    def box(self, x0, y0, x1, y1, fill=PANEL, outline=BORDER, r=14, w=1.5):
        self.d.rounded_rectangle(self.s(x0, y0, x1, y1), r * S, fill=fill, outline=outline, width=int(w * S))

    def text(self, x, y, s, size, weight=400, color=TEXT, anchor="la", mono=False):
        self.d.text((x * S, y * S), s, font=font(size, weight, mono), fill=color, anchor=anchor)

    def line(self, pts, color=MUTED, w=2.5):
        self.d.line([(x * S, y * S) for x, y in pts], fill=color, width=int(w * S), joint="curve")

    def arrow(self, x0, y0, x1, y1, color=MUTED, w=2.5, head=10):
        self.line([(x0, y0), (x1, y1)], color, w)
        import math
        a = math.atan2(y1 - y0, x1 - x0)
        p = [(x1, y1),
             (x1 - head * math.cos(a) + head * 0.55 * math.sin(a), y1 - head * math.sin(a) - head * 0.55 * math.cos(a)),
             (x1 - head * math.cos(a) - head * 0.55 * math.sin(a), y1 - head * math.sin(a) + head * 0.55 * math.cos(a))]
        self.d.polygon([(x * S, y * S) for x, y in p], fill=color)

    def dot(self, x, y, r, color):
        self.d.ellipse(self.s(x - r, y - r, x + r, y + r), fill=color)


def node(c, x0, y0, x1, y1, accent, title, sub, mono_title=False):
    c.box(x0, y0, x1, y1, fill=PANEL)
    c.d.rounded_rectangle(c.s(x0, y0, x0 + 6, y1), 3 * S, fill=accent)
    c.text(x0 + 24, y0 + 18, title, 22, 700, TEXT, mono=mono_title)
    c.text(x0 + 24, y0 + 50, sub, 15, 400, MUTED)


def side(c, t, x0, x1, up):
    """Columna de un equipo. up=True: el flujo sube (lado receptor)."""
    cx = (x0 + x1) / 2
    node(c, x0, 150, x1, 230, ATAK, "ATAK", t["atak_sub"])
    # puente
    c.box(x0, 300, x1, 540, fill=PANEL)
    c.d.rounded_rectangle(c.s(x0, 300, x0 + 6, 540), 3 * S, fill=BRIDGE)
    c.text(x0 + 24, 318, "puente.py", 22, 700, TEXT, mono=True)
    c.text(x0 + 24, 350, t["bridge_sub"], 15, 400, MUTED)
    for k, chip in enumerate(t["chips"]):
        y = 390 + k * 36
        c.box(x0 + 24, y, x1 - 24, y + 28, fill=PANEL2, outline=PANEL2, r=8)
        c.dot(x0 + 40, y + 14, 4, BRIDGE)
        c.text(x0 + 54, y + 14, chip, 14.5, 500, TEXT, anchor="lm")
    node(c, x0, 610, x1, 690, RNS, "Reticulum", t["rns_sub"])
    node(c, x0, 760, x1, 840, RADIO, "RNode", t["rnode_sub"])
    # flechas verticales con etiqueta
    for ya, yb, lab in ((230, 300, t["tcp"]), (540, 610, t["pkt"]), (690, 760, "")):
        if up:
            c.arrow(cx, yb - 4, cx, ya + 6, MUTED)
        else:
            c.arrow(cx, ya + 4, cx, yb - 6, MUTED)
        if lab:
            c.text(cx + 14, (ya + yb) / 2, lab, 14, 500, MUTED, anchor="lm")


def draw(lang):
    t = TXT[lang]
    c = Canvas()
    c.text(48, 30, t["title"], 34, 700)
    c.text(48, 80, t["subtitle"], 17, 400, MUTED)

    ax0, ax1, bx0, bx1 = 48, 498, W - 498, W - 48
    for x0, x1, lab in ((ax0, ax1, t["side_a"]), (bx0, bx1, t["side_b"])):
        c.text((x0 + x1) / 2, 128, lab, 13, 700, MUTED, anchor="mm")
    c.text(W / 2, 128, t["air"], 13, 700, MUTED, anchor="mm")
    side(c, t, ax0, ax1, up=False)
    side(c, t, bx0, bx1, up=True)

    # ---- enlace radio entre RNodes
    y = 800
    c.arrow(ax1 + 6, y, bx0 - 8, y, RADIO, 3, 13)
    for k in range(3):
        r = 22 + k * 16
        for cx, a0, a1 in ((ax1 + 40, -55, 55), (bx0 - 40, 125, 235)):
            c.d.arc(c.s(cx - r, y - r, cx + r, y + r), a0, a1, fill=RADIO, width=int(3 * S))
    c.box(W / 2 - 150, y - 62, W / 2 + 150, y - 22, fill=BG, outline=RADIO, r=20)
    c.text(W / 2, y - 42, t["bands"], 16, 700, RADIO, anchor="mm")
    c.text(W / 2, y + 30, t["test"], 13.5, 500, MUTED, anchor="mm")
    c.text(W / 2, y + 54, t["other"], 13.5, 400, MUTED, anchor="mm")

    # ---- columna central: tamaño y formato
    mx0, mx1 = ax1 + 70, bx0 - 70
    c.box(mx0, 150, mx1, 690, fill=PANEL)
    c.text(mx0 + 24, 168, t["size_t"], 17, 700)
    bw = mx1 - mx0 - 48
    for k, (lab, val, col) in enumerate(((t["xml"], 685, MUTED), (t["radio"], 111, BRIDGE))):
        yy = 212 + k * 74
        c.text(mx0 + 24, yy, lab, 14, 500, MUTED)
        c.text(mx1 - 24, yy, f"{val} B", 15, 700, TEXT if k else MUTED, anchor="ra")
        c.box(mx0 + 24, yy + 26, mx0 + 24 + bw, yy + 46, fill=PANEL2, outline=PANEL2, r=6)
        c.box(mx0 + 24, yy + 26, mx0 + 24 + bw * val / 685, yy + 46, fill=col, outline=col, r=6)
    c.text(mx1 - 24, 368, "−84 %", 28, 700, BRIDGE, anchor="ra")

    c.line([(mx0 + 24, 418), (mx1 - 24, 418)], BORDER, 1.5)
    c.text(mx0 + 24, 436, t["fmt_t"], 17, 700)
    yb = 480
    hw = bw * 21 / 111
    c.box(mx0 + 24, yb, mx0 + 24 + hw, yb + 54, fill=RNS, outline=RNS, r=8)
    c.box(mx0 + 24 + hw + 4, yb, mx1 - 24, yb + 54, fill=BRIDGE, outline=BRIDGE, r=8)
    c.text(mx0 + 24 + hw / 2, yb + 27, "21 B", 16, 700, BG, anchor="mm")
    c.text((mx0 + 28 + hw + mx1 - 24) / 2, yb + 27, "~90 B", 16, 700, BG, anchor="mm")
    for k, (a, b, col) in enumerate(((t["hdr"], t["hdr2"], RNS), (t["body"], t["body2"], BRIDGE))):
        yy = 560 + k * 56
        c.dot(mx0 + 32, yy + 10, 6, col)
        c.text(mx0 + 48, yy, a, 15, 700, TEXT)
        c.text(mx0 + 48, yy + 22, b, 13.5, 400, MUTED)

    out = c.im.resize((OUT_W, int(OUT_W * H / W)), Image.LANCZOS)
    path = os.path.join(HERE, t["out"])
    out.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    for lang in TXT:
        draw(lang)
