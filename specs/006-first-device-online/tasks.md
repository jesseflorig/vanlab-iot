# Tasks: First Device Online

- [X] T001 Fix the Feather SPI bus and poll the W5500 in `src/main.cpp`
- [X] T002 Replace ESP_SSLClient with the core's TLS client and remove the insecure fallback
- [X] T003 Reject private keys and non-certificates in `scripts/gen_certs.py`
- [X] T004 Set the clock by NTP and hold connections until it is valid
- [X] T005 Add the optional YAML `network` section
- [X] T006 Publish light state after commands and reconnects
- [X] T007 Add native tests and `scripts/tests`, build both boards
- [ ] T008 Choose the device's VLAN and address, and set `network` in `devices/feather-rgb-light.yml`
- [ ] T009 Deploy the `feather-test` broker account (prepared, waiting on the vanlab MQTT work)
- [X] T010 Create `data/config/runtime.json` with that account
- [ ] T011 Flash and run the acceptance scenarios in [spec.md](spec.md), following [quickstart.md](quickstart.md)
