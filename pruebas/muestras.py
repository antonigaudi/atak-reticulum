"""Eventos CoT de ejemplo con la forma que genera ATAK 4.x."""
from datetime import datetime, timezone, timedelta


def _t(off=0):
    d = datetime.now(timezone.utc) + timedelta(seconds=off)
    return d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond//1000:03d}Z"


def pli(uid="ANDROID-7f3a2b1c9d8e6f50", callsign="BRAVO-1", lat=40.4167754, lon=-3.7037902):
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><event version="2.0" uid="{uid}" type="a-f-G-U-C" time="{_t()}" start="{_t()}" stale="{_t(75)}" how="m-g"><point lat="{lat}" lon="{lon}" hae="667.123" ce="4.9" le="9999999.0"/><detail><takv os="30" version="4.6.0.5 (8d5d4e0e).1680000000-CIV" device="WAYDROID WAYDROID" platform="ATAK-CIV"/><contact endpoint="192.168.240.112:4242:tcp" callsign="{callsign}"/><uid Droid="{callsign}"/><precisionlocation altsrc="GPS" geopointsrc="GPS"/><__group role="Team Member" name="Cyan"/><status battery="87"/><track course="123.4567" speed="1.2345"/></detail></event>'''.encode()


def chat(uid="ANDROID-7f3a2b1c9d8e6f50", callsign="BRAVO-1", text="Hola desde BRAVO por LoRa", msgid="2b1e9a6c-1f43-4a2e-9a0e-5b2c7d8e9f01"):
    return f'''<event version="2.0" uid="GeoChat.{uid}.All Chat Rooms.{msgid}" type="b-t-f" time="{_t()}" start="{_t()}" stale="{_t(86400)}" how="h-g-i-g-o"><point lat="40.4167754" lon="-3.7037902" hae="9999999.0" ce="9999999.0" le="9999999.0"/><detail><__chat parent="RootContactGroup" groupOwner="false" messageId="{msgid}" chatroom="All Chat Rooms" id="All Chat Rooms" senderCallsign="{callsign}"><chatgrp uid0="{uid}" uid1="All Chat Rooms" id="All Chat Rooms"/></__chat><link uid="{uid}" type="a-f-G-U-C" relation="p-p"/><remarks source="BAO.F.ATAK.{uid}" to="All Chat Rooms" time="{_t()}">{text}</remarks><__serverdestination destinations="192.168.240.112:4242:tcp:{uid}"/></detail></event>'''.encode()


def marker(uid="9c1d2e3f-4a5b-6c7d-8e9f-0a1b2c3d4e5f", callsign="Objetivo 1"):
    return f'''<event version="2.0" uid="{uid}" type="a-h-G" time="{_t()}" start="{_t()}" stale="{_t(31536000)}" how="h-g-i-g-o"><point lat="40.42" lon="-3.71" hae="650.0" ce="9999999.0" le="9999999.0"/><detail><status readiness="true"/><archive/><link uid="ANDROID-7f3a2b1c9d8e6f50" production_time="{_t()}" type="a-f-G-U-C" parent_callsign="BRAVO-1" relation="p-p"/><contact callsign="{callsign}"/><remarks/><color argb="-1"/><precisionlocation altsrc="DTED0"/><usericon iconsetpath="COT_MAPPING_2525B/a-h/a-h-G"/></detail></event>'''.encode()
