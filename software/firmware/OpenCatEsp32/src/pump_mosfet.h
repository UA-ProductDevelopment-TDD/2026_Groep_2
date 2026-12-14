#pragma once
// Water pump MOSFET controller for Petoi Bittle X (BiBoard V1.0).
// Connect MOSFET SIG/In to GPIO 10 (Grove UART2 TX on BiBoard V1.0: RX=GPIO9, TX=GPIO10, 5V, GND).
// Drives the 3.3V CONJOIN CJWP08-AB03A10 pump at ~66% PWM (effective ~3.3V from the 5V Grove rail)
// and enforces a hard safety timeout (MAX_SPRAY_MS) so the pump can never stay stuck ON.

#include <Arduino.h>

namespace marshall_pump {

constexpr uint8_t PUMP_PIN = 10;              // Grove UART2 TX (GPIO 10) on BiBoard V1.0
constexpr uint8_t PUMP_PWM_CHANNEL = 15;      // Dedicated LEDC channel (servos use 0..11)
constexpr uint32_t PUMP_PWM_FREQ_HZ = 20000;  // 20 kHz silent PWM
constexpr uint8_t PUMP_PWM_RESOLUTION = 8;    // 0..255
constexpr uint8_t PUMP_PWM_DUTY = 168;        // ~66% duty -> ~3.3V effective from 5V rail
constexpr unsigned long MAX_SPRAY_MS = 5000;  // Hard safety cutoff (5 seconds)

static bool pumpActive = false;
static unsigned long pumpOnMs = 0;

inline void setup() {
  ledcSetup(PUMP_PWM_CHANNEL, PUMP_PWM_FREQ_HZ, PUMP_PWM_RESOLUTION);
  ledcAttachPin(PUMP_PIN, PUMP_PWM_CHANNEL);
  ledcWrite(PUMP_PWM_CHANNEL, 0);
  pumpActive = false;
}

inline void set(bool on) {
  if (on) {
    ledcWrite(PUMP_PWM_CHANNEL, PUMP_PWM_DUTY);
    pumpActive = true;
    pumpOnMs = millis();
  } else {
    ledcWrite(PUMP_PWM_CHANNEL, 0);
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
