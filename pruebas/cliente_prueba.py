#!/usr/bin/env python3
"""Cliente ATAK falso para probar el puente.

    escuchar:  cliente_prueba.py --port 8087 --listen 60
    enviar:    cliente_prueba.py --port 8088 --send pli,chat,marker --callsign BRAVO-1
"""
import argparse
import os
import socket
import sys
import time
import uuid
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cotcodec  # noqa: E402
import muestras  # noqa: E402


def describe(xml):
    ev = ET.fromstring(xml)
    pt = ev.find("point")
    d = ev.find("detail")
    cs = d.find("contact").get("callsign") if d is not None and d.find("contact") is not None else ""
    txt = d.findtext("remarks") if d is not None else None
    return f'{ev.get("type"):10} uid={ev.get("uid")} cs={cs!r} lat={pt.get("lat")} lon={pt.get("lon")}' + \
        (f" texto={txt!r}" if txt else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--send", default="")
    ap.add_argument("--callsign", default="BRAVO-1")
    ap.add_argument("--uid", default=None)
    ap.add_argument("--text", default=None)
    ap.add_argument("--listen", type=float, default=0, help="segundos escuchando")
    ap.add_argument("--expect", type=int, default=0, help="salir al recibir N eventos")
    a = ap.parse_args()

    uid = a.uid or f"ANDROID-{uuid.uuid4().hex[:16]}"
    s = socket.create_connection((a.host, a.port))
    for kind in filter(None, a.send.split(",")):
        if kind == "pli":
            x = muestras.pli(uid=uid, callsign=a.callsign)
        elif kind == "chat":
            x = muestras.chat(uid=uid, callsign=a.callsign,
                              text=a.text or f"Hola desde {a.callsign} por LoRa",
                              msgid=str(uuid.uuid4()))
        elif kind == "marker":
            x = muestras.marker(uid=str(uuid.uuid4()), callsign=f"Objetivo de {a.callsign}")
        elif kind == "ping":
            x = (b'<event version="2.0" uid="takPing" type="t-x-c-t" how="h-g-i-g-o" '
                 b'time="2026-01-01T00:00:00Z" start="2026-01-01T00:00:00Z" '
                 b'stale="2026-01-01T00:00:20Z"><point lat="0" lon="0" hae="0" ce="0" le="0"/>'
                 b'<detail/></event>')
        else:
            sys.exit(f"tipo desconocido: {kind}")
        s.sendall(x)
        print(f"ENVIADO {kind} ({len(x)} B)", flush=True)
        time.sleep(0.2)

    got = 0
    if a.listen:
        s.settimeout(0.5)
        sp = cotcodec.CotStreamSplitter()
        end = time.time() + a.listen
        while time.time() < end and not (a.expect and got >= a.expect):
            try:
                data = s.recv(65536)
            except socket.timeout:
                continue
            if not data:
                break
            for ev in sp.feed(data):
                got += 1
                print(f"RECIBIDO {describe(ev)}", flush=True)
    s.close()
    if a.expect and got < a.expect:
        print(f"FALLO: recibidos {got} de {a.expect}")
        sys.exit(1)


if __name__ == "__main__":
    main()
