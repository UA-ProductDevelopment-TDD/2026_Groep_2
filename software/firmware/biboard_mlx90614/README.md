# MLX90614 op BiBoard V1 (via Grove I2C + Bluetooth naar Bittle Studio)

Deze module leest de **MLX90614**-warmtesensor uit via de Grove I2C-poort van het BiBoard V1 (`SCL`, `SDA`, `5V`, `GND`) en stuurt de metingen op 5 Hz door over Bluetooth (en USB Serial) in het formaat:

```text
TEMP:obj=24.35,amb=22.10
```

Bittle Studio (`studio-serial.js`) vangt deze lijnen op en stuurt ze door naar de Marshall-server (`/ws/studio-serial`), waarna de branddetectiemeter op gsm en VR live bijwerkt.

## Inbouwen in OpenCatEsp32

1. Kopieer `mlx90614_bittle.h` naar de map van je OpenCatEsp32-sketch (`OpenCatEsp32/`).
2. Voeg bovenaan `OpenCatEsp32.ino` toe:
   ```cpp
   #include "mlx90614_bittle.h"
   ```
3. Roep in `setup()` (na `Wire.begin()`) aan:
   ```cpp
   marshall_mlx90614::setup();
   ```
4. Roep in `loop()` aan (met `SerialBT` voor Bluetooth SPP op BiBoard V1, of `Serial` voor USB):
   ```cpp
   #ifdef BT_SSP
     if (SerialBT.hasClient()) {
       marshall_mlx90614::poll(SerialBT);
     }
   #else
     marshall_mlx90614::poll(Serial);
   #endif
   ```
