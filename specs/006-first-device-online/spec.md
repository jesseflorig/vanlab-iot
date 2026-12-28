# Feature Specification: First Device Online

**Feature Branch**: `006-first-device-online`  
**Created**: 2026-12-28  
**Status**: Ready for hardware test  
**Input**: "Accomplish everything needed before the first firmware flash"

## User Scenario

Flash an Adafruit RP2040 Feather with a Silicognition PoE FeatherWing. It joins the
wired network, connects to the broker over verified TLS, and appears in Home Assistant
as an RGB light that can be controlled.

**Acceptance scenarios** (hardware required, none run yet):

1. **Given** a provisioned device, **When** it boots with the network up, **Then** a light entity appears in Home Assistant within 30 seconds.
2. **Given** the light is online, **When** it is switched or recolored in Home Assistant, **Then** the NeoPixel changes and Home Assistant keeps showing the new state.
3. **Given** firmware built with the wrong CA, **When** it boots, **Then** it never sends its credentials and logs a TLS error.
4. **Given** the network cable is removed and replaced, **When** the link returns, **Then** the device reconnects and reports its current state.

## Requirements

- **FR-001**: The Feather MUST use the SPI peripheral that its W5500 pins belong to.
- **FR-002**: Ethernet MUST work with the FeatherWing's IRQ jumper open, as shipped.
- **FR-003**: Every broker connection MUST be encrypted and MUST verify the CA, hostname and certificate dates.
- **FR-004**: A build without a CA certificate MUST fail.
- **FR-005**: The device MUST set its clock by NTP before it contacts the broker.
- **FR-006**: A device MUST support a static address from YAML and use DHCP when none is given.
- **FR-007**: The light MUST report its state after every command and on every reconnect.
- **FR-008**: Broker credentials MUST NOT be committed or printed.

## Out of Scope

- Client certificates. The live broker does not require them.
- Non-blocking connects. A connection attempt still blocks the main loop, for up to about 15 seconds during the TLS handshake. This conflicts with Constitution Principle I and predates this feature. It matters once a device has a physical switch.
- Renewing the CA on deployed devices. The embedded CA expires 2029-12-27, and replacing it needs a reflash.
