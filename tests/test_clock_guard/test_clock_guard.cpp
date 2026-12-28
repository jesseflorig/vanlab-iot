#include <unity.h>
#include "../../src/mqtt/ClockGuard.h"

void setUp() {}
void tearDown() {}

void test_unset_clock_is_invalid() {
    TEST_ASSERT_FALSE(ClockGuard::isValid(0));
    TEST_ASSERT_FALSE(ClockGuard::isValid(3600));  // an hour after boot, no NTP
}

void test_boundary() {
    TEST_ASSERT_FALSE(ClockGuard::isValid(1767225599));  // 2025-12-31T23:59:59Z
    TEST_ASSERT_TRUE(ClockGuard::isValid(1767225600));   // 2026-01-01T00:00:00Z
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_unset_clock_is_invalid);
    RUN_TEST(test_boundary);
    return UNITY_END();
}
