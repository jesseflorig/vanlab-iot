# Implementation Plan: First Device Online

**Branch**: `006-first-device-online` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

## Problems found and decisions

| Problem in 005 | Decision |
|---|---|
| The Feather passed GPIO 18/19/20 to `SPI1`. They belong to SPI0, so the core panics at boot. | Use `SPI`. This corrects feature 002's research. |
| The W5500 driver waited for an interrupt on GPIO 12. The FeatherWing's IRQ jumper is [open by default](https://hackaday.io/project/168356/log/172769). | Poll on both boards. |
| `ESP_SSLClient::setClient()` defaults to SSL off, so MQTT login would have been sent in plaintext. It also seeds TLS from an unseeded `rand()`. | Replace it with the core's `WiFiClientSecure`, which always encrypts and uses the hardware random source. This removes a dependency. |
| A missing CA silently disabled certificate checks. | `#error` at build time. |
| Nothing set the clock, so certificate dates could not be checked. | NTP from the gateway, or `network.ntp_server`. No connection until the clock is valid. |
| Nothing called `publishState()`. Home Assistant also needs `color_mode` in the state to read the color. | Publish after each command and reconnect, and include `color_mode`. |
| `data/config/runtime.json` was not ignored by Git. | Ignore it. |

Library versions are now pinned to the ones tested.

## Constitution Check

| Principle | Status | Notes |
|---|---|---|
| I. Offline-First | ⚠️ Existing gap | Connects still block the loop. See Out of Scope in the spec. |
| II. Secure Transport | ✅ Fixed | TLS 1.2 with CA, hostname and date checks. No insecure path. Credentials stay in LittleFS rather than YAML, as before. |
| III. HA Discovery | ✅ | The deprecated `color_mode` discovery flag is removed. Topics are unchanged. |
| IV. YAML-Configurable | ✅ | Adds an optional `network` section. Existing files remain valid. |
| V. Robust Testing | ⚠️ Partial | Host tests cover the logic. The end-to-end MQTTS cycle needs hardware. |

## Verification without hardware

- Native tests and generator tests pass, and both boards build.
- The core's BearSSL source, built for macOS, completed a verified TLS 1.2 handshake with the live broker. It rejected a wrong CA and a wrong hostname.
