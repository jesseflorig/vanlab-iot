# Tasks: First Device Online

- [X] T001 Fix the Feather SPI bus and poll the W5500 in `src/main.cpp`
- [X] T002 Replace ESP_SSLClient with the core's TLS client and remove the insecure fallback
- [X] T003 Reject private keys and non-certificates in `scripts/gen_certs.py`
- [X] T004 Set the clock by NTP and hold connections until it is valid
- [X] T005 Add the optional YAML `network` section
- [X] T006 Publish light state after commands and reconnects
- [X] T007 Add native tests and `scripts/tests`, build both boards
- [X] T008 Use DHCP and broker port 30883, which needs no VLAN 30 firewall changes
- [X] T009 Deploy the `feather-test` broker account ([Vanlab PR 124](https://gitea.fleet1.lan/gitadmin/vanlab/pulls/124))
- [X] T010 Create `data/config/runtime.json` with that account
- [X] T011 Flash and run the acceptance scenarios in [spec.md](spec.md), following [quickstart.md](quickstart.md)
  - [X] Flash the Feather and verify discovery, RGB control and PoE recovery.
  - [X] Measure power-on to Home Assistant availability against the 30-second target.
  - [X] Boot the Feather with a wrong CA and confirm a TLS error before credentials are sent.

## Hardware results

On December 30, 2026, firmware flashed December 28 connected as
`feather-rgb-light` using the dedicated account. Home Assistant discovered
`light.feather_rgb_light_rgb_light` via MQTT.

- The Feather reported RGB (0, 128, 255) at brightness 48/255, then returned
  to its original off state. Home Assistant recorded off → on → off.
  The operator confirmed visible LED output and direct Home Assistant control.
- After a physical PoE reconnect, Mosquitto logged a fresh authenticated
  connection at 14:15:47 EST. Home Assistant history showed unavailable at
  14:15:47 and off at 14:15:48. These timestamps exclude the time before
  the broker detected the reconnect.
- The operator confirmed that Home Assistant showed the light within 30 seconds
  of power-on and that the Feather logged a TLS error before sending credentials
  when tested with an incorrect CA.
