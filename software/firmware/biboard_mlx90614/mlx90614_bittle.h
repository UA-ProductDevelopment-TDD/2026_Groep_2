#pragma once
// MLX90614 IR temperature sensor module for Petoi Bittle X (BiBoard V1).
// Connect the MLX90614 to the BiBoard Grove I2C port (SCL, SDA, 5V, GND).
// Coordinates with OpenCat's IMU task via cameraLockI2c / imuLockI2c so Wire
// is never accessed concurrently from both ESP32 cores.
// Streams `TEMP:obj=<C>,amb=<C>` over Bluetooth (SerialBT) and USB Serial at 5 Hz.

#include <Arduino.h>
#include <Wire.h>

extern bool imuLockI2c;
extern bool cameraLockI2c;

namespace marshall_mlx90614 {

constexpr uint8_t MLX_ADDR = 0x5A;
constexpr uint8_t REG_TAMBIENT = 0x06;
constexpr uint8_t REG_TOBJECT1 = 0x07;
constexpr unsigned long STREAM_INTERVAL_MS = 200;  // 5 Hz

static unsigned long lastPollMs = 0;

inline uint8_t crc8(uint8_t crc, uint8_t data) {
  crc ^= data;
  for (int i = 0; i < 8; i++) {
    crc = (crc & 0x80) ? (crc << 1) ^ 0x07 : (crc << 1);
  }
  return crc;
}

inline bool readRegUnlocked(uint8_t reg, uint16_t &value) {
  Wire.beginTransmission(MLX_ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) {
    Wire.endTransmission(true);  // release bus cleanly on error
    return false;
  }
  if (Wire.requestFrom(MLX_ADDR, (uint8_t)3, (uint8_t)true) != 3) return false;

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

inline bool readCelsiusUnlocked(uint8_t reg, float &celsius) {
  uint16_t raw = 0;
  if (!readRegUnlocked(reg, raw)) return false;
  celsius = raw * 0.02f - 273.15f;
  return true;
}

inline void setup() {
  // Wire is already initialized by OpenCat's initRobot().
}

// Call this inside OpenCat's main loop(). Thread-safe with taskIMU on Core 0.
template <typename BtStream>
inline void poll(BtStream &btStream) {
  unsigned long now = millis();
  if (now - lastPollMs < STREAM_INTERVAL_MS) return;
  lastPollMs = now;

  // Acquire OpenCat's shared I2C lock so taskIMU (Core 0) never collides with Wire
  cameraLockI2c = true;
  unsigned long waitStart = millis();
  while (imuLockI2c) {
    if (millis() - waitStart > 20) {
      cameraLockI2c = false;
      return;
    }
    delay(1);
  }

  float ambient = 0.0f;
  float object = 0.0f;
  uint32_t prevClock = Wire.getClock();
  Wire.setTimeOut(20);
  Wire.setClock(100000);  // MLX90614 SMBus requires <= 100 kHz
  bool ok = readCelsiusUnlocked(REG_TAMBIENT, ambient) && readCelsiusUnlocked(REG_TOBJECT1, object);
  Wire.setClock(prevClock > 0 ? prevClock : 400000);

  cameraLockI2c = false;

  if (!ok) return;

  char line[48];
  snprintf(line, sizeof(line), "TEMP:obj=%.2f,amb=%.2f\n", object, ambient);
  btStream.print(line);
  if (static_cast<const Stream *>(&btStream) != static_cast<const Stream *>(&Serial)) {
    Serial.print(line);
  }
}

}  // namespace marshall_mlx90614
