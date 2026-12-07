#pragma once
// MLX90614 IR temperature sensor module for Petoi Bittle X (BiBoard V1).
// Connect the MLX90614 to the BiBoard Grove I2C port (SCL, SDA, 5V, GND).
// Streams `TEMP:obj=<C>,amb=<C>` over Bluetooth (SerialBT) and USB Serial at 5 Hz
// so Bittle Studio can forward live fire-meter readings to the Marshall server.

#include <Arduino.h>
#include <Wire.h>

namespace marshall_mlx90614 {

constexpr uint8_t MLX_ADDR = 0x5A;
constexpr uint8_t REG_TAMBIENT = 0x06;
constexpr uint8_t REG_TOBJECT1 = 0x07;
constexpr unsigned long STREAM_INTERVAL_MS = 200;  // 5 Hz

static unsigned long lastPollMs = 0;
static bool initialized = false;

inline uint8_t crc8(uint8_t crc, uint8_t data) {
  crc ^= data;
  for (int i = 0; i < 8; i++) {
    crc = (crc & 0x80) ? (crc << 1) ^ 0x07 : (crc << 1);
  }
  return crc;
}

inline bool readReg(uint8_t reg, uint16_t &value) {
  Wire.beginTransmission(MLX_ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(MLX_ADDR, (uint8_t)3) != 3) return false;

  uint8_t lo = Wire.read();
  uint8_t hi = Wire.read();
  uint8_t pec = Wire.read();

  uint8_t crc = 0;
  crc = crc8(crc, MLX_ADDR << 1);
  crc = crc8(crc, reg);
  crc = crc8(crc, (MLX_ADDR << 1) | 1);
  crc = crc8(crc, lo);
  crc = crc8(crc, hi);
  if (crc != pec) return false;

  value = ((uint16_t)hi << 8) | lo;
  return !(value & 0x8000);
}

inline bool readCelsius(uint8_t reg, float &celsius) {
  uint16_t raw = 0;
  if (!readReg(reg, raw)) return false;
  celsius = raw * 0.02f - 273.15f;
  return true;
}

inline void setup() {
  // OpenCat already initializes Wire on the BiBoard I2C bus (shared with the Grove I2C port).
  // SMBus requires <= 100 kHz for reliable MLX90614 reads.
  Wire.setClock(100000);
  initialized = true;
}

// Call this inside OpenCat's main loop(). Non-blocking.
template <typename BtStream>
inline void poll(BtStream &btStream) {
  if (!initialized) setup();
  unsigned long now = millis();
  if (now - lastPollMs < STREAM_INTERVAL_MS) return;
  lastPollMs = now;

  float ambient = 0.0f;
  float object = 0.0f;
  if (!readCelsius(REG_TAMBIENT, ambient) || !readCelsius(REG_TOBJECT1, object)) {
    return;
  }

  char line[48];
  snprintf(line, sizeof(line), "TEMP:obj=%.2f,amb=%.2f\n", object, ambient);
  btStream.print(line);
  if (&btStream != &Serial) {
    Serial.print(line);
  }
}

}  // namespace marshall_mlx90614
