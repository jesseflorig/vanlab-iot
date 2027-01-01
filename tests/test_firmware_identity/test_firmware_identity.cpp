#include <unity.h>
#include <ArduinoJson.h>
#include "../../src/core/Orchestrator.h"
#include "../../src/mqtt/MQTTClientWrapper.h"
#include "../../src/bundles/modules/neopixel/NeoPixelLightModule.h"
#include "../mocks/MockNeoPixelDriver.h"
#include "../mocks/MockGPIODriver.h"

// Replace the Arduino transport only. Exercise the real reconnect and RGB paths.
static int discoveries, subscriptions, states;
static const char identity[] =
    "{\"version\":\"v1.2.3\",\"commit\":\"0123456789012345678901234567890123456789\","
    "\"revision\":\"r001\",\"config_sha256\":\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\","
    "\"ca_sha256\":\"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\"}";

static bool subscription(const char* topic) {
    TEST_ASSERT_EQUAL_STRING("vanlab/demo/rgb/set", topic);
    ++subscriptions;
    return true;
}
static bool publication(const char* topic, const char* payload, bool retained) {
    TEST_ASSERT_TRUE(retained);
    TEST_ASSERT_TRUE(strlen(payload) + strlen(topic) + 7 <= 1024);
    JsonDocument doc;
    TEST_ASSERT_FALSE(deserializeJson(doc, payload));
    if (strcmp(topic, "homeassistant/light/demo/rgb/config") == 0) {
        ++discoveries;
        TEST_ASSERT_EQUAL_STRING("v1.2.3", doc["device"]["sw_version"].as<const char*>());
    } else {
        ++states;
        TEST_ASSERT_EQUAL_STRING("vanlab/demo/rgb/state", topic);
        TEST_ASSERT_TRUE(strlen(payload) < sizeof(BufferedMessage::payload));
        TEST_ASSERT_NOT_NULL(strstr(payload, identity));
        TEST_ASSERT_EQUAL_STRING(states == 1 ? "OFF" : "ON", doc["state"].as<const char*>());
        TEST_ASSERT_EQUAL_INT(states == 1 ? 255 : 48, doc["brightness"].as<int>());
    }
    return true;
}

void setUp() { discoveries = subscriptions = states = 0; }
void tearDown() {}

void test_identity_survives_command_and_reconnect() {
    DeviceConfig d{};
    d.device_id = "demo";
    d.device_name = "Demo";
    d.mqtt.topic_root = "vanlab/demo";
    ModuleConfig m{};
    m.id = "rgb";
    m.name = "RGB";
    RuntimeConfig r{};
    MockNeoPixelDriver driver;
    MockGPIODriver gpio;
    NeoPixelLightModule light(driver, m, d, identity, "v1.2.3");
    BundleRegistry registry;
    registry.registerModule(&light);
    MQTTClientWrapper mqtt(d, r);
    mqtt.captureSubscribe = subscription;
    mqtt.capturePublish = publication;
    Orchestrator app(registry, gpio, mqtt);
    app.setup();
    mqtt.simulateReconnect = true;
    app.loop();
    app.loop();
    const char command[] = "{\"state\":\"ON\",\"brightness\":48}";
    light.handleCommand(command, strlen(command));
    TEST_ASSERT_TRUE(light.publishState(mqtt));
    mqtt.simulateReconnect = true;
    app.loop();
    TEST_ASSERT_EQUAL_INT(2, discoveries);
    TEST_ASSERT_EQUAL_INT(2, subscriptions);
    TEST_ASSERT_EQUAL_INT(3, states);
    char small[128];
    TEST_ASSERT_FALSE(light.formatState(small, sizeof small));
}

int main(int, char**) {
    UNITY_BEGIN();
    RUN_TEST(test_identity_survives_command_and_reconnect);
    return UNITY_END();
}
