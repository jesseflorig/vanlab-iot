/**
 * main.cpp — vanlab-iot Arduino entry point.
 *
 * Wires together the generated DeviceConfig (from scripts/gen_config.py),
 * the RuntimeConfig (loaded from LittleFS /config/runtime.json), the
 * Orchestrator, and the application bundles.
 *
 * To add bundles or standalone modules:
 *  1. Declare them as static globals below.
 *  2. Register them in setup() via registry.registerBundle() or
 *     registry.registerModule().
 */

#include "vanlab-iot.h"

// Generated at build time by scripts/gen_config.py
// Defines: extern const DeviceConfig DEVICE_CONFIG;
#include "generated_config.h"
#include "generated_identity.h"

// ── Ethernet (board-specific W5500 init) ──────────────────────────────────────

#include <W5500lwIP.h>
#include <time.h>
#include "mqtt/ClockGuard.h"

// The PoE FeatherWing ships with its IRQ jumper (SJIRQ) open, so the W5500
// interrupt never reaches the board. -1 makes the driver poll instead.
static constexpr int8_t W5500_POLLED = -1;

#ifdef BOARD_FEATHER_RP2040
  // Adafruit RP2040 Feather + Silicognition PoE FeatherWing
  // SPI0: SCK=18, MOSI=19, MISO=20 — CS=10
  static Wiznet5500lwIP eth(/*CS=*/10, SPI, W5500_POLLED);
  static void setupSPI() {
      SPI.setRX(20);
      SPI.setTX(19);
      SPI.setSCK(18);
  }
#elif defined(BOARD_RP2040_SHIM)
  // Silicognition RP2040-Shim + PoE FeatherWing (Feather D10=GPIO21)
  // The core maps SPI to the SPI1 peripheral: SCK=10, MOSI=11, MISO=12 — CS=21
  static Wiznet5500lwIP eth(/*CS=*/21, SPI, W5500_POLLED);
  static void setupSPI() {
      SPI.setRX(12);
      SPI.setTX(11);
      SPI.setSCK(10);
  }
#else
  #error "No board macro defined. Build with -DBOARD_FEATHER_RP2040 or -DBOARD_RP2040_SHIM."
#endif

// ── Hardware abstraction ──────────────────────────────────────────────────────

static RP2040GPIODriver gpio;

// ── Runtime config ────────────────────────────────────────────────────────────

static RuntimeConfig runtimeConfig;

// ── NeoPixel driver ───────────────────────────────────────────────────────────

// NeoPixel driver — pin comes from first standalone module's GPIO config
static RP2040NeoPixelDriver neoPixelDriver(
    (uint8_t)DEVICE_CONFIG.standalone_modules[0].gpio.pins[0]);

// ── NeoPixel mode selection ───────────────────────────────────────────────────
//
// Operating mode is determined at runtime from the YAML device config rather
// than a compile-time flag. A standalone module with type "neopixel_light"
// activates NeoPixelLightModule (HA RGB light). All other values use
// NeoPixelStatusModule + LightBundle (original behaviour).
//
// Bundles and modules are declared as function-local statics in setup() so
// only the active branch is ever constructed.

static bool isNeoPixelLightMode() {
    return DEVICE_CONFIG.standalone_module_count > 0
        && DEVICE_CONFIG.standalone_modules[0].type != nullptr
        && strcmp(DEVICE_CONFIG.standalone_modules[0].type, "neopixel_light") == 0;
}

// Pointer set in setup() — used by loop() to update status LED state.
static NeoPixelStatusModule* s_statusModule = nullptr;

// ── Registry & Orchestrator ───────────────────────────────────────────────────

static BundleRegistry    registry;
static MQTTClientWrapper mqtt(DEVICE_CONFIG, runtimeConfig);
static Orchestrator      orchestrator(registry, gpio, mqtt);

// ── Network & clock ───────────────────────────────────────────────────────────

static bool s_ethernetReady = false;

static bool beginNetwork() {
    const NetworkConfig& net = DEVICE_CONFIG.network;
    if (net.ip) {
        IPAddress ip, gateway, netmask, dns;
        if (!ip.fromString(net.ip) || !gateway.fromString(net.gateway) ||
            !netmask.fromString(net.netmask) || !dns.fromString(net.dns) ||
            !eth.config(ip, gateway, netmask, dns)) {
            Serial.println("[ETH] ERROR: invalid static network config");
            return false;
        }
    }
    if (!eth.begin()) {
        Serial.println("[ETH] ERROR: W5500 not detected");
        return false;
    }
    return true;
}

// Starts NTP once the link has an address, then reports when the clock is set.
static void updateClock() {
    static bool started  = false;
    static bool reported = false;

    if (!started) {
        if (!s_ethernetReady || !eth.connected()) {
            // Repeated because USB serial usually attaches after boot messages
            static uint32_t lastReportMs = 0;
            if (millis() - lastReportMs >= 5000) {
                lastReportMs = millis();
                Serial.printf("[IDENTITY] %s\n", BUILD_IDENTITY);
                Serial.printf("[BOOT] %s: config OK, %s\n", DEVICE_CONFIG.device_id,
                              s_ethernetReady ? "W5500 OK, waiting for network"
                                              : "ERROR: Ethernet setup failed");
            }
            return;
        }
        IPAddress ntp = eth.gatewayIP();
        if (DEVICE_CONFIG.network.ntp_server) {
            ntp.fromString(DEVICE_CONFIG.network.ntp_server);
        }
        Serial.printf("[ETH] Connected, IP %s\n", eth.localIP().toString().c_str());
        Serial.printf("[NTP] Requesting time from %s\n", ntp.toString().c_str());
        NTP.begin(ntp);
        started = true;
    } else if (!reported && ClockGuard::isValid(time(nullptr))) {
        Serial.println("[NTP] Clock set");
        reported = true;
    }
}

// ── Arduino entry points ──────────────────────────────────────────────────────

void setup() {
    Serial.begin(115200);
    Serial.printf("[IDENTITY] %s\n", BUILD_IDENTITY);

    // Initialize Ethernet (board-specific SPI pins + W5500)
    setupSPI();
    s_ethernetReady = beginNetwork();  // on failure the device keeps running offline

    // Load runtime secrets from LittleFS
    if (!ConfigLoader::load(runtimeConfig)) {
        // Halt — cannot connect to broker without credentials
        while (true) {
            Serial.println("ERROR: /config/runtime.json missing or invalid. Run uploadfs. Halting.");
            delay(5000);
        }
    }

    // Validate GPIO pins against the board's legal pin set
    if (!ConfigLoader::validatePins(DEVICE_CONFIG)) {
        while (true) {
            Serial.println("ERROR: Device config contains invalid GPIO pin for this board. Halting.");
            delay(5000);
        }
    }

    if (isNeoPixelLightMode()) {
        static NeoPixelLightModule neoPixelLight(
            neoPixelDriver, DEVICE_CONFIG.standalone_modules[0], DEVICE_CONFIG,
            BUILD_IDENTITY, BUILD_VERSION);
        registry.registerModule(&neoPixelLight);
        mqtt.setMessageCallback([](char* topic, uint8_t* payload, unsigned int len) {
            (void)topic;  // only one subscribed topic in this config
            neoPixelLight.handleCommand((const char*)payload, len);
            neoPixelLight.publishState(mqtt);
        });
    } else {
        static LightBundle lightBundle(DEVICE_CONFIG.bundles[0], DEVICE_CONFIG);
        static NeoPixelStatusModule neoPixelStatus(
            neoPixelDriver, DEVICE_CONFIG.standalone_modules[0], DEVICE_CONFIG);
        s_statusModule = &neoPixelStatus;
        registry.registerBundle(&lightBundle);
        registry.registerModule(&neoPixelStatus);
    }

    orchestrator.setup();
}

void loop() {
    updateClock();

    if (s_statusModule) {
        // Reflect MQTT connection state on the onboard NeoPixel status indicator
        switch (mqtt.state()) {
            case MQTTClientWrapper::ConnState::Connected:
                s_statusModule->setState(NeoPixelStatusModule::StatusState::Connected);
                break;
            default:
                s_statusModule->setState(NeoPixelStatusModule::StatusState::Connecting);
                break;
        }
    }

    orchestrator.loop();
}
