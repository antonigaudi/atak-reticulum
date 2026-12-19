"""Pruebas del códec CoT <-> binario (no necesitan radio ni Reticulum)."""
import os
import sys
import unittest
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "pruebas"))

import cotcodec  # noqa: E402
import muestras  # noqa: E402

PLAIN_MDU = 464      # datos por paquete RNS sin cifrar
ENCRYPTED_MDU = 383  # datos por paquete RNS cifrado (destino GROUP)


class TestCotCodec(unittest.TestCase):
    def roundtrip(self, xml):
        data, _ = cotcodec.encode(xml)
        return data, ET.fromstring(cotcodec.decode(data))

    def test_pli(self):
        data, ev = self.roundtrip(muestras.pli())
        self.assertLess(len(data), 130)
        self.assertEqual(ev.get("type"), "a-f-G-U-C")
        pt = ev.find("point")
        self.assertAlmostEqual(float(pt.get("lat")), 40.4167754, places=6)
        self.assertAlmostEqual(float(pt.get("lon")), -3.7037902, places=6)
        self.assertEqual(ev.find("detail/contact").get("callsign"), "BRAVO-1")
        # Se elimina lo que no sirve al otro lado de la radio
        self.assertIsNone(ev.find("detail/takv"))
        self.assertEqual(ev.find("detail/contact").get("endpoint"), "*:-1:stcp")

    def test_chat(self):
        data, ev = self.roundtrip(muestras.chat(text="Prueba por LoRa"))
        self.assertLess(len(data), ENCRYPTED_MDU)
        self.assertEqual(ev.get("type"), "b-t-f")
        self.assertEqual(ev.find("detail/remarks").text, "Prueba por LoRa")

    def test_marker(self):
        data, ev = self.roundtrip(muestras.marker(callsign="Objetivo 1"))
        self.assertLess(len(data), ENCRYPTED_MDU)
        self.assertEqual(ev.find("detail/contact").get("callsign"), "Objetivo 1")

    def test_ping(self):
        ping = (b'<event version="2.0" uid="takPing" type="t-x-c-t" how="h-g-i-g-o" '
                b'time="2026-01-01T00:00:00Z" start="2026-01-01T00:00:00Z" '
                b'stale="2026-01-01T00:00:20Z"><point lat="0" lon="0" hae="0" ce="0" le="0"/>'
                b'<detail/></event>')
        _, ev = cotcodec.encode(ping)
        self.assertTrue(cotcodec.is_ping(ev))
        self.assertIn(b"t-x-c-t-r", cotcodec.make_pong())

    def test_bad_version(self):
        data, _ = cotcodec.encode(muestras.pli())
        with self.assertRaises(ValueError):
            cotcodec.decode(b"\x09" + data[1:])

    def test_stream_splitter(self):
        sp = cotcodec.CotStreamSplitter()
        a, b = muestras.pli(), muestras.chat()
        flujo = a + b
        eventos = sp.feed(flujo[:50]) + sp.feed(flujo[50:])
        self.assertEqual(len(eventos), 2)


class TestClave(unittest.TestCase):
    """Fichero de clave de puente.py (necesita RNS instalado)."""

    def setUp(self):
        try:
            import puente
        except ImportError:
            self.skipTest("RNS no instalado")
        self.puente = puente
        import tempfile
        self.dir = tempfile.TemporaryDirectory()
        self.ruta = os.path.join(self.dir.name, "red.clave")

    def tearDown(self):
        self.dir.cleanup()

    def test_generar_y_cargar(self):
        self.puente.generate_key(self.ruta)
        self.assertEqual(os.stat(self.ruta).st_mode & 0o777, 0o600)
        self.assertEqual(len(self.puente.load_key(self.ruta)), 64)

    def test_no_sobrescribe(self):
        self.puente.generate_key(self.ruta)
        with self.assertRaises(FileExistsError):
            self.puente.generate_key(self.ruta)

    def test_clave_mala(self):
        with open(self.ruta, "w") as f:
            f.write("abcd\n")
        with self.assertRaises(ValueError):
            self.puente.load_key(self.ruta)

    def test_cifrado_group(self):
        import RNS
        self.puente.generate_key(self.ruta)
        clave = self.puente.load_key(self.ruta)
        ident = self.puente.group_identity(clave)
        tx = RNS.Destination(ident, RNS.Destination.OUT, RNS.Destination.GROUP, "atakcot", "test")
        tx.load_private_key(clave)
        # Misma clave -> mismo hash en todos los puentes; otra clave -> otro hash
        otro_puente = self.puente.group_identity(clave)
        self.assertEqual(RNS.Destination.hash(otro_puente, "atakcot", "test"), tx.hash)
        self.assertNotEqual(self.puente.group_identity(os.urandom(64)).hash, ident.hash)
        for xml in (muestras.pli(), muestras.chat(), muestras.marker()):
            data, _ = cotcodec.encode(xml)
            cifrado = tx.encrypt(data)
            self.assertNotIn(b"BRAVO-1", cifrado)
            self.assertEqual(tx.decrypt(cifrado), data)
        otra = RNS.Destination(ident, RNS.Destination.OUT, RNS.Destination.GROUP, "atakcot", "test")
        otra.load_private_key(os.urandom(64))
        self.assertIsNone(otra.decrypt(tx.encrypt(b"secreto")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
