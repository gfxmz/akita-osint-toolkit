import hashlib
import json
import unittest
from pathlib import Path

from akita import tsa
from akita.core import AkitaError


def fake_tsr(digest: bytes, nonce: int, status: int = 0, gen: bytes = b"20261229221500Z") -> bytes:
    """Minimal TimeStampResp-shaped response: status + a TSTInfo fragment with imprint, time and nonce."""
    status_info = tsa._tlv(0x30, tsa._int(status))
    tst = (tsa._int(1) + tsa._tlv(0x30, tsa._tlv(0x30, tsa.SHA256_OID + b"\x05\x00") + tsa._tlv(0x04, digest)) +
           tsa._int(7) + tsa._tlv(0x18, gen) + tsa._int(nonce))
    return tsa._tlv(0x30, status_info + tsa._tlv(0x30, tst))


class TsaTest(unittest.TestCase):
    def setUp(self):
        self.d = hashlib.sha256(b"akita").digest()
        self.nonce = (1 << 62) | 12345

    def test_request_der(self):
        req = tsa.build_request(self.d, self.nonce)
        tag, s, e = tsa._read(req, 0)
        self.assertEqual((tag, e), (0x30, len(req)))
        self.assertIn(tsa.SHA256_OID, req)
        self.assertIn(self.d, req)
        self.assertTrue(req.endswith(b"\x01\x01\xff"))  # certReq TRUE

    def test_parse_ok(self):
        r = tsa.parse_response(fake_tsr(self.d, self.nonce), self.d, self.nonce)
        self.assertEqual(r["gen_time"], "2026-12-29T22:15:00Z")

    def test_parse_rejects(self):
        other = hashlib.sha256(b"inne").digest()
        with self.assertRaises(AkitaError):
            tsa.parse_response(fake_tsr(other, self.nonce), self.d, self.nonce)       # foreign digest
        with self.assertRaises(AkitaError):
            tsa.parse_response(fake_tsr(self.d, self.nonce + 1), self.d, self.nonce)  # different nonce (replay)
        with self.assertRaises(AkitaError):
            tsa.parse_response(fake_tsr(self.d, self.nonce, status=2), self.d, self.nonce)  # refusal

    def test_bad_input(self):
        with self.assertRaises(AkitaError):
            tsa.stamp_digest(None, "xyz", "t")
        with self.assertRaises(AkitaError):
            tsa.stamp_digest(None, "0" * 64, "t", tsa="nieznany")


if __name__ == "__main__":
    unittest.main()
