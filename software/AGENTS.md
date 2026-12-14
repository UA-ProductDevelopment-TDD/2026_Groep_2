# AGENTS.md: team Software / Elektronica

Lees eerst de [`AGENTS.md`](../AGENTS.md) in de root voor het volledige project. "Software" en "Elektronica" zijn hetzelfde team.

**Team:** Manu Fortems, Lukas Klink.

## Taken

- **Server** (Python, FastAPI, in Docker): de enige verbinding met de robot en de camera. Hij zet app-berichten om naar Petoi-commando's, verdeelt het camerabeeld en detecteert de brand.
- **BiBoard-firmware** (fork van [OpenCatEsp32](https://github.com/UA-ProductDevelopment-TDD/OpenCatEsp32-Quadruped-Robot)): pomp en waterniveau (gewone blusmodus zonder plas-pose).
- **XIAO ESP32-S3 Sense-firmware** (Arduino): MJPEG-stream en, als de sensor op de XIAO komt, de MLX90614 uitlezen via I2C.
- **Elektronica:** pomp via een MOSFET, buck-converter van 7,4 V naar 5 V, waterniveausensor, en alles afschermen tegen water.
- **Blusbeweging:** vlam vinden, voorwaarts richten met het waterbuisje langs de kop, spuiten (geen omdraaien of plas-pose meer).

## Interfaces

Alle berichtformaten en poorten staan in [`docs/interfaces.md`](../docs/interfaces.md). Het UI-team bouwt daarop. Wijzig eerst dat bestand en dan pas de code, en laat het UI-team weten wat er veranderd is.

## Hardwarefeiten

- **BiBoard V1** = ESP32. De OpenCat-firmware heeft al een WiFi WebSocket-server op **poort 81** (`src/webServer.h`, met WiFiManager).
- Firmwarecommando's die we gebruiken: loopcommando's (`kwkF`, `kbalance`, ...), `P` (batterijspanning), `W` (pin schrijven), `R` (pin lezen). `W` en `R` worden **binair** verstuurd, zoals in Petoi's `ardSerial.py`.
- **GPIO 34, 35, 36, 39** (de analoge Grove-poorten, `ANALOG1–4` in `src/OpenCat.h`) zijn **alleen ingangen**. Gebruik ze voor de waterniveausensor, niet voor de pomp.
- **Pomppin:** **GPIO 10** (`UART_TX2`, de `TX`-pin op de Grove `RX TX 5V GND`-poort) schakelt de MOSFET-pomp via `W10 1~`/`W10 0~` met een harde 5 s veiligheidstimeout in `firmware/biboard_mlx90614/pump_mosfet.h` (en in `server/main.py`).
- De XIAO deelt alleen 5V/GND met het BiBoard. Er is geen dataverbinding tussen beide.
- **Warmtesensor: DFRobot MLX90614** (beslissing #17), I2C-adres 0x5A op het BiBoard V1 (`GPIO 21/22`). Hij geeft één temperatuur (gemiddeld over zijn beeldhoek) en de omgevingstemperatuur. Geen positie in beeld, dus geen warmtebeeld.
- De MLX90614 werkt officieel op maximaal 100 kHz (SMBus). Controleer elke uitlezing met de PEC-checksum (`tests/mlx90614_test/` en `firmware/biboard_mlx90614/mlx90614_bittle.h`), en vergrendel de I2C-bus (`cameraLockI2c`/`imuLockI2c`) zodat `taskIMU` niet botst. Telemetrie loopt via Bluetooth/Serial (`TEMP:obj=...,amb=...` op 5 Hz naar Bittle Studio) én via WiFi HTTP `POST /api/sensor` (4 Hz).
- De server zet `temperature - ambient` om in `level` (0–100) voor de branddetectiemeter (zie `docs/interfaces.md`).

## Server in Docker

- Gebruik `docker-compose.yml` met `ports: "443:443"`.
- `.env` bevat `BIBOARD_IP` en `CAMERA_IP` (vaste IP's in de router). Commit dit bestand nooit.
- `certs/` bevat het `mkcert`-certificaat met het LAN-IP van de laptop, gekoppeld als volume. Commit dit nooit.
- mDNS-namen (`*.local`) werken niet vanuit de container. Gebruik IP-adressen.
- De server serveert ook de gebouwde webapp (`vite build`), zodat alles via één HTTPS-adres loopt.

## Veiligheid

- De pomp krijgt altijd een **timeout**, zowel in de firmware als op de server.
- Een `stop`-bericht of een verbroken verbinding betekent: stilstaan en de pomp uit.

## Openstaande punten van het prototype (review PR #4)

Bewust nog niet opgelost. Pak ze op voor het prototype de basis van de eindversie wordt.

**Kalibratie:**

- De branddetectiemeter gebruikt voorlopige waarden: volle uitslag bij +35 °C, drempel `detected` bij `level` 45 (server en dashboard). Vastleggen na tests met een theelichtje.

**Kleinere punten:**

- Afwijkingen van de afspraken, vast te leggen in `docs/beslissingen.md` of recht te zetten: geen Docker, poorten 8000/8443 in plaats van 443, en een `openssl`-certificaat in plaats van `mkcert`.
- In de code en de docs staat "Meta Quest 2"; we hebben een Quest 3.
- Three.js komt van unpkg (CDN) en werkt dus niet op een netwerk zonder internet.
- Het testdashboard (`server/static/`) integreert inmiddels rechtstreeks de Marshall SVG-assets uit `ui-ux/marshall-ui-svg/` (via `/assets/ui`); een aparte Vite+React+TypeScript-build is nog niet opgezet.
- De losse camerasimulator kan een YouTube-video downloaden met `yt-dlp`. De prototypelauncher kiest standaard `synthetic`.
- De scripts zijn bash (`hostname -I`, `.venv/bin`) en werken niet zomaar op Windows.
- Na te kijken op de hardware: of de WebSocket van OpenCat op poort 81 ruwe tekstcommando's zoals `kwkF` aanvaardt, zoals `bittle_driver.py` ze nu verstuurt.

## Hergebruik

- **Bittle Studio:** de blus-pose ontwerpen en testen in de simulator; export naar `PetoiRobot`-scripts.
- **2025_Groep_2:** code voor de MJPEG-stream van een XIAO ESP32-S3.
- **Bittle_AI_voice:** de Petoi-commandobibliotheek en de batterij-uitlezing.
