# Marshall robothond – UI-elementen (SVG)

Elk element is een losse SVG met benoemde lagen (`id`), zodat je onderdelen apart kunt aanpassen of animeren. De bestanden worden rechtstreeks geserveerd op `/assets/ui` en gebruikt in [`software/server/static/index.html`](../../software/server/static/index.html) en [`ui-assets.js`](../../software/server/static/ui-assets.js).

## app/
| Bestand | Lagen |
|---|---|
| `joystick.svg`, `joystick-gebruik.svg` | `base`, `arrows`, `knob` (verschuif `#knob` met `transform="translate(dx dy)"`; `-gebruik` heeft actieve animatie) |
| `spray-shield.svg`, `spray-shield-gebruik.svg` | originele spuitknop (altijd actief): `shadow`, `outline`, `rim-fill`, `body`, `gloss`, `drop`, `bubbles` |
| `spuitknop-laden-000/025/055/080/100.svg`, `spuitknop-laden-100-gebruik.svg` | oplaadbare spuitknop per stand: `rim`, `body-grey`, `fire` (geknipt door `#flameClip`), `fire-core` (`#coreClip`), `embers`, `gloss`, `drop`, `tag`; op 100 % ook `glow` |
| `water-arc-animatie.svg` | waterboog loopt leeg (spuiten) en vult weer bij, met glans die over het water schuift — lus van 6 s |
| `spuitknop-laden-animatie.svg` | zelfde knop, laadt in een lus op van 0 naar 100 % met flakkerende vlammen (SMIL, speelt af in elke browser) |
| `water-arc.svg` | `track-*`, `fill` — niveau via `stroke-dasharray` op `#fill` (booglengte 355.2) |
| `emote-zit-sta.svg`, `emote-zit-sta-gebruik.svg` | `badge` › `shadow`, `outline`, `body`, `gloss`, `icon` |
| `emote-pootje.svg`, `emote-pootje-gebruik.svg` | idem |

## vr/
| Bestand | Lagen |
|---|---|
| `badge-joystick-L.svg`, `badge-joystick-L-gebruik.svg` | `badge`, `icon`, `tag` |
| `badge-LT-vergrendel.svg`, `badge-LT-vergrendel-gebruik.svg`, `badge-RT-spuiten.svg`, `badge-RT-spuiten-gebruik.svg` | `badge`, `body`, `gloss`, `icon`, `tag` |
| `badge-A-zit-sta.svg`, `badge-A-zit-sta-gebruik.svg`, `badge-B-pootje.svg`, `badge-B-pootje-gebruik.svg` | idem |
| `vizier-open.svg`, `vizier-vergrendeld.svg`, `vizier-vergrendelen-gebruik.svg` | `brackets`, `ring-track`, `lock-progress`, `flame` — voortgang via `stroke-dasharray` (omtrek 465) |
| `water-bot-meter-animatie.svg` | bot loopt leeg en vult weer bij, met golfrand en opstijgende belletjes — lus van 6 s |
| `vuur-meter-animatie.svg` | vuurmeter loopt op van 0 naar 100 %, het percentage telt mee in stappen van 5 en de vlam-badge flakkert — lus van 6 s |
| `water-bot-meter.svg` | `outline`, `track`, `fill` (breedte = 348 × % / 100), `gloss` |
| `vuur-meter.svg` | `bar`, `fill` (breedte = 330 × % / 100), `flame-badge` |

## Oplaadbare spuitknop in je eigen code
`spuitknop-laden.js` heeft de functie `chargePaths(aim, phase)`. Die geeft de vlammenrand terug voor een richtpercentage (0–100):
- zet `fire` als `d` op het pad in `#flameClip`, en `core` op dat in `#coreClip`;
- roep de functie ongeveer 9 keer per seconde aan met een oplopende `phase`, dan flakkeren de vlammen;
- `ready` is `true` op 100 %: wissel dan `#rim` naar `url(#rimGold)` en zet `#glow` aan.

## Animaties
Alle `*-animatie.svg` bestanden spelen vanzelf af (SMIL) zodra je ze in een browser, `<img>` of `<object>` laadt. Ze tonen het effect in een lus; in de echte app stuur je de meters met de live waarden aan via de lagen hierboven (`#fill` en, bij de vuurmeter, de tekst).

## Opmerkingen
- De letters op de tags (L, LT, RT, A, B) zijn echte tekst in het lettertype **Fredoka** (Google Fonts). Is dat niet geïnstalleerd, dan valt de tekst terug op een gewoon schreefloos lettertype. Wil je het helemaal vast, zet de tekst dan in Illustrator/Inkscape om naar contouren.
- De kanteling van elke badge zit in `transform="rotate(...)"` op de groep `#badge`. Zet die op 0 voor een rechte versie.
- Schaduwen zijn gewone verschoven vormen (geen filters), dus ze werken ook in Unity, Godot, Flutter en Illustrator.
- Wil je de SVG's in Unity gebruiken? Importeer ze met het Vector Graphics-pakket, of exporteer ze naar PNG op de grootte die je nodig hebt.
