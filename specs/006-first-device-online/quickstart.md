# Quickstart: Flash the First Device

Run everything from the repository root.

## 1. Embed the broker CA

Needs access to the vanlab cluster. The file holds a public certificate, and both files are ignored by Git.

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
  ip: 10.1.30.10
  gateway: 10.1.30.1
  netmask: 255.255.255.0
  dns: 10.1.30.1
  # ntp_server: 10.1.30.1   # IPv4 address, defaults to the gateway
```

The device's VLAN must allow DNS and NTP to those addresses and TCP to the broker port in the device YAML. VLAN 30 allows this today on 30883, but has no port-forward for 8883.

## 3. Add the broker login

```sh
cp data/config/runtime.json.example data/config/runtime.json
```

Set `mqtt_username` and `mqtt_password`. Never commit this file. The certificate paths in it are not used.

## 4. Test and build

```sh
python3 -m unittest discover -s scripts/tests
pio test --environment native
export VANLAB_DEVICE=devices/feather-rgb-light.yml
pio run --environment feather_rp2040
```

`VANLAB_DEVICE` picks the device YAML. Without it, the build uses the example named in `platformio.ini`.

## 5. Flash over USB

Connect a USB data cable. If the board is not found, hold BOOTSEL while plugging it in.

```sh
pio run --target uploadfs --environment feather_rp2040
pio run --target upload --environment feather_rp2040
pio device monitor
```

## 6. Read the log

```
[ETH] Connected, IP ...
[NTP] Requesting time from ...
[NTP] Clock set
[MQTT] Connecting to mqtt.fleet1.lan:30883
[MQTT] Connected
```

| Last message | Likely cause |
|---|---|
| `/config/runtime.json missing or invalid` | `uploadfs` was not run, or the JSON is malformed |
| `W5500 not detected` | FeatherWing is not seated, or its CS jumper was cut |
| Nothing after boot | No link, or no DHCP server |
| `Requesting time` | NTP is blocked or not served at that address |
| `state=-2 tls=0` | DNS or TCP to the broker failed |
| `state=-2` with a TLS error | Wrong CA, hostname or clock |
| `state=4` or `state=5` | Broker rejected the login |
