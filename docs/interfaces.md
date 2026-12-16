# Interfaces

De afspraken over hoe de onderdelen met elkaar praten. Het UI-team en het Software-team schrijven hun code apart (vaak met AI), dus dit bestand is de enige bron van waarheid. Wijzig eerst dit bestand, en pas daarna de code aan beide kanten.

**Getest met het bestaande prototype:** besturing op Meta Quest 3 en gsm met de Marshall SVG-interface, camerabeeld via de XIAO ESP32-S3 Sense, MLX90614-telemetrie via WiFi of Bluetooth/Studio en MOSFET-pompbesturing op de BiBoard V1 (G1/GPIO 10). De test van het volledige gebruik staat gepland voor 2026-12-16. De wijzigingen hieronder wachten nog op implementatie en een praktijktest.

### Nog aan te passen in de code

Dit bestand beschrijft de afspraak. Op deze punten loopt de code (`software/server/`) nog achter:

- **Turbo** (beslissing #39): `drive` heeft geen `turbo` meer en de grip doet niets meer. De code stuurt en verwerkt nog `turbo` (`ktrF`, `ktrL`, `ktrR`).
- **Blusroutine** (beslissing #38): `extinguish` vervalt, net als de toestanden `searching`, `positioning` en `failed`. De code heeft nog de knop "Start Extinguish" en `simulate_extinguish_routine()`.
- **Branddetectie** (beslissingen #42 en #50): vervang de meter met `level` door ‘brand’, ‘geen brand’ of ‘geen meting’, op basis van `source` en `detected`.

## Overzicht

| Verbinding | Protocol | Adres |
|---|---|---|
| Browser/VR naar server | HTTPS (webapp) + WSS (berichten) | `https://<laptop-ip>:8443/` en `wss://<laptop-ip>:8443/ws` |
| Browser naar camerabeeld | MJPEG via de server | `https://<laptop-ip>:8443/stream` |
| Server naar BiBoard | WebSocket (OpenCat-firmware) | `ws://<BIBOARD_IP>:81` (of seriële fallback `/dev/ttyACM0`) |
| Server naar Bittle Studio (optioneel) | Lokale HTTP-API (OpenCat-commando's) | `http://127.0.0.1:8765/api/skill` |
| Server naar de seriële verbinding van Bittle Studio (optioneel) | Lokale WebSocket (OpenCat-commando's) | `ws://127.0.0.1:8000/ws/studio-serial` |
| BiBoard naar server | HTTP POST (warmtetelemetrie) | `http://<laptop-ip>:8000/api/sensor` (4 Hz) |
| Server naar XIAO | HTTP (MJPEG) | `http://<CAMERA_IP>:81/stream` |
| Camerasimulator naar server | WebSocket (JPEG en gesimuleerde warmtedata) | `ws://<laptop-ip>:8000/ws/camera` |

De IP-adressen kunnen worden ingesteld via omgevingsvariabelen of `.env` (nooit committen):

```
BIBOARD_IP='<biboard-ip>'
BIBOARD_SERIAL_PORT=/dev/ttyACM0
CAMERA_IP='<camera-ip>'
```
*Opmerking:* Indien `BIBOARD_IP` niet vooraf is ingesteld, ontdekt de server het IP-adres van de hond automatisch via inkomende telemetrie op `POST /api/sensor`!

De XIAO levert JPEG-frames als `multipart/x-mixed-replace` met `Content-Type: image/jpeg` en `Content-Length` per deel. De server opent één verbinding naar de camera en verdeelt de beelden onder de kijkers. De MLX90614 stuurt zijn eigen metingen via het BiBoard.

`CAMERA_STREAM_URL` heeft voorrang op `CAMERA_IP`. Voor een simulator in pull-modus gebruik je `CAMERA_STREAM_URL='http://<sim-ip>:8081/stream'` en desgewenst `CAMERA_SENSOR_URL='http://<sim-ip>:8081/sensor'`. Bij een ingestelde camera start `run_prototype.sh` geen lokale simulator.

## Browser en server (WSS, JSON)

Elk bericht is één JSON-object met een veld `type`.

### Van app naar server

| `type` | Velden | Betekenis |
|---|---|---|
| `drive` | `x`, `y`: getal van -1 tot 1 | Joystickstand. `y` > 0 is vooruit, `x` > 0 is rechts. `0, 0` is stilstaan. Herhaal de joystickstand tijdens het rijden maximaal 10 keer per seconde. Na 500 ms zonder nieuw rijbericht van de actieve bestuurder stuurt de server een stopcommando. Er is geen turbo: de robot loopt of staat stil (beslissing #39). |
| `spray` | `active`: bool | Hold-to-spray pompbesturing op G1/GPIO 10 (`W10 1~`/`W10 0~`). `active: true` zet de pomp aan (max. 5 s veiligheidstimeout, laat de watertank leeglopen); `active: false` zet de pomp meteen uit. Dit is de enige manier om te blussen: er is geen automatische blusroutine (beslissing #38). |
| `stop` | — | Noodstop. De server stopt de robot, zet de pomp meteen uit (`W10 0~`) en breekt elke actieve spuitactie af, ook bij verbreking van de actieve besturingsverbinding. Een enkel `kbalance`-commando krijgt voorrang op een actieve WebSocket-taak op het BiBoard. |
| `action` | `command`: string (bijv. `ksit`, `kup`, `khi`, `kbalance`, of `toggle_sit`) | Voert een van de genoemde commando’s uit. `toggle_sit` wisselt tussen zitten (`ksit`) en rechtstaan (`kup`). |
| `subscribe_frames` | `enabled` (bool, standaard `true`) | Optioneel. Vraagt de server om het camerabeeld ook als binaire JPEG-frames over deze WebSocket te sturen (voor de VR-textuur). Een client die dit niet stuurt, krijgt alleen JSON. |

### Van server naar app

| `type` | Velden | Betekenis |
|---|---|---|
| `status` | `battery` (V), `water` (0–100 %), `connected` (`{ "biboard": bool, "camera": bool, "robot": bool }`), `control_target` (`studio` of `bittle`); optioneel `fps` (beelden per seconde van de camera), `gait` en `gait_name` (huidige gang, zoals bij `robot_gait`) | Meteen bij verbinding en elke seconde. `robot` geeft aan of het gekozen besturingsdoel bereikbaar is; `biboard` blijft de status van de fysieke verbinding. |
| `fire` | `detected` (bool), `level` (0–100), `temperature` (°C), `ambient` (°C), `source` (optioneel: `sensor`, `sim` of `none`) | Brandtelemetrie, minstens 2 keer per seconde. Bij `source: sensor` (MLX90614) of `source: sim` (camerasimulator) toont de app ‘brand’ als `detected` waar is en ‘geen brand’ als het onwaar is. Vóór het eerste bericht, bij `source: none` of als `source` ontbreekt, toont de app ‘geen meting’. De server gebruikt `none` als geen van beide bronnen in de afgelopen 3 s een meting heeft aangeleverd. De laatste meetwaarden kunnen dan nog in het bericht staan. |
| `extinguish_state` | `state`: `spraying`, `done`, `empty` | Voortgang van een spuitactie: `spraying` bij het begin (hier kan de app een geluidje of visuele feedback geven), `done` als de pomp stopt, `empty` als de tank op 0 % staat. |
| `fire_out` | — | Het vuur is uit: de app speelt het blafgeluid en toont een melding. Wanneer de server dit stuurt, is nog te beslissen (er is geen blusroutine meer). |
| `robot_gait` | `gait` (code zoals `kwkF`, `kbalance`), `name` (leesbare naam) | Huidige gang van de robot naar aanleiding van joystick of knoppen. |

Voorbeelden:

```json
{ "type": "drive", "x": 0.4, "y": 0.8 }
{ "type": "spray", "active": true }
{ "type": "status", "battery": 7.4, "water": 60, "connected": { "biboard": true, "camera": true } }
{ "type": "fire", "detected": true, "level": 72, "temperature": 48.6, "ambient": 23.4, "source": "sensor" }
```

Binaire berichten op `/ws` zijn altijd JPEG-frames en komen alleen na `subscribe_frames`. Al het andere is JSON.

De gsm toont de videostatus apart en gebruikt de Marshall SVG-elementen uit `ui-ux/marshall-ui-svg/` (landscape fullscreen, iOS long-press bescherming). De interactieve SVG-joystick volgt `connected.robot`: tijdens het slepen stuurt hij `drive` en bij loslaten `drive` met `x: 0, y: 0`. De spuitknop stuurt `spray` met `active: true` zolang hij ingedrukt blijft en `active: false` bij loslaten. Emote-knoppen sturen `toggle_sit` en `khi`, en de knop **Stop** stuurt `stop`.

## Meta Quest VR-besturing & Knoppenmapping

In de WebXR-omgeving (`https://<laptop-ip>:8443`):

| Controller / Input | Actie | Gang / Commando |
|---|---|---|
| **Thumbstick Y >= 0.25** | Vooruit lopen | `kwkF` |
| **Thumbstick Y >= 0.25 + X > 0.35** | Rechts afbuigen voorwaarts | `kwkR` |
| **Thumbstick Y >= 0.25 + X < -0.35** | Links afbuigen voorwaarts | `kwkL` |
| **Thumbstick Y <= -0.25** | Achteruit stappen | `kbk` (`kbkR`, `kbkL`) |
| **Thumbstick \|Y\| < 0.25 & \|X\| > 0.30** | Ter plaatse draaien | `kwkR` / `kwkL` |
| **Deadzone (straal < 0.18)** | Stilstaan in balans | `kbalance` |
| **A-knop** | Zitten / Opstaan wisselen | `toggle_sit` (`ksit` / `kup`) |
| **B-knop** | Begroeten (pootje zwaaien) | `khi` |
| **LT (Left Trigger) ingedrukt** | Vizier vergrendelen / spuitklaar maken | Lokaal HUD-vizier |
| **LT + RT (Right Trigger) ingedrukt** | Water spuiten (hold-to-spray) | `spray` (`active: true` / `false`) |
| **X-knop** | Begroeten (pootje zwaaien) | `khi` |
| **Y-knop** | Noodstop (beweging en pomp uit) | `stop` |

## Prototype-server (`software/server/main.py`)

- **Poorten:** HTTP op `8000` (browser, camera- en sensoringest) en HTTPS op `8443` (Meta Quest 3, WebXR). Beide delen dezelfde toestand.
- **Auto-Discovery:** Wanneer het BiBoard telemetrie post naar `/api/sensor`, detecteert de server het client-IP (`request.client.host`) en koppelt automatisch de achtergrond WebSocket `ws://<DOG_IP>:81`.
- **Endpoints van de server:**

| Endpoint | Richting | Inhoud |
|---|---|---|
| `GET /frame.jpg` | server naar browser | Het laatste camerabeeld als één JPEG (voor de WebGL-textuur). |
| `GET /assets/ui/...` | server naar browser | Statische Marshall SVG-assets uit `ui-ux/marshall-ui-svg/`. |
| `POST /api/camera/frame` | camera of lokaal Studio-tabblad naar server | Body: één ruwe JPEG. Antwoord: `{ "ok": true, "seq": <volgnummer> }`, of `400` bij een lege body. In Studio-simulatiemodus worden alleen frames van het lokale Studio-tabblad geaccepteerd. |
| `WS /ws/camera` | camera naar server | Binaire berichten zijn JPEG-frames. Tekstberichten zijn JSON: `{ "type": "sensor", "temperature": <°C>, "ambient": <°C> }`. Gebruikt door de camerasimulator. |
| `POST /api/sensor` | sensor/BiBoard naar server | Zie \"Warmtesensor naar server\" hieronder. |

## Server en BiBoard

- De server gebruikt de bestaande Petoi-commando's over de WebSocket van de OpenCat-firmware (poort 81).
- Formaat: `{"type": "command", "taskId": "...", "commands": ["<gait>"]}` met fallback naar platte tekst strings.
- Joystick naar gang: de server zet `drive` om via `software/server/bittle_driver.py`. Commando's worden enkel verzonden wanneer de gang daadwerkelijk verandert om bus- en WiFi-congestie te voorkomen.

## Server en Bittle Studio

- Met `BITTLE_STUDIO=1` bestuurt de server uitsluitend de hoofdrobot in de lokale Bittle Studio. Dit schakelt de WebSocket- en seriële verbinding met het BiBoard en automatische IP-detectie uit. Sensor- en cameragegevens blijven beschikbaar.
- De server stuurt hetzelfde OpenCat-commando via `POST /api/skill` met body `{ "command": "kwkF" }`. Bittle Studio bevestigt de opdracht met `simulated: true`. Bij beweging hervat de server de fysicasimulatie via `POST /api/command` met body `{ "action": "run", "value": true }`.
- Loslaten, stoppen, verlies van de actieve verbinding en de rijtimeout gebruiken ook in Studio het bestaande balanscommando `kbalance`.
- In simulatiemodus stuurt het open Studio-tabblad JPEG-frames naar de lokale portal (`POST http://127.0.0.1:8000/api/camera/frame`). De bron is standaard **Perspective**. Met **Dog POV** in de Studio-werkbalk schakelt de portal over op een camera die meedraait met de kop van de hoofdrobot (`head-link`); de Studio-werkweergave blijft op **Perspective**. De portal toont het gekozen beeld via dezelfde video-endpoints als de echte camera. De XIAO en camerasimulator kunnen in deze modus nog warmtegegevens leveren, maar hun videobeeld wordt niet gebruikt.

### Fysieke Bittle aansturen via Studio

- Met `BITTLE_STUDIO_SERIAL=1` biedt de server `/ws/studio-serial` aan. Alleen een lokaal Studio-tabblad (`http://127.0.0.1:8765` of `http://localhost:8765`) kan deze WebSocket openen. Er is één actieve Studio-verbinding tegelijk.
- Studio opent de WebSocket wanneer het een echte seriële verbinding heeft en stuurt de ontvangen OpenCat-commandogroepen naar dezelfde poort als zijn eigen console. Het berichtformaat is hetzelfde als voor de BiBoard-WebSocket. De server verwerkt de besturing pas wanneer Studio is verbonden.
- Deze modus gebruikt uitsluitend de seriële verbinding van Studio. `BITTLE_STUDIO=1`, automatische IP-detectie en directe BiBoard-aansturing zijn in deze modus uitgeschakeld.
- De rijtimeout en noodstop sturen `kbalance` via Studio. Bij verlies van de WebSocket vraagt Studio de balanshouding aan zolang de seriële poort beschikbaar is. Een weggevallen Bluetooth-link kan geen stopcommando ontvangen.
- **Pompcommando's via `/ws/studio-serial`:** de server stuurt `{ "type": "pump", "pin": 10, "on": true|false }`, waarop `studio-serial.js` `W10 1~` of `W10 0~` naar het BiBoard schrijft (en automatisch `W10 0~` bij verbreken van de WebSocket).
- **Warmtetelemetrie via `/ws/studio-serial`:** het BiBoard stuurt over Bluetooth SPP / USB Serial elke 200 ms (5 Hz) `TEMP:obj=<C>,amb=<C>`; `studio-serial.js` vangt deze regels op en stuurt `{ "type": "sensor", "temperature": <°C>, "ambient": <°C> }` naar de server.

## Server en Warmtesensor (MLX90614)

De MLX90614 zit in de nek van Marshall (op de plaats van een halsband) en hangt aan een Grove-poort van het BiBoard V1 via I2C (SDA = GPIO 21, SCL = GPIO 22). Hij meet alleen een temperatuur, geen beeld.

- **Bus-synchronisatie:** De ESP32 IMU-taak (`taskIMU` op Core 0) en de sensor-loop delen dezelfde I2C-bus via `i2cBusMutex` (WiFi-sketch) of OpenCat's `cameraLockI2c` / `imuLockI2c` lock (`software/firmware/biboard_mlx90614/mlx90614_bittle.h`).
- **Klok:** Tijdens de MLX90614 SMBus-uitlezing schakelt de firmware naar **100 kHz**, en keert daarna terug naar **400 kHz** voor de gyro.
- **Telemetrie (WiFi-pad):** Het BiBoard stuurt metingen via HTTP-`POST` naar `http://<laptop-ip>:8000/api/sensor` (elke 250 ms = 4 Hz) met body `{ "temperature": 48.6, "ambient": 23.4 }`. Antwoord: `{ "ok": true, "level": 72 }`.
- **Telemetrie (Bluetooth/Serial-pad via Studio):** `mlx90614_bittle.h` schrijft elke 200 ms (5 Hz) `TEMP:obj=<C>,amb=<C>` over `SerialBT`/`Serial`, wat `studio-serial.js` doorstuurt over `/ws/studio-serial`.
- **Branddetectie (ja/nee):** De server berekent `level = min(100, round((delta / 35.0) * 100))` waarbij `delta = max(0, temperature - ambient)`. Vanaf level 45 wordt `fire_detected = true`. De app toont dit ja/nee-resultaat bij een geldige bron (beslissingen #42 en #50). De drempel van 45 is voorlopig en wordt vastgelegd na tests met een theelichtje.

## Pomp (MOSFET op BiBoard)

- **Pin:** Grove-poort **G1** van het BiBoard; in de firmware **GPIO 10** (`UART_TX2`, de `TX`-pin op de Grove `RX TX 5V GND`-poort van BiBoard V1), aangestuurd via `W10 1~` (aan) en `W10 0~` (uit).
- **Schakeling:** Adafruit STEMMA MOSFET + Diode Driver (flyback-diode ingebouwd). De firmware stuurt de pomp (CONJOIN CJWP08-AB03A11) met PWM om de spanning te verlagen.
- **Veiligheidstimeout:** `software/firmware/biboard_mlx90614/pump_mosfet.h` forceert een harde firmware-cutoff na **5 seconden** (`MAX_SPRAY_MS = 5000`), ook als de verbinding wegvalt. De server hanteert eveneens een 5 s limiet en zet de pomp meteen uit bij `stop` of verbindingsverlies.
- **Waterniveau:** er komt geen waterniveausensor (beslissing #46). De server laat `water` tijdens het spuiten lineair leeglopen op basis van de leeglooptijd van de tank (20 ml). Die tijd wordt nog gemeten; tot dan is het **30 seconden** (`TANK_EMPTY_SECONDS = 30.0`).
