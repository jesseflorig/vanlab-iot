#pragma once
#include <time.h>

/**
 * ClockGuard — decides whether the system clock can be trusted for TLS.
 *
 * The RP2040 has no battery-backed clock, so time() starts near 1970 on every
 * boot. Certificate dates cannot be checked until NTP has set it.
 */
namespace ClockGuard {

// 2026-01-01T00:00:00Z. Any real time is later than this.
static constexpr time_t EARLIEST_VALID = 1767225600;

inline bool isValid(time_t now) { return now >= EARLIEST_VALID; }

}  // namespace ClockGuard
