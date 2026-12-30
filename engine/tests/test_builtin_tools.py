"""Testy narzędzi wbudowanych (akita.t) — wyłącznie offline: algorytmy, sumy kontrolne, rejestr, parsowanie."""
import json
import struct
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from akita.t import REGISTRY
from akita.t import corp, geo, media, people, report, web

ROOT = Path(__file__).resolve().parents[1] / "akita"


class Registry(unittest.TestCase):
    def test_every_registered_tool_exists(self):
        from importlib import import_module
        for name, mod in REGISTRY.items():
            self.assertTrue(callable(getattr(import_module(f"akita.t.{mod}"), name, None)), name)

    def test_tools_json_matches_registry(self):
        tools = json.loads((ROOT / "tools.json").read_text(encoding="utf-8"))["tools"]
        for name in REGISTRY:
            self.assertIn(name, tools, name)
            t = tools[name]
            self.assertEqual(t["argv"][:4], ["{python}", "-m", "akita.t", name])
            self.assertEqual(t["stdout_file"], "wynik.json")
            for p in t["params"]:
                self.assertIn(f"{p['name']}={{{p['name']}}}", t["argv"])
                if p.get("kind") != "file" and "choices" not in p:
                    self.assertIn("pattern", p)


class Patterns(unittest.TestCase):
    def test_checksums(self):
        self.assertTrue(web._pesel("44051401359"))
        self.assertFalse(web._pesel("44051401358"))
        self.assertTrue(web._nip("5260250274"))
        self.assertFalse(web._nip("5260250275"))
        self.assertTrue(web._regon9("000002217"))
        self.assertTrue(web._iban("PL61109010140000071219812874"))
        self.assertFalse(web._iban("PL61109010140000071219812875"))
        self.assertTrue(web._luhn("4111111111111111"))
        self.assertTrue(web._dowod("ABA300000"))

    def test_patternlab_text(self):
        r = web.patternlab(tekst="PESEL 44051401359, zły 44051401358, NIP 526-025-02-74, a@b.pl, 0x52908400098527886E0F7030069857D2E4169EE7")
        cats = {(x["kategoria"], x["wartość"]) for x in r["wyniki"]}
        self.assertIn(("PESEL", "44051401359"), cats)
        self.assertNotIn(("PESEL", "44051401358"), cats)
        self.assertIn(("NIP", "526-025-02-74"), cats)
        self.assertIn(("e-mail", "a@b.pl"), cats)
        self.assertTrue(any(c == "Ethereum" for c, _ in cats))

    def test_patternlab_requires_input(self):
        with self.assertRaises(ValueError):
            web.patternlab()


class Web(unittest.TestCase):
    def test_snowflake_and_tiktok(self):
        rows = web.id_times("https://x.com/jack/status/20")
        self.assertEqual(rows, [])  # zbyt krótki identyfikator
        rows = web.id_times("https://twitter.com/a/status/1445078208190291968")
        self.assertTrue(any("2021-10-04" in r["wartość"] for r in rows))
        rows = web.id_times("https://www.tiktok.com/@u/video/7106594312292453675")
        self.assertTrue(any("2022-06" in r["wartość"] for r in rows))

    def test_variants(self):
        v = web.variants("mbank.pl")
        self.assertIn("mbnak.pl", v)
        self.assertIn("bank.pl", v)
        self.assertIn("mbank.com", v)
        self.assertNotIn("mbank.pl", v)


class Corp(unittest.TestCase):
    def test_btc_validation(self):
        self.assertTrue(corp._b58check("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"))
        self.assertFalse(corp._b58check("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNb"))
        self.assertTrue(corp._bech32("bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq"))
        self.assertFalse(corp._bech32("bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdx"))

    def test_chainlab_rejects_garbage(self):
        with self.assertRaises(ValueError):
            corp.chainlab("nieadres")


class Geo(unittest.TestCase):
    def test_parse_formats(self):
        for s in ("54.4416, 18.5601", "54°26'29.76\"N 18°33'36.36\"E", "N54 26.496 E18 33.606"):
            lat, lon = geo.parse_coords(s)
            self.assertAlmostEqual(lat, 54.4416, places=3)
            self.assertAlmostEqual(lon, 18.5601, places=3)
        lat, lon = geo.parse_coords("33°51'S 151°12'E")
        self.assertLess(lat, 0)

    def test_geohash_roundtrip_and_utm(self):
        g = geo.geohash(54.4416, 18.5601)
        self.assertEqual(g, "u3tjwqg13")
        lat, lon = geo.geohash_decode(g)
        self.assertAlmostEqual(lat, 54.4416, places=4)
        self.assertEqual(geo.utm(54.4416, 18.5601), "34U 341779E 6035397N")

    def test_sun_noon_summer(self):
        alt, az = geo.sun_position(54.44, 18.56, datetime(2026, 6, 21, 10, 46, tzinfo=timezone.utc))
        self.assertAlmostEqual(alt, 59.0, delta=1.0)  # 90 - 54.44 + 23.44
        self.assertAlmostEqual(az, 180.0, delta=5.0)

    def test_intersection(self):
        x = geo._intersect((54.40, 18.50), 45, (54.40, 18.70), 315)
        self.assertAlmostEqual(x[1], 18.60, places=3)
        self.assertGreater(x[0], 54.40)
        self.assertIsNone(geo._intersect((54.40, 18.50), 225, (54.40, 18.70), 135 + 180 + 90))

    def test_ais_flags(self):
        self.assertEqual(geo._flag(261000123), "Polska")
        self.assertEqual(geo._flag(636012345), "Liberia (tania bandera)")
        self.assertEqual(geo._flag(273999999), "Rosja")
        self.assertEqual(geo._ship_type(84), "tankowiec")
        self.assertEqual(geo._ship_type(35), "wojskowy")

    def test_raylab_and_spectrum(self):
        r = geo.raylab("54.40,18.50@45;54.40,18.70@315")
        self.assertIn("szacowane położenie", r)
        s = geo.spectrum("1090 MHz")
        self.assertTrue(any("ADS-B" in x["przeznaczenie"] for x in s["wyniki"]))
        self.assertEqual(geo.spectrum("7100 kHz")["częstotliwość [MHz]"], 7.1)


class Media(unittest.TestCase):
    def _jpeg_with_gps(self) -> bytes:
        # minimalny TIFF (little endian): IFD0 → Make + wskaźnik GPS; GPS IFD: N, 54/1 26/1 30/1, E, 18/1 33/1 36/1
        def ent(tag, typ, n, val): return struct.pack("<HHII", tag, typ, n, val)
        make = b"AKITA\0"
        ifd0_off = 8; ifd0_n = 2; gps_off = ifd0_off + 2 + ifd0_n * 12 + 4
        gps_n = 4; data_off = gps_off + 2 + gps_n * 12 + 4
        lat_off, lon_off, make_off = data_off, data_off + 24, data_off + 48
        t = b"II*\0" + struct.pack("<I", ifd0_off)
        t += struct.pack("<H", ifd0_n) + ent(0x010F, 2, len(make), make_off) + ent(0x8825, 4, 1, gps_off) + b"\0\0\0\0"
        t += struct.pack("<H", gps_n) + ent(1, 2, 2, int.from_bytes(b"N\0\0\0", "little")) + ent(2, 5, 3, lat_off) \
            + ent(3, 2, 2, int.from_bytes(b"E\0\0\0", "little")) + ent(4, 5, 3, lon_off) + b"\0\0\0\0"
        t += b"".join(struct.pack("<II", a, 1) for a in (54, 26, 30)) + b"".join(struct.pack("<II", a, 1) for a in (18, 33, 36)) + make
        app1 = b"Exif\0\0" + t
        return b"\xff\xd8" + b"\xff\xe1" + struct.pack(">H", len(app1) + 2) + app1 + b"\xff\xda\0\x02" + b"\xff\xd9"

    def test_filelab_exif_gps(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.jpg"
            p.write_bytes(self._jpeg_with_gps())
            r = media.filelab(str(p))
        self.assertEqual(r["typ (sygnatura)"], "JPEG")
        self.assertEqual(r["GPS"], "54.441667, 18.560000")
        self.assertTrue(any(x["pole"] == "producent aparatu" and x["wartość"] == "AKITA" for x in r["wyniki"]))

    def test_filelab_extension_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fake.jpg"
            p.write_bytes(b"%PDF-1.7\n/Title (Tajne)\n%%EOF")
            r = media.filelab(str(p))
        self.assertEqual(r["typ (sygnatura)"], "PDF")
        self.assertTrue(any("sprawdź" in x["wartość"] for x in r["wyniki"]))

    def test_factlab_flags_sanctioned(self):
        self.assertIn("UWAGA", media.factlab("artykuł z rt.com"))
        self.assertNotIn("UWAGA", media.factlab("demagog"))


class People(unittest.TestCase):
    def test_translit(self):
        r = people.translit("Щербаков")
        self.assertTrue(any(x["wynik"] == "Szczerbakow" for x in r["wyniki"]))

    def test_stamp_headers(self):
        eml = (b"Received: from mx.evil.example (mx.evil.example [203.0.113.5]) by mx.google.com; Tue, 29 Dec 2026 10:00:05 +0000\r\n"
               b"Received: from pc (unknown [198.51.100.7]) by mx.evil.example; Tue, 29 Dec 2026 10:00:00 +0000\r\n"
               b"From: Bank <alert@bank.pl>\r\nReply-To: x@evil.example\r\nSubject: test\r\n"
               b"Authentication-Results: mx.google.com; spf=fail smtp.mailfrom=bank.pl; dkim=none\r\n"
               b"Message-ID: <1@evil.example>\r\n\r\nbody")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.eml"
            p.write_bytes(eml)
            r = people.stamp(str(p))
        text = json.dumps(r, ensure_ascii=False)
        self.assertIn("203.0.113.5", text)
        self.assertIn("evil.example", text)


class Report(unittest.TestCase):
    def test_html_escapes(self):
        h = report._html("# T <x>\n\n| a | b |\n|---|---|\n| <script> | 2 |\n", "t")
        self.assertIn("&lt;script&gt;", h)
        self.assertNotIn("<script>", h)
        self.assertIn("<table>", h)


class TracerouteOffline(unittest.TestCase):
    def test_anycast_flagged(self):
        from unittest import mock
        out = ("  1     2 ms     2 ms     2 ms  192.168.0.1\r\n  2     *        *        *     Request timed out.\r\n"
               "  3    20 ms    20 ms    21 ms  162.158.100.12\r\n  4    23 ms    22 ms    24 ms  1.1.1.1\r\n").encode("cp852")
        geo_db = {"162.158.100.12": {"latitude": 52.23, "longitude": 21.01, "country_code": "PL", "city": "Warsaw", "connection": {"asn": 13335, "org": "Cloudflare"}},
                  "1.1.1.1": {"latitude": -27.47, "longitude": 153.02, "country_code": "AU", "city": "Brisbane", "connection": {"asn": 13335, "org": "Cloudflare"}}}
        with mock.patch("subprocess.run", return_value=mock.Mock(stdout=out)), \
             mock.patch.object(web, "get_json", side_effect=lambda url, **k: geo_db.get(url.rsplit("/", 1)[-1], {})):
            r = web.traceroute("1.1.1.1")
        self.assertEqual(r["skoków"], 4)
        self.assertEqual(r["kraje na trasie"], "PL")
        last = r["wyniki"][-1]
        self.assertEqual(last["kraj"], "AU?")
        self.assertEqual(last["współrzędne"], "")
        self.assertIn("anycast", last["uwagi"])
        self.assertEqual(r["wyniki"][0]["operator"], "sieć prywatna")
        self.assertEqual([x["do"] for x in r["relations"]], ["162.158.100.12", "1.1.1.1"])


class CorpOffline(unittest.TestCase):
    def test_gleif_fulltext_fallback(self):
        from unittest import mock
        rec = {"attributes": {"lei": "259400VVMM70CQREJT74", "entity": {"legalName": {"name": "ORLEN SPÓŁKA AKCYJNA"}, "jurisdiction": "PL", "status": "ACTIVE", "legalAddress": {}}}}
        def fake(url, **k):
            if "fulltext]=ORLEN&" in url:
                return {"data": [rec, rec]}
            return {"data": []}
        with mock.patch.object(corp, "get_json", side_effect=fake):
            r = corp.corpscope(nazwa="PKN ORLEN")
        self.assertIn("ORLEN", r["uwaga"])
        self.assertEqual(r["rekordów GLEIF"], 2)


if __name__ == "__main__":
    unittest.main()
