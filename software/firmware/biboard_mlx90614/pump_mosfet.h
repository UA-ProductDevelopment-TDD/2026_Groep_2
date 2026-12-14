#pragma once
// Water pump MOSFET controller for Petoi Bittle X (BiBoard V1.0).
// Connect MOSFET SIG/PWM to GPIO 25 (Grove Digital/UART port: IO25, IO26, 5V, GND).
// Enforces a hard safety timeout (MAX_SPRAY_MS) so the pump can never stay stuck ON
// if Bluetooth or WiFi disconnects.

#include <Arduino.h>

namespace marshall_pump {

constexpr uint8_t PUMP_PIN = 25;              // Grove IO25 on BiBoard V1.0
constexpr unsigned long MAX_SPRAY_MS = 5000;  // Hard safety cutoff (5 seconds)

static bool pumpActive = false;
static unsigned long pumpOnMs = 0;

inline void setup() {
  pinMode(PUMP_PIN, OUTPUT);
  digitalWrite(PUMP_PIN, LOW);
  pumpActive = false;
}

inline void set(bool on) {
  if (on) {
    digitalWrite(PUMP_PIN, HIGH);
    pumpActive = true;
    pumpOnMs = millis();
  } else {
    digitalWrite(PUMP_PIN, LOW);
    pumpActive = false;
  }
}

inline bool isOn() {
  return pumpActive;
}

// Call in OpenCat's main loop(). Guarantees the pump always shuts off after MAX_SPRAY_MS.
inline void poll() {
  if (pumpActive && (millis() - pumpOnMs >= MAX_SPRAY_MS)) {
    set(false);
  }
}

}  // namespace marshall_pump
