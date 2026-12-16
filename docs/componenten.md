# Componenten

Stand van zaken op 2026-12-16: alle onderdelen zijn aanwezig. Komt er iets bij of verandert er iets, werk dan deze lijst bij.

## Elektronica en sensoren

| Component | Rol | Opmerking |
|---|---|---|
| Petoi Bittle X met BiBoard V1 en batterij (2S, 7,4 V) | De robot | Aangestuurd via WiFi (WebSocket, poort 81) of Bluetooth/USB Serial via Bittle Studio. Voedt ook de camera en de pomp (beslissing #45) |
| Seeed XIAO ESP32-S3 Sense | Camera op de kop | Streamt MJPEG-beeld over WiFi (`:81/stream`) naar de server (`software/firmware/xiao_camera/`). Alleen beeld, geen warmtedata |
| DFRobot MLX90614 (I2C, adres 0x5A) | Warmtesensor voor de branddetectie (ja/nee) | In de nek, op de plaats van een halsband. Aangesloten op een Grove-poort van het BiBoard (I2C, GPIO 21/22). Variant (beeldhoek) nog onbekend |
| Adafruit STEMMA MOSFET + Diode Driver | Schakelt de pomp | Op Grove-poort **G1** van het BiBoard (`TX`-pin, firmware: GPIO 10, `W10 1~`/`W10 0~`). Flyback-diode zit ingebouwd. PWM verlaagt de spanning voor de pomp |
| Grove-kabels (uit de Grovekit) | Alle verbindingen | Getest. De rest van de Grovekit gebruiken we niet (beslissing #47) |

Geen aparte 5V-voeding (buck-converter) en geen waterniveausensor: alles hangt aan de voeding van de Petoi, en het waterniveau wordt berekend uit de leeglooptijd van de tank (beslissingen #45 en #46).

## Water

| Component | Wat we hebben | Opmerking |
|---|---|---|
| Pomp | CONJOIN CJWP08-AB03A11 (mini-pomp) | Geschakeld via de MOSFET met PWM |
| Slang | Zwarte slang, 5 mm buiten- en 3 mm binnendiameter | Van de tank naar de neus |
| Tank | Zelf geprint, 20 ml | Op de rug |
| Spuitmond | Naald, vastgelijmd in de neus | Richt mee met de camera |
| Waterdicht maken | Verlijmd | Gelukt |

## Bediening, netwerk en demo

| Component | Rol |
|---|---|
| Meta Quest 3 | Besturing in VR via de browser (WebXR) |
| Gsm | Besturing via de browser, en de **gsm-hotspot** als netwerk (eduroam werkt niet) |
| Laptop | Draait de server (momenteel de FastAPI-prototypeserver, zonder Docker) |
| 3D-printer + filament | Helm, rugzak met tank, camerahouder |
| Theelichtjes (100 stuks) + niet-brandbare schaal | Demo-brand |

## Aandachtspunten

- **Gewicht:** de Bittle X kan maar een beperkte last dragen. Het maximum is nog niet bekend. Tel alles samen (tank met water, pomp, XIAO, sensor, helm) en test.
- **Batterij:** servo's, de camerastream (±300 mA) en de pomp hangen aan één batterij. Meet hoe lang Marshall kan spelen.
- **Pinnen op het BiBoard:** GPIO 34–39 (de analoge Grove-poorten) zijn alleen ingangen. De pomp zit op G1 (GPIO 10, `TX`).
- **Leeglooptijd:** meet hoe lang de volle tank (20 ml) erover doet om leeg te spuiten. De server rekent nu met 30 s.
