"""Tests for gen_config.py and gen_certs.py.

Run: python3 -m unittest discover -s scripts/tests
"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1]
CERT = "-----BEGIN CERTIFICATE-----\nQUJD\n-----END CERTIFICATE-----\n"
STATIC = "network: {ip: 10.0.0.5, gateway: 10.0.0.1, netmask: 255.255.255.0, dns: 10.0.0.1}\n"


class GeneratorTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)

    def run_script(self, name, text):
        (self.dir / "input").write_text(text)
        return subprocess.run([sys.executable, str(SCRIPTS / name), "input"],
                              cwd=self.dir, capture_output=True, text=True)

    def config(self, network=""):
        result = self.run_script("gen_config.py", "device: {id: d}\nmqtt: {broker_host: b}\n" + network)
        header = self.dir / "src/generated_config.h"
        return result, header.read_text() if header.exists() else None

    def test_no_network_section_means_dhcp(self):
        result, header = self.config()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("{nullptr, nullptr, nullptr, nullptr, nullptr}", header)

    def test_static_network(self):
        _, header = self.config(STATIC)
        self.assertIn('{"10.0.0.5", "10.0.0.1", "255.255.255.0", "10.0.0.1", nullptr}', header)

    def test_ntp_server_with_dhcp(self):
        _, header = self.config("network: {ntp_server: 10.0.0.9}\n")
        self.assertIn('{nullptr, nullptr, nullptr, nullptr, "10.0.0.9"}', header)

    def test_bad_network_is_rejected(self):
        for network in (
            "network: {ip: 10.0.0.5}\n",
            STATIC.replace("ip: 10.0.0.5", "ip: 10.0.0.500"),
            STATIC.replace("gateway: 10.0.0.1", "gateway: 10.0.1.1"),
            "network: {ntp: 10.0.0.9}\n",
        ):
            with self.subTest(network):
                result, header = self.config(network)
                self.assertNotEqual(result.returncode, 0)
                self.assertIsNone(header)

    def test_certificate_is_embedded(self):
        self.assertEqual(self.run_script("gen_certs.py", CERT).returncode, 0)
        self.assertIn("QUJD", (self.dir / "src/config/trust_anchors.h").read_text())

    def test_private_key_and_non_certificate_are_rejected(self):
        for text in (CERT + "-----BEGIN PRIVATE KEY-----\n", "", "not a certificate"):
            with self.subTest(text):
                self.assertNotEqual(self.run_script("gen_certs.py", text).returncode, 0)
                self.assertFalse((self.dir / "src/config/trust_anchors.h").exists())


if __name__ == "__main__":
    unittest.main()
