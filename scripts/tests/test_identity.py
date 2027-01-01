import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_feather
import identity
import gen_certs


class IdentityTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / "device.yml"
        self.config.write_bytes(b"device: {}\r\n")
        self.cert = self.root / "ca.crt"
        self.cert.write_text("-----BEGIN CERTIFICATE-----\nQUJD\n-----END CERTIFICATE-----\n")
        self.header = self.root / "src/config/trust_anchors.h"
        gen_certs.generate_header([self.cert], self.header)

    def test_actual_embedded_der_and_exact_config_bytes(self):
        self.cert.write_text("changed after generation")
        with patch("identity.git", side_effect=[b"a"*40, b""]):
            data = identity.identity(self.root, self.config, "v1.0.0", "r001")
        self.assertEqual(data["ca_sha256"], identity.sha(b"ABC"))
        self.assertEqual(data["config_sha256"], identity.sha(b"device: {}\r\n"))
        self.assertEqual(data["commit"], "a"*40)

    def test_dev_identity_without_checkout(self):
        data = identity.identity(self.root, self.config, "", "")
        self.assertEqual((data["version"], data["revision"]), ("dev", "unmanaged"))

    def test_refuse_dirty_managed_build(self):
        with patch("identity.git", side_effect=[b"a"*40, b"M file"]):
            with self.assertRaisesRegex(ValueError, "clean"):
                identity.identity(self.root, self.config, "v1.0.0", "r001")

    def test_no_partial_or_injected_labels(self):
        for version, rev in [("v1.0.0", ""), ("", "r001"), ("v1.0.0", "r000"),
                             ('v1.0.0"', 'r001'), ("v1.0.0", "r0001")]:
            with self.subTest(version=version, rev=rev), self.assertRaises(ValueError):
                identity.identity(self.root, self.config, version, rev)

    def test_no_ambiguous_ca(self):
        gen_certs.generate_header([self.cert, self.cert], self.header)
        with self.assertRaisesRegex(ValueError, "one CA"):
            identity.embedded_ca(self.root)

    def test_uf2_requires_matching_identity_and_certificate(self):
        block = bytearray(512)
        struct.pack_into("<8I", block, 0, 0x0A324655, 0x9E5D5157, 0x2000,
                         0x10000000, 256, 0, 1, 0xE48BFF56)
        struct.pack_into("<I", block, 508, 0x0AB16F30)
        data = {"revision": "r001"}
        raw = json.dumps(data, separators=(",", ":")).encode() + b"\0CA"
        block[32:32+len(raw)] = raw
        build_feather.verify_image(block, data, "CA")
        for image, expected, ca in [(block[:-1], data, "CA"), (block, data, "wrong"),
                                    (block, {"revision": "r002"}, "CA")]:
            with self.assertRaises(ValueError):
                build_feather.verify_image(image, expected, ca)
