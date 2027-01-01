"""Compare a fresh RGB MQTT state or USB identity with a verified manifest."""
import argparse
import json
from pathlib import Path
import sys


def compare(report, manifest, approved_ca):
    if report.startswith("[IDENTITY] "):
        actual = json.loads(report[len("[IDENTITY] "):])
    else:
        actual = json.loads(report)["firmware"]
    if manifest["schema"] != 1 or manifest["build"]["environment"] != "feather_rp2040":
        raise ValueError("Unexpected manifest")
    prefix = manifest["asset"] + "-"
    if not manifest["release"].startswith(prefix):
        raise ValueError("Unexpected asset")
    expected = {
        "commit": manifest["firmware"]["commit"],
        "version": manifest["firmware"]["version"],
        "revision": manifest["release"][len(prefix):],
        "config_sha256": manifest["configuration"]["sha256"],
        "ca_sha256": manifest["trust"]["ca_sha256"],
    }
    if expected["ca_sha256"] != approved_ca:
        raise ValueError("Unapproved CA")
    return [key for key, value in expected.items() if actual[key] != value]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--expected-ca-sha256", required=True)
    args = parser.parse_args()
    try:
        differences = compare(sys.stdin.read().strip(), json.loads(args.manifest.read_bytes()),
                              args.expected_ca_sha256)
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        sys.exit("Missing identity, invalid input or unapproved CA. Leave inventory unverified.")
    if differences:
        sys.exit("Identity mismatch: " + ", ".join(differences))
    print("Reported identity matches the manifest and approved CA. Flash contents were not measured.")
