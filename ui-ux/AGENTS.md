# AGENTS.md: team UI/UX

Lees eerst de [`AGENTS.md`](../AGENTS.md) in de root voor het volledige project.

**Team:** Cas De Ryck, Tijs Gebruers.

## Doelgroep

Kinderen. De app moet speels zijn (Paw Patrol-look, Marshall de brandweerpup) en eenvoudig genoeg om zonder uitleg te gebruiken: grote knoppen, weinig tekst, duidelijke feedback.

## Huidige status

- De volledige Paw Patrol / Marshall SVG-assetset staat in [`marshall-ui-svg/`](marshall-ui-svg/README.md) (inclusief actieve `-gebruik`-animaties voor gsm en VR).
- Deze assets zijn live geïntegreerd in het werkende prototype in [`software/server/static/`](../software/server/static/) (geserveerd via `/assets/ui`):
  - **Gsm:** interactieve SVG-joystick, *hold-to-spray* spuitknop, waterboog, emotes (zit/sta, pootje), landscape fullscreen en iOS long-press bescherming.
  - **VR (Meta Quest):** compacte SVG-badgebalk, richtvizier (`vizier-open` / `vizier-vergrendeld`), vuur- en waterbotmeter, en tweehandig spuiten (LT vergrendelen + RT ingedrukt houden).
- De geplande **Vite + React + TypeScript**-app (hieronder) is nog niet aangemaakt; het prototype draait voorlopig in `software/server/static/`.

## Taken

- **Besturing:** livebeeld van de camera met een joystick om Marshall te sturen, op de gsm en in VR. Alleen lopen of stilstaan, geen turbo.
- **Blussen (manueel):** een spuitknop die het kind ingedrukt houdt (hold-to-spray). Er is geen automatische blusroutine en geen aim assist. Bij het begin van het spuiten kan er een geluidje of visuele feedback komen (nog te beslissen).
- **Feedback:** blafgeluid en een melding als het vuur uit is (wanneer precies is nog te beslissen). Waterniveau en batterij altijd zichtbaar.
- **Branddetectie:** ‘brand’ of ‘geen brand’ op basis van `detected`. Bij een ontbrekende of verouderde meting toont de app ‘geen meting’. De precieze betekenis van `source` staat in [de interfaceafspraken](../docs/interfaces.md#van-server-naar-app). Er komt geen warmtebeeld over de video.
- **Noodstop:** een duidelijke stopknop.
- **VR-versie:** dezelfde app op de Meta Quest 3, met het camerabeeld als scherm in de 3D-ruimte en besturing via de controllers.

## Technologie

- **Vite + React + TypeScript**, met Tailwind CSS voor de stijl.
- **`nipplejs`** voor de joystick op het touchscreen.
- **React Three Fiber + `@react-three/xr`** voor de VR-modus. Op de Quest verschijnt een knop "Enter VR".
- Eén app voor gsm en Quest. De server serveert de gebouwde app (`vite build`) via HTTPS.

## Verbinding met de server

- De app praat **alleen met de server**, nooit rechtstreeks met de robot of de camera.
- Berichten: JSON over WSS op `wss://<laptop-ip>/ws`. Camerabeeld: `https://<laptop-ip>/stream`.
- Alle berichttypes staan in [`docs/interfaces.md`](../docs/interfaces.md). Verzin geen eigen berichten. Is er iets nodig dat er niet in staat, overleg dan met het Software-team en pas eerst dat bestand aan.
- Stuur joystickwaarden maximaal 10 keer per seconde.
- Werk zonder robot met nagebootste serverberichten (testmodus), zodat de UI los van de hardware ontwikkeld kan worden.

## Bestanden

Exporteer ontwerpen als PNG, SVG of PDF, zodat de andere teams ze zonder ontwerpprogramma kunnen bekijken. Zet links naar de bronbestanden (bv. Figma) erbij.

## Inspiratie

- **2025_Groep_2 (RobotDawg):** web-HUD met joystick en live camerabeeld.
- **Bittle_AI_voice:** blafgeluiden (`dist/sounds/bark.ogg`) en batterij-uitlezing.
