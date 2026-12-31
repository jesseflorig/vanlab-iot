# Contributing to Vanlab IoT

## Workflow

Work on a feature branch and run the tests and builds relevant to the change.
Open a pull request with a short summary, verification results and any
remaining gaps. Explain exceptions and their impact. Use the same workflow
for changes to this guide.

Merge to `main` only with explicit owner authorization and after required
checks pass. Follow any branch protection and review requirements. After
verifying the merge, clean up the merged feature branch locally and remotely
unless the owner asks to keep it. Leave advanced or shared branches intact.

## Engineering checks

Cover the applicable items in the pull request.

1. **Offline operation.** Keep local control responsive. Buffer state,
   reconnect with backoff and replay state. Avoid blocking the control loop.
   The existing TLS handshake can stall it for about 15 seconds.
2. **Transport.** Require TLS, valid time, a trusted CA and hostname checks.
   Never disable verification. Keep per-device credentials in ignored runtime
   settings, out of firmware, version control and logs.
3. **Discovery.** Publish retained discovery and state for HA entities on
   startup and reconnect. Restore command subscriptions. Test the round trip
   through a TLS broker for changes to messaging.
4. **Configuration.** Commit reusable YAML examples here. Keep deployed device YAML in private inventory. Validate GPIO for the
   board. Version breaking schema changes and include migration steps in the
   PR. Keep board wiring separate from application pins.
5. **Testing.** Use mockable hardware interfaces and add host tests for each
   module. Run the following from the checkout root before hardware testing.
   Follow [provisioning](docs/first-device.md) for the public CA. Builds do
   not need a broker password.

   ```sh
   python3 -m unittest discover -s scripts/tests
   pio test --environment native
   VANLAB_DEVICE=devices/example.yml pio run --environment rp2040_shim
   VANLAB_DEVICE=devices/feather-rgb-light.yml pio run --environment feather_rp2040
   ```

Use Arduino C++14 or newer. For significant changes to memory use, report
the RAM and flash impact on the RP2040 (264 KB SRAM). Keep Wi-Fi, BLE and
PSRAM dependencies out of the core. Use the board-specific upload commands in the [README](README.md).
