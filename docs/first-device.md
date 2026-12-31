# Quickstart: Flash the First Device

Run everything from the repository root. Select a private device YAML with
your unique IDs, broker hostname, port and topic root. The checked-in examples
are for builds and tests only. Replace the sample path below before flashing.

## 1. Embed the broker CA

For your own broker, obtain its trusted public CA certificate from the operator
and save it as `data/certs/ca.crt`. Never use a private key here. Skip the
`kubectl` command unless you are provisioning against the Vanlab cluster.

```sh
kubectl --context=default -n home-automation get configmap mqtt-trust-public \
  -o jsonpath='{.data.ca\.crt}' > data/certs/ca.crt
openssl x509 -in data/certs/ca.crt -noout -subject -enddate
python3 scripts/gen_certs.py data/certs/ca.crt
```

## 2. Set the network

Leave out `network` to use DHCP. For a static address, add this to the device YAML:

```yaml
network:
  ip: 192.0.2.10
  gateway: 192.0.2.1
  netmask: 255.255.255.0
  dns: 192.0.2.1
  # ntp_server: 192.0.2.1   # IPv4 address, defaults to the gateway
```

The device's VLAN must allow DNS and NTP to those addresses and TCP to the broker port in the device YAML.

## 3. Add the broker login

```sh
cp -n data/config/runtime.json.example data/config/runtime.json
```

Set `mqtt_username` and `mqtt_password`. Never commit this file. The certificate paths in it are not used.

## 4. Test and build

```sh
python3 -m unittest discover -s scripts/tests
pio test --environment native
export VANLAB_DEVICE="$HOME/path/to/private/devices/my-light.yml"
pio run --environment feather_rp2040
```

`VANLAB_DEVICE` picks the device YAML. Without it, the build uses the example named in `platformio.ini`.

## 5. Stage one: flash over USB

Leave the network cable unplugged, so USB is the only power source. Connect a USB
data cable. If the board is not found, hold BOOTSEL while plugging it in.

```sh
pio run --target uploadfs --environment feather_rp2040
pio run --target upload --environment feather_rp2040
pio device monitor
```

With the FeatherWing seated, this line repeats every 5 seconds:

```
[BOOT] <device-id>: config OK, W5500 OK, waiting for network
```

| Message | Likely cause |
|---|---|
| `/config/runtime.json missing or invalid` | `uploadfs` was not run, or the JSON is malformed |
| `Ethernet setup failed` | FeatherWing is not seated, its CS jumper was cut, or the static address is invalid |

## 6. Stage two: move to the PoE switch

Unplug USB first, then connect the network cable to the PoE port. There is no serial
log in this stage, so watch the broker instead:

```sh
kubectl --context=default -n home-automation logs deploy/mosquitto --since=5m -f
```

| Broker log | Meaning |
|---|---|
| A connection from the configured client ID | TLS and login work. Check Home Assistant for the light. |
| `not authorised` | Network, clock and TLS work. The account is not deployed or the password differs. |
| A TLS or socket error | The device reached the broker but the handshake failed |
| Nothing new | No power, link, DHCP, DNS or NTP |

## 7. Verify the light in Home Assistant

Time from power-on until the light becomes available. The target is 30 seconds.
Change the color and brightness, check the LED and reported state, then restore
the original settings. Disconnect and reconnect PoE. Check for a new broker
login and confirm that Home Assistant shows the current state again.

For a negative test on a bench device, use a different public CA and test
credentials. Confirm a TLS error and no broker login, then rebuild with the
correct CA and restore the intended settings before returning to service.

See the [RGB command contract](interfaces.md#rgb-light) for expected state reports.
