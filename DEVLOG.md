# DEVLOG — Life of Ferdi (Ordner und Repo: BecomingFerdi)

Arbeitsprotokoll für die Weiterarbeit. Geschrieben als Kontextdokument für eine
KI-Sitzung, die dieses Repo ohne Vorwissen aufmacht: dichte Fakten, konkrete
Zahlen, Begründungen für Design-Entscheidungen, offene Punkte.

**Stand:** 2026-12-25 · Akt 1 und Akt 2 fertig. Aktuell sind Abschnitt 9 bis 13; die
Abschnitte 2, 5.1, 6 und 8 stammen vom Juli und sind teilweise überholt.

---

## 1. Was das Projekt ist

Ein Geschenk-Spiel für den Bruder der Freundin des Nutzers. Drei Akte, die
Stationen aus Ferdis Leben referenzieren. Browser-basiert, **muss auf dem Handy
mit Touch spielbar sein**. Optik: nächtlich, atmosphärisch, in Richtung Limbo /
Inside — **aber ausdrücklich keine reinen Silhouetten**, die Figur soll als
Person erkennbar sein. Das war eine explizite Korrektur des Nutzers.

### Die drei Akte

| Akt | Inhalt | Status |
|-----|--------|--------|
| 1 | Nachts von der Zeltdisco durchs Dorf, über die Felder und den Baggersee nach Hause | **fertig** (Texte werden noch überarbeitet) |
| 2 | **Das Küchenspiel**: Familienessen kochen, Stress-Minispiel, am Ende sitzen alle glücklich am Tisch | **fertig**, siehe Abschnitt 12 |
| – | Balkon-Akt: Bad besetzt → vom Balkon die Blumen gießen, Bohnenranke wächst, daran runterklettern | zurückgestellt, offen ob er noch kommt |

**Entscheidung 2026-12-24:** Akt 2 wird direkt das Küchenspiel (früher als Akt 3
geplant). Der Balkon-Akt (echte Familien-Legende: Ferdi hat als Kind vom Balkon
gepinkelt) ist damit nicht mehr Akt 2; ob er später noch dazukommt, ist offen.

---

## 2. Technik-Stack und Befehle

- **Vite 6 + TypeScript 5.7 + Canvas2D**, kein Framework, keine Game-Engine.
- Kein Spritesheet, keine Sounddateien, keine externen Assets: **alles wird zur
  Laufzeit prozedural gezeichnet bzw. per WebAudio synthetisiert.** Das ganze
  Spiel ist ~50 kB JS (18 kB gzip).
- `base: "./"` in `vite.config.ts`, damit ein Build auch in einem Unterordner
  (GitHub Pages) läuft. `server.host: true` für Handy-Tests im WLAN.

```
npm install
npm run dev      # http://localhost:5173/ + Netzwerk-URL fürs Handy
npm run build    # tsc --noEmit && vite build   -> dist/
npm run preview
```

**tsconfig:** `strict`, `noUnusedLocals`, `noUnusedParameters` sind an.
`noUncheckedIndexedAccess` wurde bewusst **ausgeschaltet** — bei den engen
Render- und Terrain-Schleifen kostet es nur Zeremonie.

---

## 3. Dateikarte

```
index.html            Canvas + Touch-Buttons (DOM-Overlay) + Querformat-Hinweis
src/style.css         Vollbild-Layout, Touch-Buttons, safe-area-insets
src/main.ts           Bootstrap, fixe Zeitschritte (1/60, max 5), resize, rAF-Loop

src/core/math.ts      clamp lerp damp approach smoothstep falloff
                      mulberry32 (seeded PRNG), makeNoise1D (Value-Noise), mixHex, rgba
src/core/screen.ts    Virtuelle Auflösung, DPR, Offscreen-"scene"-Canvas
src/core/input.ts     Tastatur + Touch vereinheitlicht, Sprungpuffer
src/core/audio.ts     WebAudio-Synth: Zelt-Bass (Scheduler), Wind, alle Effekte

src/game/level.ts     Terrain, Kollisionskörper, Prop-Liste, Kuh-Spawns, Lichtquellen
src/game/player.ts    Physik, Torkeln, Lautstärke, Zustandsautomat der Figur
src/game/cows.ts      Cow + Herd: Wach-Zyklus, Aufmerksamkeit, Stampede
src/game/act1.ts      DER KERN: Modus-Automat, Kamera, Döner, Story-Trigger, Render-Reihenfolge
src/game/story.ts     ALLE TEXTE + VILLAGE-Name. Hier wird personalisiert.

src/render/palette.ts Farbkonstanten (PAL)
src/render/ferdi.ts   Die Figur, prozedural, mit Zwei-Knochen-IK
src/render/props.ts   Zelt, Dönerwagen, Haus, Laterne, Ballen, Zaun, Kuh, …
src/render/backdrop.ts Himmel, Sterne, Mond, Parallax-Ebenen, Boden, Nebel, Vordergrund
src/render/postfx.ts  Doppelbild, Drehung, Vignette, Filmkorn, Blende
src/render/hud.ts     Torkel-Anzeige, Untertitel, Bestell-Ring, Titel- und Endkarte
```

---

## 4. Architektur-Invarianten

Diese Punkte sind leicht zu brechen, wenn man sie nicht kennt:

1. **Zwei Canvas.** `screen.scene` (Offscreen) bekommt die Spielwelt,
   `screen.canvas` bekommt danach das Composite. Grund: Für das Doppelbild
   muss die fertige Szene zweimal versetzt gezeichnet werden.
   → **Das HUD wird erst NACH `post.composite()` auf `screen.ctx` gezeichnet**,
   sonst wäre es mitgedreht und doppelt sichtbar, also unlesbar.

2. **Drehung und Wackeln passieren ausschließlich in `postfx.ts`**, nicht in
   der Kamera. Deshalb muss dort `zoom = 1.06+` bleiben, sonst laufen bei der
   Drehung die Bildecken leer.

3. **Virtuelle Auflösung ist höhenbasiert**, nicht fix: `DESIGN_H = 500`,
   Breite ergibt sich aus dem Seitenverhältnis, geklemmt auf 720…1280
   (`core/screen.ts`). Dadurch gibt es auf keinem Handy schwarze Balken,
   breite Geräte sehen einfach mehr Feldweg.
   → **Nie mit einer festen Breite rechnen.** Immer `screen.viewW / viewH`
   bzw. das durchgereichte `View`-Objekt.

4. **Weltkoordinaten:** x läuft nach rechts, **y nach unten**. Der Boden liegt
   um `GROUND_BASE = 420`. `player.y` ist die **Fußposition**, nicht der
   Mittelpunkt. Im lokalen System von `drawFerdi` dagegen ist oben `-y` und
   vorne `+x` (der Kontext wird per `scale(facing, 1)` gespiegelt).

5. **Fixe Zeitschritte.** `act.update()` läuft immer mit `dt = 1/60`.
   `act.render()` einmal pro Frame. Keine Physik in `render()`.

6. **Determinismus.** Alle „zufälligen" Elemente (Sterne, Bäume, Kuhflecken,
   Filmkorn, Gelände) kommen aus `mulberry32`/`makeNoise1D` mit festem Seed.
   → **Niemals `Math.random()` in Zeichencode**, sonst flackert es. Einzige
   erlaubte Ausnahme: Bildschirmwackeln und Korn-Versatz in `postfx.ts`.

7. **Audio startet erst nach der ersten Nutzergeste** (`audio.unlock()` beim
   Verlassen des Titelbilds). Alles davor läuft ohne Ton, aber ohne Fehler.

---

## 5. Akt 1 im Detail

### 5.1 Levelaufbau (Welt-x, alle Werte in `game/level.ts`)

| x | Was |
|---|---|
| 100 | Festzelt (Ausgang rechts bei ~300) |
| **344** | `startX` — Ferdi startet vor dem Zelteingang |
| 830 | Ortsschild mit `VILLAGE` aus `story.ts` |
| 980 / 1450 | Straßenlaternen |
| 1210 | Bushaltestelle |
| **1786–1878** | `donerZone` — Bestellbereich am Fenster |
| 1830 | Dönerwagen |
| 2270 / 2960 / 3026 | Heuballen (74×58, fest) |
| **2572–2788** | Graben, Mitte 2680, Tiefe 86, Wasser bei `WATER_Y` |
| **3250** | `pastureIn` — Gatter, muss übersprungen werden (56 hoch) |
| 3306 | `checkpointX` — Rücksetzpunkt nach Stampede |
| 3440…4200 | 6 Kühe |
| 3900 | Wassertrog |
| **4400** | `pastureOut` — zweites Gatter |
| 4720 | Heuballen |
| **5250 / 5290** | `doorX` / Haus mit erleuchtetem Küchenfenster |

Das Gelände ist ein Float32Array-Höhenfeld (`STEP = 16`, x von −900 bis 6200),
erzeugt aus zwei Noise-Oktaven, danach werden Zonen per `flattenTo()` flach
gezogen und der Graben als glatte Mulde addiert. `groundY(x)` interpoliert
linear. **Es gibt keine Löcher im Boden** — der Graben ist eine Senke, kein
Abgrund. Man kann nicht herunterfallen, nur nass werden.

### 5.2 Physik (`game/player.ts`)

```
WALK_SPEED 132   RUN_SPEED 258   GRAVITY 1560   JUMP_VEL 492
Figur: HEIGHT 82, HALF_W 13
Sprunghöhe  = 492²/(2·1560) ≈ 77.6 px   -> über 58er Ballen und 56er Gatter
Flugzeit    = 2·492/1560 ≈ 0.63 s
Sprungweite ≈ 83 px gehend, ≈ 163 px rennend
Coyote-Zeit 0.11 s, Sprungpuffer 0.13 s, variable Sprunghöhe über JUMP_CUT
```

Kollision: erst x auflösen, dann y (`resolveHorizontal` / `resolveVertical`
gegen `SOLIDS`), danach Boden per `groundY`. Beim Seitwärts-Auflösen wird
`this.y <= s.y + 1` übersprungen, damit Stehen auf einem Ballen nicht als
Seitenkollision zählt.

### 5.3 Das Torkeln — Kernmechanik

`player.drunk` ∈ [0,1], Start **0.85**. Wirkt an vier Stellen gleichzeitig,
das ist Absicht — jede einzelne wäre zu schwach:

1. **Drift** (`player.ts`): zwei Noise-Oktaven × gelegentlicher `surge`-Puls,
   Amplitude `drunk · 58 px/s`. Wird auf die Zielgeschwindigkeit addiert —
   **auch wenn keine Taste gedrückt ist**. Das ist der Grund, warum Stillstehen
   betrunken nicht funktioniert, und damit die Verbindung zur Kuh-Mechanik.
2. **Trägheit**: `maxSpeed × (1 − drunk·0.14)`, `accel × (1 − drunk·0.25)`.
3. **Bild** (`postfx.ts`): Doppelbild per `globalCompositeOperation = "lighter"`
   mit zwei versetzten Kopien, plus Drehung `±drunk·0.035 rad`, plus stärkere
   Vignette und mehr Korn.
4. **Figur** (`ferdi.ts`): hängende Lider, offener Mund, Kopfneigung, fahrige
   Arme, Oberkörperneigung über `player.lean`.

**Abbau:** `−0.006/s` an der frischen Luft, aber nur bis zu `drunkFloor` in
`act1.ts`:

| Bedingung | Untergrenze |
|---|---|
| Standard | 0.42 |
| nach 2 Aufschrecken | 0.30 |
| nach 4 Aufschrecken | 0.20 |
| Döner gegessen | 0.06 |

Der Döner setzt `drunk` über 1.9 s auf **0.26** (smoothstep-Übergang, damit das
Doppelbild sichtbar zusammenläuft). Die sinkende Untergrenze nach mehrfachem
Scheitern ist die **Frust-Bremse**: Das Spiel wird von selbst leichter, mit
einem Witz kaschiert (`HINTS.soberedByFright`).

### 5.4 Der Döner als getarntes Tutorial

Der Wagen steht auf dem Weg, man kann ihn nicht übersehen. Aber: Man muss in
`donerZone` **stehen bleiben** (`|vx| < 28`, am Boden) und den Ring 1.4 s füllen.
Wer durchrennt, verpasst ihn (`donerMissed`, sobald x > Zone + 110).

Das ist bewusst so gebaut: **Stehenbleiben ist genau die Fähigkeit, die 1400
Einheiten später bei den Kühen gebraucht wird** — und durch die Drift ist es
schon hier spürbar schwer. Der Imbiss lehrt also die Kernmechanik des
Hindernisses und belohnt sie gleichzeitig mit der Erleichterung.

### 5.5 Die Kuhherde (`game/cows.ts`)

**Es gibt keine Kollision mit Kühen.** Die einzige Gefahr ist Lautstärke.

Jede Kuh hat einen Zyklus `period` (5.4–7.2 s), davon ist sie `awake`-Anteil
(0.30–0.35) mit erhobenem Kopf wach. Ablauf:

```
Kopf im Gras (taub)  →  Ohren zucken 0.75 s vorher (Vorwarnung)
                     →  Kopf hoch, hört zu  →  wieder runter
```

Aufmerksamkeit steigt mit `playerNoise × Nähe × head`:

```
Hörradius: voll bis 72 px, aus ab 195 px (falloff)
ALERT_RISE 1.55 /s     ALERT_FALL 0.72 /s
alert ≥ 1  ->  Herde stiebt auseinander
```

Ferdis Lautstärke (`player.noiseLevel`):

| Zustand | Wert |
|---|---|
| still (\|vx\| < 6 % von RUN) | 0 |
| Drift betrunken (~vx 25) | ~0.26 |
| Gehen | ~0.60 |
| Rennen | ~1.00 |
| Landung | 0.55 + Härte, klingt mit 2.2/s ab |

Daraus folgt das Zeitbudget bei voller Nähe und erhobenem Kopf: Rennen ≈ 0.65 s
bis zum Ausrasten, Gehen ≈ 1.1 s, reines Driften ≈ 2.5 s. Ein Wachfenster
dauert ~2 s. **Betrunken reicht die Drift allein fast zum Scheitern — genau
das ist der Grund, den Döner zu holen.**

Rückmeldung an den Spieler (mehrkanalig, weil es sonst unfair wirkt):
Ring über der Kuh (weiß → orange → rot + Ausrufezeichen), Warn-Muhen ab
alert > 0.4, roter Bildschirmrand (`drawAlertEdge`) ab 0.25.

`cow.depth` ∈ [−1,1] verschiebt die Kuh optisch nach hinten/vorne (y-Versatz
±15, Skalierung ±11 %). **Kühe mit `depth > 0.3` werden NACH Ferdi gezeichnet**,
verdecken ihn also — reine Tiefenwirkung, keine Spielrelevanz.

### 5.6 Modus-Automat in `act1.ts`

```
title ──(Tipp)──► play ──(x ≥ doorX−120)──► arriving ──(Blende)──► done ──(Tipp)──► reset
                   ▲                                                                   │
                   └──────────── stampede (2.0 s) ◄── alert ≥ 1                        │
                                    │ Reset auf checkpointX                            │
                                    └────────────────────────────────────────────► title
```

**Es gibt in Akt 1 keinen echten Game-Over-Zustand.** Die Stampede kostet
Fortschritt bis zum Weide-Eingang, sonst nichts. In den Graben fallen kostet
nur nasse Schuhe. Bewusste Entscheidung für ein Geschenkspiel.

### 5.7 Die Figur (`render/ferdi.ts`)

Vollständig prozedural, keine Grafikdateien:

- **Zwei-Knochen-IK** (`ik()`) für Beine und Arme, mit Reichweiten-Klemmung.
- Fußziele auf einer Ellipsenbahn: `fx = −cos(t)·stride`,
  `fy = sin(t) > 0 ? −sin(t)·lift : 0`. Halbe Periode Schwung (Fuß in der Luft,
  hinten → vorne), halbe Periode Standphase am Boden.
- Maße: Hüfte −39, Schulter −65, Kopf −77 (rx 9.6 / ry 11), Oberschenkel 20,
  Schienbein 19, Oberarm 15, Unterarm 14.
- **Gesicht im Halbprofil**: Nase als Teil der Kopf-Silhouette, zwei Augen
  (das hintere kleiner), Brauen, Mund, Ohr, kurze Haare mit Nackenansatz.
- **Kantenlicht** kaltes Mondlicht, das über `warmthAt(x)` in Richtung warm
  gemischt wird, wenn er unter Zelt-, Döner- oder Hauslicht steht
  (`mixHex()` mischt alle Körperfarben mit).
- Helle Sneaker sind der bewusste Kontrastanker gegen den dunklen Boden.
- Sonderposen: `eating` (Hand am Mund, Kaubewegung, Dönerform in der Hand),
  `down` (Ganzkörperdrehung −1.42 rad, liegt auf dem Rücken), `inWater`
  (Clipping-Rechteck schneidet die Waden ab).

### 5.8 Kamera

`act1.updateCamera`: Ferdi auf 42 % der Breite, 68 % der Höhe, mit
Blickrichtungs-Vorlauf (±40 px). Nachziehen per `damp` (4.2 / 3.0).
`camX` geklemmt auf −300 … `endX + 260 − viewW`. **`camY` ist nicht geklemmt** —
das Gelände wellt sich zu stark, als dass eine feste Grenze sinnvoll wäre.

---

## 6. Nicht verifiziert

**Wichtigster offener Punkt.** Der Code kompiliert (`tsc --noEmit` sauber) und
baut (`vite build`, 19 Module). Aber:

- Das Spiel wurde **nie im Browser dargestellt**. Browser-Werkzeuge waren in der
  Sitzung nicht verfügbar, ein Headless-Durchlauf wurde abgebrochen.
- **Alle Balance-Zahlen sind gerechnet, nicht gespielt.** Sprungweiten,
  Kuh-Timing, Driftstärke, Torkel-Intensität.
- Ungeprüft: ob die Figur auf dem Handy groß genug ist; ob das Doppelbild
  angenehm oder übelkeitserregend wirkt; ob die Bildrate auf einem Mittelklasse-
  Handy reicht (zwei Vollbild-`drawImage` plus Korn-Pattern pro Frame sind der
  wahrscheinlichste Engpass — falls es ruckelt, zuerst das Doppelbild bei
  `drunk < 0.2` ganz abschalten und die Korn-Deckkraft senken).
- Ungeprüft: ob `roundRect` und `ctx.letterSpacing` auf dem Zielgerät greifen.
  `letterSpacing` ist bereits weich angefasst (`SpacedCtx`), `roundRect` nicht.

**Erste Aufgabe der nächsten Sitzung: das Spiel tatsächlich starten und
ansehen, bevor irgendetwas Neues gebaut wird.**

---

## 7. Bekannte Baustellen

- `groundSlope()` in `level.ts` ist exportiert, wird aber nirgends benutzt —
  entweder für Steigungs-Verlangsamung nutzen oder entfernen.
- Prop-Kulling nutzt feste Ränder (520 für Zelt/Haus, 260 sonst). Bei größeren
  neuen Props anpassen.
- `PROPS`-Seeds 14 wurde beim Entfernen eines gestapelten Ballens frei — die
  Nummerierung hat eine Lücke, ist aber folgenlos.
- Die Zaun-Drähte links und rechts des Gatters sind rein optisch, nicht fest.
  Absicht (sie laufen perspektivisch ins Feld), könnte aber verwirren.
- Kein Speicherstand, kein Fortschritt zwischen Sitzungen. Für drei Akte
  spätestens dann nötig, wenn Akt 2 dazukommt (`localStorage` reicht).
- Keine Lautstärkeregelung / Stummschaltung im UI. `audio.setEnabled()` gibt es
  bereits, es fehlt nur der Knopf.

---

## 8. Nächste Schritte

**Zuerst:** Akt 1 im Browser und auf dem Handy ansehen, Balance nachziehen.
Der Nutzer wurde um Rückmeldung zu drei Punkten gebeten: Stärke des Torkelns,
Härte der Kühe, Größe der Figur.

**Dann Personalisierung.** `src/game/story.ts` ist der einzige Ort dafür:
`VILLAGE` steht aktuell auf dem Platzhalter `"Pattensen->"`, die `BEATS`-Texte
sind bewusst neutral. Der Nutzer wurde nach Ferdis Alter, Running Gags,
Haustier und dem Gericht beim Familienessen gefragt — **die Antworten stehen
noch aus.** Sobald sie da sind, gehören sie in `story.ts` und in einzelne Props.

**Danach Deployment**, damit der Nutzer den Link verschicken kann: statisch auf
GitHub Pages oder Netlify, `base: "./"` ist schon passend gesetzt.

> **Überholt (Stand 2026-12-24):** Akt 1 ist fertig und online, Personalisierung
> und Deployment sind erledigt. Akt 2 ist jetzt das **Küchenspiel**, siehe
> Abschnitt 11. Der folgende Balkon-Vorschlag gilt nur noch, falls der Balkon-Akt
> später doch kommt.

**Erst dann Akt 2.** Empfehlung aus der Konzeptphase: Akt 2 sollte sich den
Physikkern mit Akt 1 teilen (Seitenansicht, Schwerkraft, Laufen/Springen) — der
Balkon ist dann ein Level, in dem eine wachsende Bohnenranke zur Leiter wird.
Vorgeschlagene Mechanik, **vom Nutzer noch nicht bestätigt**: Blase ist
gleichzeitig Munition und Timer, Halten baut Druck auf, Loslassen erzeugt eine
Wurfparabel, Wind verzieht sie; alle Blumentöpfe treffen lässt die Ranke
wachsen; Omas Wäscheleine, die Katze und der Nachbar dürfen nicht getroffen
werden.

Akt 3 soll bewusst **kein** Bewegungsspiel werden, sondern ein reines
Tap-Spiel auf einem Standbild (3–4 Kochstationen, Leisten roh → fertig →
verbrannt, Störungen durch die Familie). Damit bleiben es zwei Systeme statt
drei — das war die zentrale Scoping-Entscheidung des Projekts. Ebenfalls
vorgeschlagen und noch unbestätigt: **kein Game Over**, das Schlussbild
skaliert nur mit der Leistung.

---

## 9. Stand 23.12. abends: gemalte Kulissen und gezeichneter Ferdi

**Ferdi-Sprites** (`render/ferdiSprite.ts`, Daten aus `art/tools/sprites_export.py`):
Limited Animation, nie interpoliert. Übergänge:
- Rennen ist an `walkPhase` gekoppelt (ein Schritt = π). Die Schrittlänge wächst
  mit dem Tempo (58 → 98 px), damit Zyklus und Schrittgeräusch zum gezeichneten
  Timing passen. Vorher lief der Zyklus mit ~57 Zeichnungen/s.
- Sprung: Absprung 0,07 s, danach wählt `vy` das Bild (2/3 steigen, 4 Scheitel,
  5 fallen). Landung je nach Härte: 7 (tief) → 6, beim Weiterrennen nur 6.
- Kurzer Bodenverlust bergab (< 0,09 s, `vy ≥ 0`) zählt nicht als Sprung.
- Idle startet beim Stehenbleiben bei Zeichnung 1.
- Ohne gezeichnetes `walk` bleibt Ferdi bei langsamer Torkel-Drift im Idle
  (Schwelle gait 0,4, mit Hysterese). Sobald `walk` da ist, Schwelle 0,12.
  Gehen vs. Rennen: gait < 0,9.

**Kulissen** (`art/tools/kulissen.py` → `public/kulissen/*.webp`,
`render/kulissen.json`, gezeichnet in `render/props.ts`): Zuhause nach Foto
(Winter: Magnolie kahl, Fichte mit Lichterkette, Stern) und Diyaro mit Logo.
1 m = 40 Einheiten, 2 px je Einheit, Kuwahara 3–4 px. Marker (Fenster, Lampen,
Theke, Schild) kommen aus Blender; darauf sitzen im Spiel Glühen, Funkeln und
der animierte Dönermann mit Spieß. Ohne geladene Bilder fallen die alten
prozeduralen Props ein. Die Kamera schaut am Ziel höher (`updateCamera`), damit
das Haus ganz ins Bild passt.

Neu rendern: `art/tools/4_ins_spiel.cmd kulissen`.
Private Fotos liegen in `art/referenz/` und sind per `.gitignore` ausgenommen.

---

## 10. Stand 23.12. nachts: Garage, Baggersee, Mixamo-Figuren

- **Garage:** Ferdi geht durch das halb offene Garagentor ins Haus, nicht mehr durch die Haustür
  (`kulissen.py`, Marker `garage`).
- **Kirche entfernt** aus der gemalten Horizont-Ebene (`hintergrund_ferne.py`) und aus dem
  prozeduralen Ersatz. `CAM_MAX` = 6150, weil das Level jetzt bis `endX` 6610 geht.
  Alle vier Ebenen wurden neu gerendert. **Wird das Level länger, `CAM_MAX` anpassen und die
  Ebenen neu rendern**, sonst laufen sie rechts leer.
- **Döner-Bug:** `orderProgress` wird nach dem Bestellen auf 0 gesetzt. Vorher blieb der volle
  Ring für immer über Ferdi stehen.
- **Baggersee** (neue Herausforderung zwischen Weide und Zuhause, alle Werte in `LEVEL`):
  - Hügel 4560–5130 (112 hoch, oben flach 4800–4880), Uferkante 5150, See bis 5800
    (`waterY` 452, Grund 610), danach Kiesstrand auf Bootshöhe. Zuhause bei 6600, `doorX` 6310.
  - **Schwung** (`player.boost`): Rennend bergab (Gefälle > 0,15) lädt er bis 1, das gibt bis
    zu +45 % Renntempo. In der Luft bleibt er erhalten, am Boden ohne Gefälle verfliegt er.
    Bergab klebt Ferdi jetzt am Boden (< 14 px).
  - **Boot** (`BOAT`, ein beweglicher Eintrag in `SOLIDS`): Deck 8 über dem Wasser, linke Kante
    205 vor der Uferkante. Ohne Schwung reicht der Sprung bis ~180, mit Schwung bis ~250.
    Steht Ferdi drauf, fährt es los (95 px/s) und nimmt ihn mit bis an den Strand.
  - Im Wasser (`inLake` und Füße > waterY + 10) wird Modus `sinking` aktiv: Ferdi geht unter,
    die Blende kommt, Neustart oben auf dem Hügel (`lakeRespawnX` 4840), das Boot geht zurück.
    Ab dem zweiten Fehlversuch kommt ein deutlicherer Hinweis.
- **Bagger** im Hintergrund nach Foto (`Bagger.png`): Kulisse `bagger` in `kulissen.py` mit
  eigenem Maßstab `m=18` (statt 40). Er wird vor dem Boden gezeichnet und zieht mit
  Parallax 0,35 vorbei. Warnlichter blinken über die Marker `warn1`/`warn2`.

Neu rendern: `blender -b --factory-startup -P art/tools/kulissen.py -- bagger`.

**Nachtrag:** Mixamo-Nebenfiguren (Tänzer im Zelt, Dönermann) wurden ausprobiert und auf Wunsch
wieder komplett entfernt. Es bleiben die einfachen prozeduralen Silhouetten (`props.ts`).
Das Schloss auf dem Berg ist ebenfalls entfernt. Ortsschild = Ortsausgangstafel
(oben Pattensen 3 km, unten Scharmbeck durchgestrichen), Texte in `story.ts` → `SIGN`.

Das Ortsschild steht jetzt hinter Diyaro (x 2110), der Strommast ist auf 2195 gerückt.

---

## 11. Stand 2026-12-24 und Plan für Akt 2: das Küchenspiel

**Akt 1 ist fertig.** Der Nutzer überarbeitet die Texte noch selbst (`src/game/story.ts`:
`BEATS`, `HINTS`, `SIGN`, Ende-Texte).

**Morgen (2026-12-25): Akt 2 = das Küchenspiel.** Bisher steht nur das alte Konzept:
Familienessen kochen, Stress-Minispiel, am Ende sitzen alle glücklich am Tisch.
Akt 1 endet damit, dass Ferdi durch die Garage ins Haus geht (Küchenlicht brennt),
und genau dort setzt die Küche an.

Vor dem Implementieren mit dem Nutzer klären:
- Ablauf: Was kocht Ferdi, wer ist in der Küche, wie sieht der Stress aus
  (Bestellungen/Timer, Zutaten fangen, Töpfe jonglieren …), wie gewinnt/verliert man?
- Stil: Pixel-Art (alte Festlegung für Akt 2/3) oder gemalt wie Akt 1?
- Ansicht: Seitenansicht mit dem Physikkern von Akt 1 oder eine eigene feste Küchenszene?

Technisch anzupassen, sobald Akt 2 steht:
- Die Überleitung am Ende von Akt 1 heißt noch `next: "Akt 2 — Der Garten"` (`story.ts`).
- In `README.md` ist Akt 2 noch als "Der Garten" beschrieben.
- Akt-Übergang und Szenenwechsel gibt es noch nicht. Gebraucht werden ein Szenen-/Akt-Umschalter
  in `main.ts` und eventuell ein Speicherstand über `localStorage` (siehe Abschnitt 7).
- Deadline: Geschenk zu Weihnachten, also knapp. Lieber klein und rund als groß und halb.

---

## 12. Stand 2026-12-24: Akt 2 "Drei Gänge" ist spielbar

Entscheidungen des Nutzers: Pixel-Art, drei schicke vegane Gänge, alle stören. Ferdi bekommt
das Spiel erst mit fertigem Akt 2.

**Dateien**
- `game/storyKitchen.ts`: alle Texte, Menü und Aussehen der Figuren (`LOOKS`). Hier personalisieren.
- `game/kitchen.ts`: reine Spiellogik ohne Browser, Balance in `LEVELS`.
- `game/act2.ts`: Ablauf (title → card → cook → served → table → end), Eingaben, Anzeigen, Musik.
- `render/kitchen.ts`: Pixel-Art aus Rechtecken. `core/pixel.ts`: Pixel-Leinwand und eigene Schrift
  (nur Zeichen aus `FONT_BLOCKS`, neue Sonderzeichen dort ergänzen).

**Regeln**
- Drei Stationen, Balken roh → grün → verbrannt, im grünen Bereich antippen. Verbrannt = Schritt neu.
- Claudi: Flecken wegtippen. Kira heizt hoch (1,8-fach), Nina dreht zurück (-0,5-fach): antippen.
  Claus: 1,3 s gedrückt halten, solange geht nichts anderes; ignoriert = 2 s Stromausfall.
- Stress 100 = 3 s Durchatmen, die Familie geht. Kein Game Over, 1 bis 3 Sterne je Gang.

**Technik**
- `main.ts` schaltet die Akte um und merkt sich den Akt in `localStorage` (`becoming-ferdi-akt`).
- Mindestens 284 × 160 Spielpixel, ganzzahlig skaliert. x-Positionen immer relativ zur Bildmitte.
- Testhilfen: `?akt=2`, `?akt=2&gang=1..3`, `gang=4` = Tisch. Balance-Bot:
  `node art/tools/kueche_test.ts`.

**Geprüft** per Edge mit Handy-Emulation (844×390, 667×320, 932×380, 1024×768), inklusive Übergang
aus Akt 1. **Nicht geprüft:** echtes Handy, Ton auf iPhone. Das Aussehen der Familie (`LOOKS`) stammt vom Nutzer, die Sprüche sind erfunden.

### Nachtrag 2026-12-24: Figuren, Stromausfall, offene Punkte

**Online** unter https://matsnau.github.io/BecomingFerdi/ (Commit `1ea2c6d`). Jeder Push auf `main`
veröffentlicht automatisch.

**Aussehen nach Angaben des Nutzers** (`LOOKS` in `storyKitchen.ts`):
- Ferdi: größer und kräftiger (`wide: 3`, `tall: 4`), nur in Akt 2. Die Zeichnungen in Akt 1 sind
  unverändert.
- Claudi: blonder Bob, etwas korpulenter, weinrote Brille, älter.
- Kira: blonder Bob, schlank und groß.
- Nina: braune, mittellange Haare, schwarze Brille.
- Claus: kurze braune Haare wie Ferdi, älter.
- Felder: `wide` = Pixel breiter je Seite, `tall` = Pixel größer, `glasses` = Gestellfarbe,
  `grey` = graue Strähnen plus Falten.

**Claus wird ignoriert:** Nach 9 s geht er, 2 s Dunkelheit (`DARK_SECONDS`, vorher 4), Garen dabei
halb so schnell, Stress +10, kleiner Sternabzug.

**Offen**
- Auf einem echten Handy mit Ton durchspielen, auch auf einem iPhone.
- Texte von Akt 1 überarbeitet der Nutzer selbst. Sprüche der Familie in Akt 2 sind erfunden,
  echte Sprüche gern in `FAMILY_LINES` und `TABLE_LINES` eintragen.
- Ideen, nicht entschieden: Ferdi auch in Akt 1 größer und breiter darstellen; es rumst in der
  Garage und macht neue Flecken; Claus sagt am Tisch etwas anderes, wenn man ihn hängen ließ.

---

## 13. Stand 2026-12-25: Life of Ferdi, neue Schrift, Übergang, Küche nach Foto

- **Titel** heißt jetzt "Life of Ferdi". Logo: `art/vorlage/logo_life_of_ferdi.png` → `art/tools/logo.py`
  → `public/logo.webp`. Repo, URL und `localStorage`-Schlüssel heißen weiter BecomingFerdi.
- **Schrift "Ferdi Block"** für alle Texte: selbst gebaut im Stil des Logos (`art/tools/schrift.py`,
  braucht fonttools, brotli, skia-pathops). "Pricedown" (GTA) darf laut Lizenz nicht ohne Weblizenz
  eingebettet werden. Neue Sonderzeichen in `schrift.py` ergänzen. `main.ts` startet erst, wenn sie geladen ist.
- **`PixelCanvas`** hat jetzt volle Geräteauflösung und einen skalierten Kontext: Rechtecke liegen weiter
  auf dem Pixelraster, Text ist scharf. Die alte Bitmap-Schrift ist weg.
- **Übergang ohne Schnitt:** Garagentor geht auf, Ferdi geht hinein, Tor zu (`act1.ts`, `ENTER`), Bild
  verpixelt (`mosaic`), Akt 2 übernimmt das letzte Bild und beginnt im Modus `intro`: Pixelhaus
  (`render/pixelHouse.ts`), Sonnenaufgang, Text (`END` in `story.ts`), Zoom ins Küchenfenster.
  Zeiten in `INTRO` (`act2.ts`), Tippen überspringt. Testhilfe: `?akt=2&gang=0`, ab Garage `?x=6130`.
- In der Garage wird Ferdis Position festgehalten (`inGarage`), sonst treibt ihn der Restrausch hinaus
  und der Übergang hängt.
- **Küche und Esszimmer** nach Fotos des Nutzers (`render/kitchen.ts`). Hinter dem Küchenfenster wird es
  mit jedem Gang heller, am Tisch ist Tag.
- **Claudi und Claus:** keine grauen Haare mehr, nur zarte Lachfältchen (`mature` statt `grey`).
- Geprüft per Edge-Emulation (844×390, 667×320, 1024×768). Weiter offen: echtes Handy, iPhone-Ton.

### Nachtrag 2026-12-25: echtes Menü, ruhiger Schluss

- Gänge: Pilztatar auf Brioche / Gebrannter Lauch mit Haselnuss-Beurre-blanc und Miso-Kürbis-Püree /
  Geschmorter Knollensellerie auf Kartoffelpüree, glasierte Möhren, Rotkohl und Kürbis-Shiitake. Kein Dessert.
  Anzahl der Schritte je Station unverändert (4/5/5), die Balance bleibt also gleich.
- Schlussbild ohne Sprechblasen, Sterne und Rauch: alle sitzen glücklich am Tisch, drei Zeilen aus `FINALE`.
  `TABLE_LINES` und der Modus `end` sind entfallen.

### Nachtrag 2026-12-25: Partymusik

- Vor der Zeltdisco läuft `public/musik/party.mp3` als Schleife (32 Takte, Refrain bis Refrain), erzeugt mit
  `art/tools/partymusik.py`. Lautstärke und Tiefpass hängen an `tentIntensity`: voll bis x 280, still ab x 1550.
- Die Datei steht in `.gitignore` (geschützter Song, öffentliches Repo). Fehlt sie, spielt der alte Synth-Bass.
