// Native tests can capture messages without linking the Arduino transport.
#ifndef ARDUINO

#include "MQTTClientWrapper.h"
#include <string.h>

MQTTClientWrapper::MQTTClientWrapper(const DeviceConfig& cfg, const RuntimeConfig& rt)
    : _cfg(cfg)
    , _rt(rt)
    , _state(ConnState::Disconnected)
    , _backoffMs(BACKOFF_INITIAL_MS)
    , _lastAttemptMs(0)
    , _justReconnected(false)
    , _reconnectCb(nullptr)
    , _reconnectCtx(nullptr)
{}

void  MQTTClientWrapper::begin()                                      {}
void MQTTClientWrapper::loop() {
    _justReconnected = simulateReconnect;
    simulateReconnect = false;
}
bool MQTTClientWrapper::publish(const char* topic, const char* payload, bool retain) {
    return capturePublish && capturePublish(topic, payload, retain);
}
bool MQTTClientWrapper::subscribe(const char* topic) {
    return captureSubscribe && captureSubscribe(topic);
}
void  MQTTClientWrapper::onReconnect(ReconnectCallback cb, void* ctx) { _reconnectCb = cb; _reconnectCtx = ctx; }
void  MQTTClientWrapper::setMessageCallback(void (*)(char*, uint8_t*, unsigned int)) {}

bool  MQTTClientWrapper::attemptConnect()                             { return false; }
void  MQTTClientWrapper::onConnected()                                {}
void  MQTTClientWrapper::drainBuffer()                                {}

#endif // !ARDUINO
