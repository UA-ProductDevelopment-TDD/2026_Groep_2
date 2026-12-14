# Beslissingen

Elke belangrijke keuze, met de reden erbij. Nieuwe beslissingen komen onderaan. Wil je een beslissing terugdraaien, voeg dan een nieuwe regel toe in plaats van de oude te wissen.

| # | Datum | Beslissing | Reden |
|---|---|---|---|
| 1 | 2026-10-27 | Concept: Bittle wordt Marshall, de Paw Patrol-brandweerpup | Gekozen concept (concept 3) uit de themapresentatie |
| 2 | 2026-10-27 | Architectuur: robot en camera praten met een **server op een laptop**; gsm en Quest praten alleen met die server | De Quest-browser en iOS ondersteunen geen Web Bluetooth; WebXR vereist HTTPS, terwijl de ESP32's enkel `http`/`ws` spreken (mixed content); een ESP32-camera kan maar 1 à 2 kijkers aan |
| 3 | 2026-10-27 | De server verbindt met het BiBoard via **WiFi WebSocket (poort 81)**, niet via Bluetooth | Zit al in de OpenCat-firmware; werkt vanuit Docker; BLE en WiFi tegelijk op de ESP32 is krap |
| 4 | 2026-10-27 | Camera: **Seeed XIAO ESP32-S3 Sense** | Klein en licht (zwaartepunt), goede WiFi; groep 2 van 2025 kreeg hem al werkend |
| 5 | 2026-10-27 | De XIAO streamt **rechtstreeks naar de server** en deelt alleen 5V/GND met het BiBoard | Alle logica draait op de server; een dataverbinding is niet nodig |
| 6 | 2026-10-27 | Demo-brand: een **echt theelichtje** in plaats van een LED-vlam | Geeft warmte af, dus warmtedetectie werkt |
| 7 | 2026-10-27 | Branddetectie: **MLX90640-BAB (55°)** op de XIAO via I2C, gecombineerd met het camerabeeld | Vindt de vlam via de echte temperatuur. 32×24 pixels volstaat op korte afstand. De 55°-versie heeft per graad dubbel zoveel resolutie als de 110°-versie. Het camerabeeld voorkomt dat een hand voor een vlam wordt aangezien |
| 8 | 2026-10-27 | Geen schakelbare IR-camera (dag/nacht) | Nabij-IR meet geen warmte en reageert ook op lampen en zonlicht |
| 9 | 2026-10-27 | Server in **Python met FastAPI** | WebSockets en HTTPS zitten erin; OpenCV en numpy voor detectie; sluit aan bij Bittle Studio (Python) |
| 10 | 2026-10-27 | Server draait in **Docker** | Dezelfde omgeving op elke laptop. Mogelijk omdat alles via WiFi gaat, niet via Bluetooth of USB |
| 11 | 2026-10-27 | Webapp in **Vite + React + TypeScript**, VR met **React Three Fiber + `@react-three/xr`** | Eén app voor gsm en Quest. AI-tools schrijven React goed; TypeScript vangt fouten op |
| 12 | 2026-10-27 | Berichten tussen app en server: **JSON over WSS**, vastgelegd in `docs/interfaces.md` | Teams en hun AI-tools schrijven code die op elkaar aansluit |
| 13 | 2026-10-27 | Pomp en waterniveau op het **BiBoard**; camera en warmtesensor op de **XIAO** | Het BiBoard "doet" (de pomp loopt synchroon met de blus-pose), de XIAO "ziet" |
| 14 | 2026-10-27 | Eerst prototypen met **Grove-modules**; in de eindversie Grove alleen waar gewicht, ruimte en water het toelaten | Grove is snel en zonder solderen, maar groter en minder waterdicht |
| 15 | 2026-10-27 | Documentatie in het Nederlands; code en comments in het Engels | Het project is Nederlandstalig; Engelse code is de norm |
| 16 | 2026-10-27 | AI-context in `AGENTS.md` (root en per team); `CLAUDE.md` verwijst ernaar | Het team gebruikt Claude Code en Antigravity; één bron van waarheid |
| 17 | 2026-11-03 | Warmtesensor: **DFRobot MLX90614** in plaats van de MLX90640 (vervangt #7) | De sensor is al aanwezig en getest (werkt via I2C, adres 0x5A). Hij meet één temperatuur, wat volstaat voor een meter. De MLX90640 hoeft niet besteld te worden |
| 18 | 2026-11-03 | Geen warmtebeeld over de video; in de plaats een **branddetectiemeter** in de app die hoger staat naarmate de temperatuur hoger is | Eén temperatuurwaarde geeft geen beeld, maar wel een duidelijke meter. Voor kinderen is een meter eenvoudiger dan een warmtebeeld ("warm of koud" spelen) |
| 19 | 2026-11-09 | Meta Quest 2 VR-besturing & Thumbstick gang-mapping via `bittle_driver.py` | Intuïtieve kwadrant-sturing (vooruit, achteruit, links/rechts draaien, turbo draf met grip, en knoppen voor sit/stand/blushouding/zwaaien) conform de Bittle Studio catalogus (`catalog.js`). |
| 20 | 2026-11-09 | MLX90614 direct geïntegreerd in OpenCat-firmware met FreeRTOS `i2cBusMutex` & klokwisseling | Voorkomt dat de achtergrond-IMU-taak en de MLX90614 gelijktijdig de ESP32 I2C-bus benaderen (wat leidde tot `xQueueGenericSend queue.c:832` asserts). Schakelt tijdens MLX-lezen dynamisch naar 100 kHz SMBus en herstelt naar 400 kHz voor snelle gyro-sampling. |
| 21 | 2026-11-09 | Automatische IP-detectie van de hond via inkomende `POST /api/sensor` telemetrie | Zodra Marshall opstart en zijn warmtemeting naar de server stuurt, leest de server het client-IP uit en verbindt direct met `ws://<DOG_IP>:81` voor draadloze, kabelvrije besturing. |
| 22 | 2026-11-09 | Uitschakelen van Bluetooth (BLE en Classic SSP) in BiBoard OpenCat-firmware | Marshall wordt volledig via WiFi WebSocket bestuurd. Het deactiveren van dubbele Bluetooth-stacks spaart >80 KB RAM en voorkomt WiFi-radio interferentie en resets. |

| 23 | 2026-11-30 | Rijcommando verloopt na 500 ms zonder vernieuwing. De server stopt bij verlies van de actieve besturingsverbinding. | De robot stopt ook als het loslaatbericht verloren gaat. Een kijker die wegvalt onderbreekt de bestuurder niet. Het BiBoard geeft een enkel balanscommando voorrang op een actieve WebSocket-taak. |
| 24 | 2026-11-30 | De XIAO levert JPEG op VGA-resolutie (640 × 480) via HTTP MJPEG op poort 81. De prototypeserver haalt één stream op en geeft kijkers telkens het nieuwste beeld. | Sluit aan op de bestaande video-interface en het poortnummer van het Espressif-voorbeeld. VGA houdt de WiFi-belasting beperkt voor de eerste praktijktest. Warmtemetingen lopen via het BiBoard (beslissing #20). |
| 25 | 2026-11-30 | De prototypeserver stuurt OpenCat-commando's naar de lokale Bittle Studio wanneer `BITTLE_STUDIO=1`. | Dezelfde VR-besturing en rijtimeout werken met de PyBullet-simulatie. In deze modus stuurt de server uitsluitend de simulatie aan, ook als een BiBoard telemetrie instuurt. |
| 26 | 2026-11-30 | De prototypeserver kan via `BITTLE_STUDIO_SERIAL=1` OpenCat-commando's doorsturen naar de seriële verbinding van een lokaal Bittle Studio-tabblad. | Zo kan de VR-portal dezelfde fysieke robot bedienen wanneer Studio de Bluetooth-seriële verbinding al in gebruik heeft. |
| 27 | 2026-11-30 | De Fedora-laptop start de VR-portal en Bittle Studio als tijdelijke systemd-gebruikersservices. | Zo blijven de services draaien na het sluiten van de terminal en kan het stopscript uitsluitend de services van het project afsluiten. |
| 28 | 2026-12-02 | De VR-portal toont in Studio-simulatiemodus het live **Perspective**-canvas van Bittle Studio. | Dezelfde simulatie en camerahoek zijn zichtbaar op de laptop en in VR. De portal hergebruikt de bestaande JPEG-route, en de launcher voegt het capturescript toe zonder de Studio-checkout te wijzigen. |
| 29 | 2026-12-02 | **Dog POV** in de Studio-werkbalk schakelt de videobron van de portal om naar een camera op de virtuele kop. | Je kunt vanuit de hond kijken terwijl de laptop de scène van buitenaf blijft tonen. In VR verschijnt het camerabeeld op hetzelfde scherm, zodat de beweging van de hond alleen het videobeeld beïnvloedt. |
| 30 | 2026-12-02 | Gsm-besturing volgt de verbinding met het geselecteerde besturingsdoel; video heeft een aparte status. | Dezelfde rijpijlen werken met de Studio-simulatie en de echte Bittle. Bij een video-onderbreking kan de bestuurder nog sturen als hij de hond rechtstreeks ziet. |
| 31 | 2026-12-07 | Marshall SVG UI-assets (`ui-ux/marshall-ui-svg/`) direct geïntegreerd in de prototypeserver (`/assets/ui`) voor gsm en VR, inclusief actieve `-gebruik`-animaties en compacte VR-badgebalk | Eén consistente Paw Patrol-interface voor gsm en VR, gekoppeld aan live telemetrie zonder losse debugpanelen. |
| 32 | 2026-12-07 | MLX90614-telemetrie via Bluetooth SPP / USB Serial vanaf het BiBoard (`TEMP:obj=...,amb=...` op 5 Hz) door Bittle Studio (`studio-serial.js`) naar `/ws/studio-serial`, met OpenCat `cameraLockI2c`/`imuLockI2c` busvergrendeling en 100 kHz SMBus | Werkt gelijktijdig met Bittle Studio's seriële/Bluetooth-besturing zonder WiFi op het BiBoard en zonder I2C-conflicten met `taskIMU`. |
| 33 | 2026-12-07 | Waterpomp via MOSFET op **GPIO 25** (Grove Digital/UART-poort van BiBoard V1), aangestuurd via `W25 1`/`W25 0` met harde 5 s veiligheidstimeout (`pump_mosfet.h` en server) en 30 s watertank-simulatie | GPIO 25 is een vrije uitgang op de Grove-poort; dubbele timeout voorkomt dat de pomp blijft lopen bij verbindingsverlies. |
| 34 | 2026-12-07 | Manueel spuiten (*hold-to-spray*): op gsm via ingedrukt houden van de spuitknop (met landscape fullscreen en iOS long-press fix); in VR via LT indrukken (vergrendelen) + RT ingedrukt houden (spuiten), zonder automatische plas-pose | Directere besturing voor het kind; tweehandige bediening (LT + RT) in VR voorkomt per ongeluk spuiten. |
| 35 | 2026-12-14 | Spuitmond/waterbuisje langs de kop van de robot (voorwaarts richten) in plaats van tussen de achterpoten; geen plas-pose (`kpee`) of omdraaien meer om te blussen | Eenvoudiger en nauwkeuriger richten met het camerabeeld op de kop; de robot hoeft niet meer om te draaien of een plas-pose aan te nemen. |
| 36 | 2026-12-14 | Pomppin verplaatst van GPIO 25 naar **GPIO 10** (`UART_TX2`, de `TX`-pin op de externe Grove `RX TX 5V GND`-poort van BiBoard V1.0), aangestuurd via `W10 1~`/`W10 0~` (vervangt pin uit #33) | Op BiBoard V1.0 zitten GPIO 25/26 aan de interne spraakmodule; de externe Grove `RX TX 5V GND`-connector gebruikt GPIO 9 (`RX`) en GPIO 10 (`TX`). |
| 37 | 2026-12-14 | Waterpomp: **CONJOIN CJWP08-AB03A10 (3,3 V DC)** | Zeer compact en licht micro-membraanpompje met laag stroomverbruik (~95–120 mA); aangestuurd via MOSFET op GPIO 10 + flyback-diode op 3,3 V-voeding. |

## Nog te beslissen

- Of het blussen voor de einddemo automatisch blijft, een **aim assist** wordt (het kind stuurt en mikt zelf, de robot helpt onopvallend bij), of manueel *hold-to-spray* blijft. Hold-to-spray werkt nu op gsm en VR; wordt het aim assist, dan veranderen `extinguish` en `extinguish_state` in `docs/interfaces.md`.
- Blusroutine als eigen firmware-commando, of als reeks commando's vanaf de server.
- Welke andere onderdelen uit de Grovekit bruikbaar zijn.
- De fysieke waterniveausensor (momenteel gesimuleerd met een 30 s timer).
- De schaal van de branddetectiemeter, na tests met een theelichtje.
- Welke variant van de MLX90614 we hebben (BAA = 90°, DCC = 35°, DCI = 5° beeldhoek). Bij 90° helpt een geprint buisje om de beeldhoek te verkleinen.
- Maximaal gewicht op de Bittle X.
