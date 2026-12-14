# Componenten

Prijzen zijn grove schattingen. Werk de kolom "Status" bij zodra iets besteld of binnen is.

## Aanwezig

| Component | Rol |
|---|---|
| Petoi Bittle X met BiBoard V1 en batterij (2S, 7,4 V) | De robot; aangestuurd via WiFi (WebSocket, poort 81) of Bluetooth/USB Serial via Bittle Studio |
| Seeed XIAO ESP32-S3 Sense | Camera; streamt MJPEG-beeld over WiFi (`:81/stream`) naar de server (`software/firmware/xiao_camera/`) |
| Meta Quest 3 | VR-bediening via de browser (WebXR) |
| Grovekit | Inhoud nog na te kijken (zie hieronder) |
| DFRobot MLX90614 (I2C, adres 0x5A) | Warmtesensor voor de branddetectiemeter. Geïntegreerd op BiBoard V1 Grove I2C (`GPIO 21/22`) |
| MOSFET-pompschakeling (GPIO 10) | Aansturing van de waterpomp via `TX` (GPIO 10) op Grove `RX TX 5V GND` (`W10 1~`/`W10 0~`, `pump_mosfet.h`) |
| CONJOIN CJWP08-AB03A10 (3,3 V) | Micro-waterpomp (3,3 V DC, ~95–120 mA), geschakeld via MOSFET op GPIO 10 |
| Laptop | Draait momenteel de FastAPI-prototypeserver (`start_vr.sh` / `run_prototype.sh`); Docker nog voorzien |
| Gsm's | Bediening via de browser |
| 3D-printer + filament | Helm, rugzak met tank, spuitmond, camerahouder |

## Na te kijken in de Grovekit

Zit een van deze onderdelen erin, dan hoeft het niet besteld te worden:

- Grove MOSFET (of een relais) voor de pomp
- Grove-kabels

Let op: een Grove "Water Sensor" detecteert druppels, maar meet het niveau in een tank slecht.

Heeft de kit een eigen bordje (Arduino of Seeeduino)? Dat is niet nodig: het BiBoard en de XIAO doen het werk al.

## Te voorzien

### Elektronica en sensoren

| Component | Voorstel | ± Prijs | Status | Opmerking |
|---|---|---|---|---|
| Camera | Seeed XIAO ESP32-S3 Sense | €15 | aanwezig / getest | Streamt beeld over WiFi naar de server (`xiao_camera.ino`) |
| Warmtesensor | MLX90640-BAB (55°) | — | niet meer nodig | Vervangen door de MLX90614 die al aanwezig is (beslissing #17) |
| 5V-voeding | Buck-converter 7,4 V naar 5 V (bv. Mini560) | €3 | te bestellen | Voedt de XIAO vanuit de Bittle-batterij (de CJWP08-AB03A10-pomp heeft 3,3 V nodig) |
| Pompschakeling | Logic-level MOSFET-module + flyback-diode | €2 | aanwezig / getest | Aangesloten op BiBoard GPIO 10 (`TX` op Grove `RX TX 5V GND`, `pump_mosfet.h`) |
| Waterniveau | Contactloze sensor (bv. XKC-Y25) of 2 elektrodes in de tank | €1–5 | te bestellen | Op een analoge ingang van het BiBoard (GPIO 34–39) |
| Kabels | JST-/Dupont-connectoren, dunne siliconendraad, krimpkous | €5 | te bestellen | |

### Water

| Component | Voorstel | ± Prijs | Status | Opmerking |
|---|---|---|---|---|
| Pomp | CONJOIN CJWP08-AB03A10 (3,3 V DC) | €3–8 | aanwezig | ~95–120 mA; voeden op 3,3 V (niet 5 V) via MOSFET + flyback-diode |
| Slangetje | Siliconen, Ø 3–4 mm | €3 | te bestellen | Van de tank naar de spuitmond langs de kop |
| Tank | Zelf printen in PETG, of een klein flesje | — | te ontwerpen | Maximaal ±30–50 ml |
| Spuitmond | 3D-print of een dosseernaald | €1 | te ontwerpen | |
| Waterdicht maken | Conformal coating of siliconenkit | €5–10 | te bestellen | Voor de elektronica dicht bij het water |

### Netwerk en demo

| Component | Voorstel | ± Prijs | Status | Opmerking |
|---|---|---|---|---|
| Router | Reisrouter (bv. GL.iNet) of een gsm-hotspot | €0–30 | te bekijken | Vaste IP's. Eduroam werkt niet |
| Demo-brand | Theelichtjes + niet-brandbare schaal | €3 | te bestellen | |

## Aandachtspunten

- **Gewicht:** de Bittle X kan maar een beperkte last dragen. Tel alles samen (tank met water, pomp, XIAO, sensor, helm) en test eerst met gewichten. Gebruik Bittle_URDF en de simulator voor het zwaartepunt.
- **Batterij:** servo's, de camerastream (±300 mA) en de pomp hangen aan één batterij. Meet hoe lang Marshall kan spelen.
- **Pinnen op het BiBoard:** GPIO 34–39 (de analoge Grove-poorten) zijn alleen ingangen. Voor de pomp is **GPIO 10** (`TX`) gekozen op de Grove `RX TX 5V GND`-poort (`W10 1~`/`W10 0~`).
