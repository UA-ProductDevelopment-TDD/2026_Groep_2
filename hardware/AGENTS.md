# AGENTS.md: team Hardware

Lees eerst de [`AGENTS.md`](../AGENTS.md) in de root voor het volledige project.

**Team:** Kauãn Steurs, Noah Ghoos.

## Taken

- **Marshall-pantser:** een helm en een rugzak met watertank, vastgeklikt op het frame van de Bittle X. Gemaakt met 3D-print.
- **Spuitmond en slang:** een naald, vastgelijmd in de neus van Marshall, naar voren gericht. Een zwarte slang (5 mm buiten, 3 mm binnen) loopt van de tank naar de neus.
- **Camerahouder op de kop**, met vrij zicht naast de helm, voor de XIAO ESP32-S3 Sense.
- **Warmtesensor in de nek:** de MLX90614 zit op de plaats van een halsband.
- **Waterdichtheid:** de elektronica is beschermd door verlijming.
- **Gewicht en zwaartepunt:** de geprinte tank bevat 20 ml. Het maximumgewicht van de Bittle X is nog niet bekend.

Status 2026-12-16: tank, spuitmond, slang en waterdichting zijn klaar.

## Aandachtspunten

- De lens van de warmtesensor en de camera mag geen water krijgen. De spuitmond zit in de neus, dicht bij de camera en de warmtesensor; let op spatten.
- De pomp (Adafruit STEMMA MOSFET op Grove-poort **G1** van het BiBoard) en de MLX90614 (Grove I2C, **GPIO 21/22**) moeten ook een plaats krijgen. Er is geen buck-converter en geen waterniveausensor (zie [`docs/componenten.md`](../docs/componenten.md)).
- Test de lastverdeling eerst in simulatie met [Bittle_URDF](https://github.com/UA-ProductDevelopment-TDD/Bittle_URDF) en Bittle Studio, en daarna met gewichten op de echte robot.

## Bestanden

- Bewaar het originele CAD-bestand en exporteer ernaast een neutraal formaat (STEP of STL), zodat de andere teams het kunnen openen.
- Slicer-output (`.gcode`, `.bgcode`) en CAD-backups worden niet gecommit (zie `.gitignore`).
