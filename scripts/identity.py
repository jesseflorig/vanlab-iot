"""Build identity shared by the PlatformIO generator and release tool."""
import hashlib
import json
from pathlib import Path
import re
import ssl
import subprocess


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.DEVNULL)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def embedded_ca(root):
    # Read the actual generated C literals, not an adjacent, possibly newer .crt.
    header = (root / "src/config/trust_anchors.h").read_text()
    literals = header.split("static const char CA_CERT_PEM[] =", 1)[-1].strip()
    if not literals.endswith(";"):
        raise ValueError("Regenerate trust_anchors.h with gen_certs.py")
    pem = "".join(json.loads(line.strip()) for line in literals[:-1].splitlines())
    if pem.count("-----BEGIN CERTIFICATE-----") != 1:
        raise ValueError("Expected one CA for release identity")
    return pem, sha(ssl.PEM_cert_to_DER_cert(pem))


def identity(root, config, version, revision):
    if not (version or revision):
        version, revision = "dev", "unmanaged"
    elif not (re.fullmatch(r"v[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}", version)
              and re.fullmatch(r"r(?:[0-9]{3}|[1-9][0-9]{3,8})", revision)
              and revision != "r000"):
        raise ValueError("Expected a firmware version and positive deployment revision")
    try:
        commit = git(root, "rev-parse", "HEAD").decode().strip()
        if git(root, "status", "--porcelain"):
            commit += "-dirty"
    except (OSError, subprocess.CalledProcessError):
        commit = "unknown"
    if revision != "unmanaged" and not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Managed builds require clean committed firmware")
    try:
        _, fingerprint = embedded_ca(root)
    except ValueError:
        if revision != "unmanaged":
            raise
        fingerprint = "unavailable"
    return dict(version=version, commit=commit, revision=revision,
                config_sha256=sha(config.read_bytes()), ca_sha256=fingerprint)


def generate(root, config, settings):
    data = identity(Path(root), Path(config), settings.get("VANLAB_VERSION", ""),
                    settings.get("VANLAB_REVISION", ""))
    payload = json.dumps(data, separators=(",", ":"))
    header = ('#pragma once\nstatic const char BUILD_IDENTITY[] = ' + json.dumps(payload) +
              ';\nstatic const char BUILD_VERSION[] = "' + data["version"] + '";\n')
    (Path(root) / "src/generated_identity.h").write_text(header)
