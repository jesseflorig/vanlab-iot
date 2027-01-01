# Device and MQTT interfaces

## Build inputs

Select the board with PlatformIO and the device file with `VANLAB_DEVICE`.
The [generator](../scripts/gen_config.py) produces the C++ configuration.
Do not edit generated headers. Keep credentials in the separate LittleFS
settings file described in [First device](first-device.md).

| Board environment | Example | Onboard pixel | W5500 SCK / MOSI / MISO / CS |
| --- | --- | --- | --- |
| feather_rp2040 | [RGB](../devices/feather-rgb-light.yml) | 16 | 10 / 11 / 12 / 21 |
| rp2040_shim | [Switch and dimmer](../devices/example.yml) | 23 | 18 / 19 / 20 / 10 |

Give each device a unique `device.id`, `mqtt.client_id` and `mqtt.topic_root`.
Set `device.name`, `device.board`, `mqtt.broker_host` (certificate hostname),
`broker_port`, `keepalive_s` and `socket_timeout_s` as in the examples.
Omit `network` for DHCP. See [static addressing](first-device.md#2-set-the-network).

The first standalone module needs an ID, name, type, one GPIO pin and the
`indicator` role. Only `neopixel_light` selects RGB mode. The status path
uses `neopixel_status` and constructs a light bundle from the first bundle
entry. Provide a switch and dimmer as in the Shim example. The default
Feather example lacks that bundle. Use the RGB example for the light test.

## Module lifecycle

[main.cpp](../src/main.cpp) validates pins and registers the selected
[modules](../include/IModule.h) and [bundles](../include/IBundle.h).
Implement setup, loop, identity, availability and discovery. Standalone
modules publish state and override resubscribe for inbound commands.
Bundles coordinate their modules with the queued event bus. Inject
[GPIO](../include/IGPIODriver.h) and [pixel](../include/INeoPixelDriver.h)
drivers so [host tests](../tests/) can exercise behavior without hardware.

## RGB light

Use the configured topic root for ROOT and the standalone module ID for ID.

| Topic | Payload |
| --- | --- |
| `homeassistant/light/<device_id>/ID/config` | Retained JSON discovery with device, unique ID, availability, state, command and RGB support |
| `ROOT/availability` | `online` or `offline` |
| `ROOT/ID/set` | JSON command, such as `{"state":"ON","color":{"r":0,"g":128,"b":255},"brightness":48}` |
| `ROOT/ID/state` | Retained state, color, brightness and `"color_mode":"rgb"` after commands and reconnects |

The Feather RGB state includes a `firmware` object on every report, including
reconnects. Fields are `version`, `commit`, `revision`, `config_sha256` and
`ca_sha256`. See [firmware identity](firmware-identity.md) for comparison
and the distinction between a device report and a measured image digest.

Color and brightness are independent integers per channel and level (0–255).
The driver scales each channel by brightness divided by 255, rounding to the
nearest integer. OFF blanks the LED but preserves settings in RAM. Adjusting
brightness alone while off leaves it off. ON reuses the stored settings,
initially white at full brightness. Zero brightness gives black even if the
logical state is ON. See the [command tests](../tests/test_neopixel_light/).

The [switch and dimmer bundle](../src/bundles/light/LightBundle.cpp) uses
the bundle ID and a different command suffix, `ROOT/ID/command`. Its local
switch toggles output through the event bus. Verify remote control separately
before deploying this profile.
