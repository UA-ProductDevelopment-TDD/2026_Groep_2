# 2026_Groep_2: Bittle-uitbreiding

Een uitbreiding voor [Bittle](https://www.petoi.com/pages/bittle-open-source-bionic-robot-dog), de open-source vierpotige robot van Petoi.

## Projectcontext

Wat we bouwen, de architectuur en de afspraken staan in [AGENTS.md](AGENTS.md). Meer details in [`docs/`](docs/): [interfaces](docs/interfaces.md), [beslissingen](docs/beslissingen.md) en [componenten](docs/componenten.md).

## Huidige status

Er draait een werkend prototype op de FastAPI-server in [`software/`](software/README.md):

- **Video & VR/gsm-portaal:** livebeeld van de XIAO ESP32-S3 Sense, de Bittle Studio-viewport (**Perspective** en **Dog POV**) of de camerasimulator, met gsm- en WebXR-besturing en de Marshall SVG UI-assets uit [`ui-ux/marshall-ui-svg/`](ui-ux/marshall-ui-svg/README.md).
- **Robot & sensoren:** besturing via Bittle Studio (simulatie of fysieke Bluetooth/USB serial) of BiBoard WiFi WebSocket, DFRobot MLX90614-warmtesensor op het BiBoard (Bluetooth/Serial & WiFi) en MOSFET-pompbesturing op Grove-poort G1 (GPIO 10) met 5 s veiligheidstimeout.
- **Blussen:** manueel. Het kind stuurt Marshall via de gsm of de Meta Quest 3 en houdt de spuitknop ingedrukt; het water komt uit een spuitnaald in de neus.

## Teams

Het project is verdeeld over drie teams. Elk team beheert één map.

| Team | Map | Verantwoordelijkheid |
| --- | --- | --- |
| Hardware | [`hardware/`](hardware/) | Mechanisch en elektrisch ontwerp van de uitbreiding |
| Software / Elektronica | [`software/`](software/) | Firmware en code die de uitbreiding aanstuurt |
| UI/UX | [`ui-ux/`](ui-ux/) | Ontwerp van de gebruikersinterface van het programma |

## Samenwerken

Nieuw met Git of GitHub? Lees eerst de stap-voor-stapuitleg in [CONTRIBUTING.md](CONTRIBUTING.md).

Elke taak volgt dezelfde cyclus:

```
Issue → Branch → Commits → Pull request → Review → Merge
```

- Commit niet rechtstreeks op `main`. Maak een branch aan en open een pull request.
- Geef branches de naam van je team en het werk, bijvoorbeeld `hardware/mount-bracket` of `software/sensor-driver`.
- Vraag iemand van je eigen team om een pull request te reviewen voordat je merget.
- Raakt een wijziging de map van een ander team? Vraag dan ook iemand van dat team om een review.
- Gebruik issues om taken en bugs bij te houden. Label elk issue met het team waartoe het behoort.

## Aan de slag

Werk je met GitHub Desktop? Volg dan [CONTRIBUTING.md](CONTRIBUTING.md). Met de terminal gaat het zo:

```sh
git clone https://github.com/UA-ProductDevelopment-TDD/2026_Groep_2.git
cd 2026_Groep_2
git checkout -b <team>/<korte-beschrijving>
```
