"""Build a managed Feather image and Fleet1 IoT package input, without flashing."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import ssl
import struct
import subprocess
import sys

import yaml

from identity import embedded_ca, git, identity, sha

ROOT = Path(__file__).resolve().parents[1]
ENV = "feather_rp2040"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_image(image, expected, pem):
    # Inspect the actual UF2 payload, excluding block headers and padding.
    require(image and len(image) % 512 == 0, "Incomplete UF2")
    payload = bytearray()
    address = None
    for offset in range(0, len(image), 512):
        start, magic, flags, dest, size, index, count, family = struct.unpack_from("<8I", image, offset)
        require((start, magic) == (0x0A324655, 0x9E5D5157)
                and struct.unpack_from("<I", image, offset + 508)[0] == 0x0AB16F30
                and flags & 0x2000 and family == 0xE48BFF56
                and index == offset // 512 and count == len(image) // 512
                and 0 < size <= 476 and (address is None or dest == address),
                "Expected contiguous RP2040 UF2 blocks")
        address = dest + size
        payload.extend(image[offset + 32:offset + 32 + size])
    require(json.dumps(expected, separators=(",", ":")).encode() in payload,
            "Build identity missing from image")
    require(pem.encode() in payload, "Expected CA missing from image")


def build(config, version, revision, expected_ca, output):
    config = config.resolve()
    asset = config.stem
    fleet = config.parent.parent
    require(config.parent.name == "devices" and config.suffix == ".yml"
            and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", asset), "Expected devices/ASSET.yml")
    require(not output.exists(), "Choose a new output directory")
    require(not git(fleet, "status", "--porcelain"), "Commit inventory changes first")
    commit = git(fleet, "rev-parse", "HEAD").decode().strip()
    raw = config.read_bytes()
    require(raw == git(fleet, "show", f"{commit}:devices/{asset}.yml"), "Uncommitted device input")
    device = yaml.safe_load(raw)
    require(device["device"]["board"] == "adafruit_feather_rp2040"
            and device["standalone_modules"][0]["type"] == "neopixel_light"
            and not device["mqtt"]["broker_host"].endswith(".example.com"), "Expected Feather RGB")
    require(version and revision, "Specify version and deployment revision")
    expected = identity(ROOT, config, version, revision)
    pem, fingerprint = embedded_ca(ROOT)
    require(fingerprint == expected_ca, "Embedded CA differs from approved fingerprint")
    expiry = subprocess.check_output(["openssl", "x509", "-noout", "-enddate"],
                                     input=pem, text=True).strip().split("=", 1)[1]
    expires = datetime.fromtimestamp(ssl.cert_time_to_seconds(expiry), timezone.utc)
    require(expires > datetime.now(timezone.utc), "CA expired")

    settings = dict(os.environ, VANLAB_DEVICE=str(config), VANLAB_VERSION=version,
                    VANLAB_REVISION=revision)
    subprocess.run(["pio", "run", "-e", ENV], cwd=ROOT, env=settings, check=True)
    directory = ROOT / ".pio/build" / ENV
    image = (directory / "firmware.uf2").read_bytes()
    verify_image(image, expected, pem)
    require(identity(ROOT, config, version, revision) == expected, "Build inputs changed")
    tools = json.loads((directory / "build-tools.json").read_bytes())
    deps = tools["dependencies"]
    for name in ("Adafruit NeoPixel", "ArduinoJson", "PubSubClient"):
        info = ROOT / ".pio/libdeps" / ENV / name / ".piopm"
        deps[name] = json.loads(info.read_bytes())["version"]
    metadata = {
        "asset": asset, "release": f"{asset}-{revision}", "image_sha256": sha(image),
        "firmware": {"repository": "vanlab-iot", "version": version, "commit": expected["commit"]},
        "configuration": {"repository": "fleet1-iot", "commit": commit,
                          "path": f"devices/{asset}.yml", "sha256": expected["config_sha256"]},
        "build": dict(tools, environment=ENV,
                      built_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")),
        "trust": {"ca_sha256": fingerprint, "expires": expires.date().isoformat()},
    }
    output.mkdir(mode=0o700, parents=True)
    (output / "firmware.uf2").write_bytes(image)
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--expected-ca-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        build(args.config, args.version, args.revision, args.expected_ca_sha256, args.output)
    except (OSError, subprocess.CalledProcessError, KeyError, IndexError, TypeError, yaml.YAMLError):
        sys.exit("Managed build failed. Check Git inputs, tools and configuration.")
    except ValueError as error:
        sys.exit(f"Managed build rejected: {error}")
