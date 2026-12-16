# AGENTS.md: projectcontext voor AI-assistenten

Dit bestand geeft AI-tools (Claude Code, Antigravity, ...) en mensen de context van het project. Lees het volledig voor je code schrijft. Het meeste werk in deze repo gebeurt via vibe coding, dus volg de afspraken en interfaces hieronder strikt: verzin geen eigen protocol, pinnen of berichtformaten.

## Het project in het kort

Uitbreiding voor de **Petoi Bittle X** (vierpotige robothond, controller **BiBoard V1**), gemaakt voor het practicum Technology-Driven Design (Productontwikkeling, Universiteit Antwerpen, 2026-2027).

Thema: **Paw Patrol**. Bittle wordt **Marshall**, de brandweerpup. Het is een spelrobot voor kinderen, zodat ze vertrouwd raken met robots. Marshall zoekt een brand en blust die met water uit een tankje op zijn rug. Het water komt uit een spuitmond (een naald) in zijn neus.

### Gedrag

Alles gebeurt manueel: het kind bestuurt Marshall zelf. Er is geen automatische blusroutine en geen aim assist (beslissing #38).

1. **Besturen en de brand zoeken.** Het kind bestuurt Marshall op twee manieren: met een joystick op een **gsm**, of met de controllers van een **Meta Quest 3**. Het ziet live wat de camera op zijn kop ziet. De joystick kent alleen lopen en stilstaan (met sturen en achteruit), geen turbo.
2. **Blussen.** Het kind richt Marshalls neus op de vlam en houdt de spuitknop ingedrukt (hold-to-spray). Zolang de knop ingedrukt is, spuit de pomp, met een veiligheidstimeout van 5 s.
3. **Feedback** in de app: blafgeluid en melding als het vuur uit is, waterniveau en batterij. Bij het begin van het spuiten kan er een geluidje of visuele feedback komen (nog te beslissen).
4. **Branddetectie** in de app: ‘brand’ of ‘geen brand’ op basis van de warmtesensor in Marshalls nek. Als er geen actuele meting is, toont de app ‘geen meting’ (beslissing #50). Er is geen warmtebeeld over de video.

Cyclus: patrouilleren, brand vinden, richten, spuiten, verder patrouilleren.

Demo: een **echt theelichtje** in een niet-brandbare schaal, met een volwassene erbij.

## Systeemopbouw

```
BiBoard V1 (Bittle X) ──WiFi, WebSocket :81──┐
  pomp (MOSFET op G1),                       │
  MLX90614-warmtesensor (I2C, in de nek)     │
                                             ├── Server op laptop ──HTTPS + WSS──┬── gsm-browser
XIAO ESP32-S3 Sense ──WiFi, MJPEG────────────┘   Python, FastAPI                 └── Quest 3-browser (WebXR)
  camera op de kop
```

- **De server is de enige die met de robot en de camera praat.** De browsers praten alleen met de server. Reden: de Quest-browser en Safari op iOS ondersteunen geen Web Bluetooth, WebXR vereist HTTPS (de ESP32's spreken enkel `http`/`ws`), en een ESP32-camera kan maar 1 à 2 kijkers aan.
- **BiBoard: het "doen" en het "voelen".** Lopen, de pomp en de warmtesensor. Aangestuurd met Petoi-commando's over de WiFi WebSocket die al in de OpenCat-firmware zit (`src/webServer.h` in de firmware-fork). Het BiBoard stuurt de metingen van de warmtesensor naar de server. Er is geen waterniveausensor: de server rekent het waterniveau uit met de leeglooptijd van de tank.
- **XIAO: het "zien".** Hij streamt alleen beeld rechtstreeks naar de server, en deelt alleen voeding met het BiBoard. Er is geen dataverbinding tussen XIAO en BiBoard. Alles wordt gevoed vanuit de batterij van de Petoi; er is geen aparte 5V-voeding.
- **Netwerk:** een gsm-hotspot (eduroam laat toestellen niet onderling praten).

Berichtformaten en poorten staan in [`docs/interfaces.md`](docs/interfaces.md). Pas je daar iets aan, doe dat dan eerst in dat bestand en daarna pas in de code.

## Technologie

| Onderdeel | Keuze |
|---|---|
| Server | Python, FastAPI + uvicorn, `websockets`, numpy, OpenCV; draait in Docker |
| Webapp | Vite + React + TypeScript; React Three Fiber + `@react-three/xr` voor VR; `nipplejs` voor de joystick; Tailwind CSS |
| BiBoard-firmware | Fork van OpenCat ESP32: [UA-ProductDevelopment-TDD/OpenCatEsp32-Quadruped-Robot](https://github.com/UA-ProductDevelopment-TDD/OpenCatEsp32-Quadruped-Robot) (Arduino IDE) |
| XIAO-firmware | Arduino (esp32-camera) |
| HTTPS lokaal | `mkcert`-certificaat met het LAN-IP van de laptop |

Achtergrond en redenen: [`docs/beslissingen.md`](docs/beslissingen.md). Onderdelen: [`docs/componenten.md`](docs/componenten.md).

> **Huidige prototype-stack:** het werkende prototype draait rechtstreeks via FastAPI (`software/server/main.py`, zonder Docker) en serveert `software/server/static/` (vanilla JS, Three.js en de SVG-assets uit `ui-ux/marshall-ui-svg/`).

## Teams en mappen

| Team | Map | Leden | Verantwoordelijkheid |
|---|---|---|---|
| Hardware | `hardware/` | Kauãn Steurs, Noah Ghoos | Helm, rugzak met watertank, spuitmond en slang, camerahouder, gewicht en zwaartepunt, waterdichtheid (3D-print) |
| Software / Elektronica | `software/` | Manu Fortems, Lukas Klink | Server, firmware (BiBoard en XIAO), camera en warmtesensor, pomp, voeding |
| UI/UX | `ui-ux/` | Cas De Ryck, Tijs Gebruers | Webapp voor gsm en VR: livebeeld, joystick, spuitknop, feedback, Paw Patrol-look voor kinderen |

"Software" en "Elektronica" zijn **hetzelfde team**; beide namen worden door elkaar gebruikt. Elke map heeft een eigen `AGENTS.md` met teamspecifieke context.

## Herbruikbare repo's van de cursus

Alle in de org [UA-ProductDevelopment-TDD](https://github.com/UA-ProductDevelopment-TDD):

- **Bittle_Studio**: Python-simulator (PyBullet) en Bluetooth-console. Gebruik het om bewegingen te testen voor de echte robot. Exporteert naar `PetoiRobot`-scripts.
- **Bittle_URDF**: simulatiemodel van de Bittle X, om gewicht en zwaartepunt te testen.
- **OpenCatEsp32-Quadruped-Robot**: de firmware van het BiBoard. Bevat de WiFi WebSocket-server (poort 81) en de commando's `W` (pin schrijven) en `R` (pin lezen).
- **2025_Groep_2 (RobotDawg)**: lijkt sterk op dit project. Web-HUD met joystick en een MJPEG-stream van een XIAO ESP32-S3. Goed vertrekpunt voor de stream en de joystick.
- **Bittle_AI_voice**: Node-app met Petoi-commandobibliotheek, batterij-uitlezing (`P`-commando) en blafgeluiden.

## Afspraken

- **Taal:** documentatie in het Nederlands; code, variabelen en code-comments in het Engels.
- **Git:** werk nooit rechtstreeks op `main`. Branch per taak met de naam `<team>/<korte-beschrijving>`, daarna een pull request en een review. Zie [`CONTRIBUTING.md`](CONTRIBUTING.md).
- **De repo is publiek.** Commit nooit wachtwoorden, wifi-gegevens, IP-adressen of certificaten. Die staan in `.env` en `certs/`, en beide zijn genegeerd door Git.
- **De context-PDF (`TDD Presentatie Thema Template.pdf`) mag nooit in de repo.** Hij staat lokaal in `.git/info/exclude`.
- **Beslissingen:** leg elke nieuwe keuze vast in `docs/beslissingen.md`, met de reden erbij. Een AI moet een vastgelegde beslissing niet opnieuw in vraag stellen zonder dat te melden.
- **Open vragen:** staat iets op "nog te beslissen", vul het dan niet zelf in. Vraag het aan de gebruiker.
- **Veiligheid:** water en elektronica zitten dicht bij elkaar en de demo gebruikt een open vlam bij kinderen. Schakel de pomp altijd met een timeout uit, zodat hij nooit blijft lopen.

## Status (december 2026)

- **Prototypeserver:** [`software/server/main.py`](software/server/main.py) draait met HTTP (`:8000`) en HTTPS/WSS (`:8443`), plus start-/stopscripts (`software/start_vr.sh`, `software/stop_vr.sh`, `software/run_prototype.sh`).
- **Livebeeld:** werkt via de **Seeed XIAO ESP32-S3 Sense** (`software/firmware/xiao_camera/`), via de Bittle Studio-viewport (**Perspective** en **Dog POV** in simulatiemodus), of via de lokale camerasimulator (`software/camera_sim/simulator.py`).
- **Robotbesturing:** Bittle X wordt aangestuurd via Bittle Studio (PyBullet-simulatie met `--sim` of fysieke Bittle via Bluetooth/USB serial) of direct via de BiBoard WiFi WebSocket (`:81`).
- **Hardware:** alle onderdelen zijn aanwezig (zie [`docs/componenten.md`](docs/componenten.md)). Tank (20 ml) geprint, spuitnaald in de neus vastgelijmd, elektronica waterdicht verlijmd. Op 2026-12-16 volgt een test van het volledige gebruik.
- **Warmtesensor:** de **DFRobot MLX90614** zit in de nek en hangt aan een Grove I2C-poort van het BiBoard V1 (`GPIO 21/22`) met I2C-busvergrendeling (`cameraLockI2c`/`imuLockI2c`) en 100 kHz SMBus. Telemetrie werkt zowel via Bluetooth/USB Serial (`TEMP:obj=...,amb=...` op 5 Hz naar Bittle Studio) als via WiFi HTTP `POST /api/sensor` (4 Hz).
- **Waterpomp:** CONJOIN CJWP08-AB03A11 via een Adafruit STEMMA MOSFET op Grove-poort **G1** (firmware: **GPIO 10**, `TX` op de Grove `RX TX 5V GND`-poort van BiBoard V1, `software/firmware/biboard_mlx90614/pump_mosfet.h` met PWM en een harde 5 s veiligheidstimeout), aangestuurd via `W10 1~`/`W10 0~`. Het waterniveau wordt berekend uit de leeglooptijd (voorlopig 30 s, nog te meten).
- **Gsm- en VR-interface:** geïntegreerd met Marshall SVG UI-assets (`ui-ux/marshall-ui-svg/`). Op de gsm: interactieve SVG-joystick, hold-to-spray spuitknop, emotes, landscape fullscreen en iOS long-press fix. In VR: compacte SVG-badgebalk, richtvizier, vuur- en waterbotmeter, en tweehandig spuiten (LT vergrendelen + RT spuiten).
- **Nog niet aanwezig in de repo:** definitieve 3D-print/CAD-bestanden in `hardware/`, Docker-setup en kalibratie op een echt theelichtje.
- **Code loopt achter op de docs:** de code heeft nog turbo, de automatische blusroutine (`extinguish`) en een branddetectiemeter met schaal. Zie "Nog aan te passen in de code" in [`docs/interfaces.md`](docs/interfaces.md).

### Nog te beslissen

- Wanneer de app "het vuur is uit" meldt (blafgeluid, `fire_out`), nu er geen automatische blusroutine meer is.
- Welk geluid of welke visuele feedback er in VR en op de gsm komt wanneer het kind begint te spuiten.
- De drempel voor "brand / geen brand", na tests met een theelichtje.
- De leeglooptijd van de tank (20 ml), na een test.
- Welke variant van de MLX90614 we hebben (BAA = 90°, DCC = 35°, DCI = 5° beeldhoek).
- Het exacte maximumgewicht dat de Bittle X stabiel kan dragen.
