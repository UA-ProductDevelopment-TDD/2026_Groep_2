# Software

Firmware and code that drives the add-on.

## Livebeeld met de Seeed XIAO ESP32-S3 Sense

### Firmware uploaden

1. Klik de Sense-uitbreiding met de camera op de XIAO, sluit de wifi-antenne aan en verbind de XIAO met de laptop via een USB-datakabel.
2. Kopieer `software/firmware/xiao_camera/secrets.example.h` naar `secrets.h` in dezelfde map. Vul de naam en het wachtwoord van het 2,4 GHz-netwerk in. Verbind de laptop en de XIAO met hetzelfde netwerk. Gebruik bijvoorbeeld een eigen router of hotspot.
3. Open [xiao_camera.ino](firmware/xiao_camera/xiao_camera.ino) in de Arduino IDE. Selecteer **XIAO_ESP32S3** uit **esp32 by Espressif Systems** en zet **PSRAM** op **OPI PSRAM** en **USB CDC On Boot** op **Enabled**. Upload naar de USB-poort van de XIAO. De pinnen en PSRAM-instellingen staan in de [camerahandleiding van Seeed](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/) en het [Espressif-voorbeeld](https://github.com/espressif/arduino-esp32/blob/master/libraries/ESP32/examples/Camera/CameraWebServer/camera_pins.h).
4. Open de seriële monitor op **115200 baud** en druk desnoods op RESET. Kopieer het IP-adres uit de regel `Camera stream: http://…:81/stream`.

Hetzelfde kan met Arduino CLI. Vervang `<usb-poort>` door de poort die `arduino-cli board list` voor de XIAO toont.

```sh
arduino-cli compile --upload -p '<usb-poort>' --fqbn esp32:esp32:XIAO_ESP32S3:PSRAM=opi software/firmware/xiao_camera
arduino-cli monitor -p '<usb-poort>' -c baudrate=115200
```

### Livebeeld testen

1. Maak of bewerk `.env` in de reporoot. Voeg `CAMERA_IP='<camera-ip>'` toe met het adres uit de seriële monitor. `.env` gebruikt Bash-toewijzingen. `.env` en `secrets.h` worden door Git genegeerd.
2. Start het prototype met `bash software/run_prototype.sh` vanuit de reporoot. Het script gebruikt de XIAO zodra `CAMERA_IP` of `CAMERA_STREAM_URL` is ingesteld. Zonder cameraconfiguratie start de lokale simulator met synthetisch beeld.
3. Open op de laptop `http://localhost:8000/`. Beweeg de camera en controleer of het beeld en de camerastatus volgen. Open op de gsm `http://<laptop-ip>:8000/` en op de Quest 3 `https://<laptop-ip>:8443/` met een vertrouwd lokaal certificaat. Open beide tegelijk om te controleren of ze hetzelfde livebeeld zien.
4. Onderbreek de USB-voeding van de XIAO. De camerastatus valt na ongeveer drie seconden weg. Sluit de XIAO opnieuw aan. Het beeld hoort automatisch terug te keren zolang het IP-adres gelijk blijft. Reserveer indien mogelijk het IP-adres in de router.

Je kunt het livebeeld testen met alleen de XIAO en de laptop. De MLX90614 blijft aangesloten op het BiBoard en stuurt de temperatuur apart door.

## Video Stream & WebXR Server Prototype

Werkend prototype voor videostreaming, besturing via gsm en Meta Quest WebXR, warmtetelemetrie en MOSFET-pompbesturing.

### Onderdelen

- [`server/main.py`](server/main.py): FastAPI-bridge-server (HTTP `:8000` en HTTPS/WSS `:8443`).
  - Video-ingest via **Push** (`WS /ws/camera` of `POST /api/camera/frame`) en **Pull** (`CAMERA_STREAM_URL` / `CAMERA_IP` multipart MJPEG).
  - Live distributie naar browsers via `GET /stream` (MJPEG), `GET /frame.jpg` en binaire WebSocket-frames op `WS /ws`, plus Marshall SVG-assets op `GET /assets/ui/...`.
  - Implementeert het JSON WebSocket-protocol uit [`docs/interfaces.md`](../docs/interfaces.md) (`status`, `fire`, `drive`, `spray`, `extinguish`, `action`, `stop`), inclusief 30 s watertank-simulatie en 5 s veiligheidstimeout op de pomp.
- [`server/bittle_driver.py`](server/bittle_driver.py): vertaalt joystick- en VR-inputs naar Petoi OpenCat-gangen (`kwkF`, `ktrF`, `kwkL`, `kwkR`, `kbk`, `kbalance`, `ksit`, `kup`, `khi`).
- [`server/static/index.html`](server/static/index.html) & [`server/static/ui-assets.js`](server/static/ui-assets.js): Web- en WebXR-portaal (Three.js) met Marshall SVG UI-assets (`ui-ux/marshall-ui-svg/`): op gsm interactieve SVG-joystick, hold-to-spray spuitknop, emotes en landscape fullscreen; in VR compacte SVG-badgebalk, richtvizier, vuur- en waterbotmeter, en besturing (thumbstick, grip turbo, A zit/sta, B/X begroeten, LT vergrendelen, LT+RT spuiten, Y noodstop).
- [`server/static/studio-serial.js`](server/static/studio-serial.js) & [`server/static/studio-viewport.js`](server/static/studio-viewport.js): koppelingen met Bittle Studio voor seriële/Bluetooth-besturing + pomp (`W10 1~`/`W10 0~`) + MLX90614-telemetrie (`TEMP:obj=...,amb=...`), en live viewport-streaming (**Perspective** / **Dog POV**).
- [`firmware/biboard_mlx90614/`](firmware/biboard_mlx90614/README.md): OpenCatEsp32-headers voor de MLX90614 op BiBoard Grove I2C (`mlx90614_bittle.h`) en de MOSFET-waterpomp op GPIO 10 (`pump_mosfet.h`).
- [`camera_sim/simulator.py`](camera_sim/simulator.py): gesimuleerde XIAO ESP32-S3 Sense + MLX90614 (synthetische theelichtje-scène, webcam of video via `--source`).

### Quick Start (One Command)

Start op de Fedora-laptop vanuit de reporoot de VR-portal en Bittle Studio als gebruikersservices:

```sh
./software/start_vr.sh        # Fysieke Bittle via Bluetooth / USB serial in Studio
./software/start_vr.sh --sim  # Alleen de gesimuleerde Bittle
./software/stop_vr.sh         # VR-portal, eventuele camerasimulator en Studio afsluiten
```

Kies één startcommando. Gebruik het stopscript voordat je van modus wisselt. Het startscript gebruikt standaard de Bittle Studio-checkout naast deze repo. Met `BITTLE_STUDIO_DIR` kun je een ander pad opgeven. Voor fysieke besturing moet de seriële Studio-hook hieronder eenmalig geïnstalleerd zijn en moet je de robot in de browser verbinden.

De services blijven draaien als de terminal sluit. Het startscript toont het huidige HTTPS-adres voor de Quest en opent Studio in de standaardbrowser wanneer het een nieuwe Studio-service start vanuit de desktop. Als de laptop van IP-adres verandert, start de services opnieuw zodat de portal een passend certificaat kan kiezen. Poorten van eerder handmatig gestarte processen moeten vrij zijn voordat de scripts de services kunnen starten.

Voor de prototypeserver op de voorgrond:

```sh
bash software/run_prototype.sh
```

This requires Python 3.11 or newer. It generates local HTTPS certificates in `certs/` for WebXR and launches:
1. **Main Server (HTTP):** `http://<laptop-ip>:8000`
2. **Main Server (HTTPS for Meta Quest 2 WebXR):** `https://<laptop-ip>:8443`
3. **Camera Simulator** (when no camera is configured): `http://<laptop-ip>:8081/stream` (pushing live frames to the main server)

To run the camera simulator on another laptop/device over WiFi and stream to the main server:

```sh
software/.venv/bin/python software/camera_sim/simulator.py --push ws://<MAIN_SERVER_IP>:8000/ws/camera
```

### VR-besturing oefenen met Bittle Studio

1. Start vanuit de reporoot met `./software/start_vr.sh --sim`. Draait de portal al in seriële modus, voer dan eerst `./software/stop_vr.sh` uit.
2. Laat [Bittle Studio](http://127.0.0.1:8765/) zichtbaar op de laptop. Het Studio-tabblad levert het **Perspective**-beeld; de portal wacht op frames als het tabblad gesloten is of de browser het renderen pauzeert.
3. Open op de Quest het HTTPS-adres dat het startscript toont en kies **Enter VR**. De thumbstick en controllerknoppen sturen de virtuele hond. De portal toont dezelfde scène en camerahoek als Studio, ook als je in Studio draait of zoomt. Zorg dat de hoofdrobot vrij kan bewegen als je hem door de scène wilt laten lopen.

Klik in de Studio-werkbalk op **Dog POV** om in de portal door de ogen van de virtuele hond te kijken. Klik opnieuw om terug te keren naar **Perspective**. De knop is beschikbaar wanneer de hoofdrobot een `head-link` heeft; de weergave op de laptop blijft vrij draaibaar.

Voor handmatig starten in twee terminals: gebruik `bash software/run_prototype.sh --sim` voor de portal en `../bittle_studio/.venv/bin/python software/studio_viewport.py ../bittle_studio` voor Studio. Gebruik het pad van je Studio-checkout als die ergens anders staat.

### Besturen met een gsm

Open op de gsm via hetzelfde netwerk het HTTPS-adres van de portal (of `http://<laptop-ip>:8000/` als het lokale certificaat niet vertrouwd is; WebXR is alleen nodig voor de Quest). Kies **Control on phone**: de pagina vraagt automatisch landscape fullscreen aan (met bescherming tegen iOS long-press selectie).

- **SVG-joystick:** sleep om te rijden en laat los om te stoppen (`x: 0, y: 0`).
- **Spuitknop (hold-to-spray):** houd ingedrukt om de MOSFET-pomp op GPIO 10 (`TX` op Grove `RX TX 5V GND`) te activeren; loslaten zet de pomp meteen uit. De waterboog toont het resterende niveau (30 s simulatie).
- **Emotes & Stop:** knoppen voor zitten/staan (`toggle_sit`), pootje (`khi`) en **Stop** (noodstop: stopt beweging en pomp).

- **Virtuele hond:** start met `./software/start_vr.sh --sim`. Het Studio-tabblad levert het beeld (**Perspective** of **Dog POV**).
- **Echte hond:** start met `./software/start_vr.sh` en verbind de Bittle via **Bluetooth / USB serial** in Studio. Laat het Studio-tabblad open. Het beeld komt van de ingestelde camera.

Gebruik `./software/stop_vr.sh` voordat je van modus wisselt. De gsm toont afzonderlijk of de hond en het beeld beschikbaar zijn.

### Fysieke Bittle bedienen via de seriële verbinding van Studio

Voeg lokaal onderaan `app/web/index.html` van Bittle Studio, vóór `</body>`, deze regel toe:

```html
<script defer src="http://127.0.0.1:8000/static/studio-serial.js"></script>
```

Start de prototypeserver met `BITTLE_STUDIO_SERIAL=1 bash software/run_prototype.sh`. Herlaad Bittle Studio op dezelfde laptop, verbind via **Bluetooth / USB serial** en laat het Studio-tabblad open. De VR-portal gebruikt dezelfde thumbstick- en knopmapping voor de fysieke Bittle. Studio toont de opdrachten in de seriële monitor.

### BiBoard MLX90614 (Bluetooth) & MOSFET-pomp

Voor gelijktijdige warmtetelemetrie en pompbesturing over Bluetooth / USB Serial via OpenCatEsp32 zijn twee headers voorzien in [`firmware/biboard_mlx90614/`](firmware/biboard_mlx90614/README.md):

- `mlx90614_bittle.h`: leest de MLX90614 op 5 Hz uit met `cameraLockI2c`/`imuLockI2c` I2C-vergrendeling en 100 kHz SMBus, en stuurt `TEMP:obj=...,amb=...` naar `studio-serial.js`.
- `pump_mosfet.h`: stuurt de MOSFET-waterpomp op **GPIO 10** (`TX` op Grove `RX TX 5V GND`) aan (`W10 1~`/`W10 0~`) met een harde 5 s veiligheidstimeout (`MAX_SPRAY_MS = 5000`).

---

## Heat sensor on the dog (BiBoard) -> dashboard over WiFi

[`firmware/bittle_heat_sensor/`](firmware/bittle_heat_sensor/bittle_heat_sensor.ino) reads the DFRobot MLX90614 (I2C 0x5A) on the BiBoard V1 and POSTs the readings to `POST /api/sensor` on the server. The dashboard (and VR) then shows the real temperature and fire meter, and the header badge says **Heat sensor: LIVE (MLX90614)**. A real sensor overrides the simulator's fake values automatically.

> **Warning:** this test sketch replaces the OpenCat firmware on the BiBoard. The dog will not walk until you flash OpenCat again (Petoi Desktop App, or the OpenCatEsp32 fork).

1. Plug the sensor into a **Grove I2C** port of the BiBoard (the I2C bus is GPIO21 SDA / GPIO22 SCL).
2. `cp software/firmware/bittle_heat_sensor/secrets.example.h software/firmware/bittle_heat_sensor/secrets.h` and fill in the WiFi name, password and the laptop IP (`hostname -I`). The dog needs a **2.4 GHz** network (on an iPhone hotspot: enable "Maximize Compatibility"). `secrets.h` is ignored by Git.
3. Compile and upload (the port is usually `/dev/ttyACM0` or `/dev/ttyUSB0`; check with `arduino-cli board list`):

```sh
arduino-cli compile -u -p /dev/ttyACM0 --fqbn esp32:esp32:esp32 software/firmware/bittle_heat_sensor
arduino-cli monitor -p /dev/ttyACM0 -c baudrate=115200
```

The serial monitor lists the I2C devices it finds (the MLX90614 shows up as `0x5A`), the dog's IP address and the server's HTTP status for every few readings.

---

## Tests

### `tests/mlx90614_test`

Reads the DFRobot MLX90614 heat sensor over I2C (address 0x5A) and prints the ambient and object temperature every 500 ms. Tested on an Arduino UNO R4 Minima with a Grove Base Shield; the sensor goes in an I2C port.

```sh
arduino-cli core install arduino:renesas_uno
arduino-cli compile -u -p /dev/ttyACM0 --fqbn arduino:renesas_uno:minima software/tests/mlx90614_test
arduino-cli monitor -p /dev/ttyACM0 -c baudrate=115200
```

On Linux, uploading first needs USB permissions: run `post_install.sh` from the `renesas_uno` core folder once with `sudo`.
