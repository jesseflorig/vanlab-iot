# Vanlab IoT guidelines

Firmware framework for MQTT devices on PoE RP2040 boards. [README.md](README.md) covers the layout,
setup and build. Follow [CONTRIBUTING.md](CONTRIBUTING.md) for engineering checks, test commands and the
pull request workflow.

- When the shared Vault is available, read `Projects/Vanlab IOT/` there first: `Spec.md` for scope,
  `Architecture.md` for design and `Decision Log.md` for accepted choices. The repository must stay
  usable without it.
- GitHub is authoritative and this repository is public. Never commit credentials, private keys,
  runtime settings or the details of deployed devices.
- Build and test freely. Flashing a device or changing a live broker needs approval for that action.
- Use only USB power while flashing, and disconnect USB before connecting PoE.
- Push, open a pull request or merge only with the owner's approval. Never force-push, bypass hooks or
  push directly to `main`.
- Record what was tested on hardware separately from what was only built or tested on the host.
