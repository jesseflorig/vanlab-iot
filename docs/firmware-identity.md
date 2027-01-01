# Feather RGB firmware identity

Use a clean Git checkout for firmware and another for private device YAML.
The pinned RP2040 platform selects the Arduino core and toolchain. The
managed build records their resolved versions and the installed libraries.
It uses Python 3, PyYAML, OpenSSL, Git and PlatformIO. It needs no device
login. Do not copy a filesystem image into the artifact directory.

## Build for an assigned revision

1. Select the reviewed firmware commit, matching version and an unused
   deployment revision from inventory. The version and revision are operator
   inputs. This tool neither issues releases nor reserves numbers.
2. [Generate the CA header](first-device.md#1-embed-the-broker-ca) from the
   approved public certificate. Obtain its lowercase DER SHA-256 fingerprint
   independently from the trust operator. A public-key pin or a PEM file
   checksum is a different value.
3. Set the following variables to approved values. Choose a new, private
   output directory outside both checkouts. Run from the firmware root.

```sh
python3 scripts/build_feather.py "$FLEET/devices/$ASSET.yml" \
  --version "$VERSION" --revision "$REVISION" \
  --expected-ca-sha256 "$CA_SHA256" --output "$BUILD"
```

The script checks the committed device input, board, RGB profile and
embedded CA fingerprint and expiry. It reads the identity and certificate
back from the UF2 payload before exporting `firmware.uf2` and `metadata.json`.
Use these files as inputs to the deployment repository's artifact packager.
Verify its archived attachments against the committed record before use.
Flash the exact verified image only after approval. An ordinary PlatformIO
upload may rebuild a different image. Provision runtime credentials separately.

## Observe and compare

Ordinary builds report `dev` and `unmanaged`. A dirty tree adds `-dirty`
to the commit. A development trust bundle without a single identifiable
certificate reports `unavailable`. Managed builds require a single CA.

- With USB power only, capture one complete `[IDENTITY]` line from the
  serial monitor. While Ethernet is disconnected it repeats every five seconds.
- For PoE, subscribe to the existing [RGB state topic](interfaces.md#rgb-light)
  before the device reconnects. Capture the new JSON payload without the topic
  prefix. Ignore retained replay from an earlier session. No new ACL or
  telemetry topic is required. Discovery advertises `device.sw_version`.

Pipe a single observation into the comparison command. Use the verified
manifest for the physical device and its independently approved CA.

```sh
python3 scripts/check_identity.py "$DOWNLOAD/manifest.json" \
  --expected-ca-sha256 "$CA_SHA256" < "$OBSERVATION"
```

The command compares version, full firmware commit, deployment revision,
SHA-256 of the exact YAML bytes and SHA-256 of the embedded DER certificate.
It cannot establish freshness, physical identity or a digest of running flash.
Verify those separately. Record the UF2 digest from the verified deployment
artifact as deployment evidence only after confirming the flash and device
acceptance. Leave unknown fields unset on missing or mismatched evidence.
Do not infer a certificate revision from the build machine's local CA.

On test hardware verify valid TLS, rejection of an untrusted CA and rejection
of a wrong hostname before login. Confirm discovery, power, dimming, color
and a fresh state report after reconnect. Restore the approved image and
settings before returning the device to service.
