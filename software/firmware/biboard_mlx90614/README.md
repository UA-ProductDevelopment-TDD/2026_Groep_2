# MLX90614 en MOSFET-pomp op BiBoard V1 (OpenCatEsp32)

Deze map bevat twee header-only modules voor de OpenCatEsp32-firmware op het BiBoard V1:

1. **`mlx90614_bittle.h`** — leest de **MLX90614**-warmtesensor uit via de Grove I2C-poort (`SCL`, `SDA`, `5V`, `GND`, adres `0x5A`), vergrendelt de I2C-bus met OpenCat's `cameraLockI2c`/`imuLockI2c` zodat `taskIMU` op Core 0 niet botst, schakelt tijdelijk naar **100 kHz SMBus** (en terug naar 400 kHz), en stuurt de metingen op 5 Hz door over Bluetooth (`SerialBT`) en USB Serial in het formaat:

```text
TEMP:obj=24.35,amb=22.10
```

Bittle Studio (`studio-serial.js`) vangt deze lijnen op en stuurt ze door naar de Marshall-server (`/ws/studio-serial`), waarna de branddetectiemeter op gsm en VR live bijwerkt.

2. **`pump_mosfet.h`** — stuurt de waterpomp aan via een logic-level MOSFET op **GPIO 10** (`UART_TX2`, de `TX`-pin op de Grove `RX TX 5V GND`-poort van BiBoard V1.0: `RX=GPIO9`, `TX=GPIO10`, `5V`, `GND`). De module forceert een harde veiligheidstimeout (`MAX_SPRAY_MS = 5000`, 5 seconden) zodat de pomp altijd automatisch uitgaat, ook als Bluetooth of WiFi wegvalt. Vanaf de server wordt de pomp geschakeld met `W10 1~` (aan) en `W10 0~` (uit).

## Inbouwen in OpenCatEsp32

1. Kopieer `mlx90614_bittle.h` en `pump_mosfet.h` naar de map van je OpenCatEsp32-sketch (`OpenCatEsp32/`).
2. Voeg bovenaan `OpenCatEsp32.ino` toe:
   ```cpp
   #include "mlx90614_bittle.h"
   #include "pump_mosfet.h"
   ```
3. Roep in `setup()` (na `Wire.begin()`) aan:
   ```cpp
   marshall_mlx90614::setup();
   marshall_pump::setup();
   ```
4. Roep in `loop()` aan (met `SerialBT` voor Bluetooth SPP op BiBoard V1, of `Serial` voor USB):
   ```cpp
   marshall_pump::poll();
   #ifdef BT_SSP
     if (SerialBT.hasClient()) {
       marshall_mlx90614::poll(SerialBT);
     }
   #else
     marshall_mlx90614::poll(Serial);
   #endif
   ```
   Schakel de pomp vanuit de seriële/WebSocket-handler met `marshall_pump::set(true)` / `marshall_pump::set(false)` (of via het standaard OpenCat `W10 1~` / `W10 0~` commando).
