# Die letzte Insel

Battle-Royale-Spiel für Roblox Studio. Mehrere Spieler landen über einer Insel, sammeln Waffen, Munition, Heilung und Material, bauen Deckungen und kämpfen, bis nur noch eine Person übrig ist. Der Nebelring um die Insel wird dabei immer kleiner.

Das Spiel ist eine eigene Umsetzung. Name, Insel, Waffen, Optik und Texte sind selbst erfunden. Es werden keine Figuren, Skins, Karten, Namen oder Musik aus anderen Spielen übernommen. Die Sounds sind Roblox-Standardsounds.

## Spielablauf

Eine Runde hat vier Phasen:

1. **Lobby:** Sobald mindestens 2 Spieler da sind (`Config.MinPlayers`), läuft ein Countdown von 10 Sekunden.
2. **Absprung (25 s):** Alle werden 260 Studs über der Insel abgesetzt und gleiten zu ihrem Landeplatz. Beim Absprung gleitet man automatisch.
3. **Kampf:** Waffen, Munition, Heilung und Material aus Kisten und Beute holen, Gegner ausschalten, Deckung bauen. Der Nebelring beginnt mit 330 Studs Radius und zieht sich in vier Phasen zusammen. Wer außerhalb steht, verliert Leben, und zwar in jeder Phase schneller.
4. **Ende:** Der letzte lebende Spieler gewinnt. Nach 900 Sekunden ohne Sieger endet die Runde unentschieden. Danach gibt es 8 Sekunden Siegerbild, dann beginnt eine neue Lobby.

Wer in den Abgrund unter dem Meer fällt, scheidet sofort aus.

## Steuerung

| Taste | Aktion |
|---|---|
| Linke Maustaste | Schießen (bei Automatikwaffen gedrückt halten) |
| R | Nachladen |
| 1 / 2 | Waffe aus Slot 1 / 2 wählen |
| H | Heilen: Medkit, sonst Verband |
| J | Schildtrank benutzen |
| Z / X / C | Wand / Boden / Rampe bauen |
| E | Beute aufheben, Kiste öffnen (in der Nähe) |
| Leertaste (gehalten) | Gleiten, solange man fällt |
| Linke Umschalt | Sprinten |

## Waffen

| Waffe | Munition | Schaden | Pause zwischen Schüssen | Magazin | Reichweite | Feuermodus |
|---|---|---|---|---|---|---|
| Pistole | leicht | 18 | 0,25 s | 12 | 350 | einzeln |
| Maschinenpistole | leicht | 11 | 0,09 s | 30 | 220 | Automatik |
| Sturmgewehr | schwer | 27 | 0,15 s | 30 | 450 | Automatik |
| Schrotflinte | Schrotpatronen | 12 je Kugel, 7 Kugeln | 0,9 s | 5 | 90 | einzeln |
| Scharfschützengewehr | Präzision | 90 | 1,5 s | 5 | 1200 | einzeln |

Die Reichweite ist in Studs angegeben. Kopftreffer machen doppelten Schaden.

## Gegenstände

| Gegenstand | Wirkung | Obergrenze | Stapel |
|---|---|---|---|
| Medkit | +100 Leben | 100 | 3 |
| Verband | +25 Leben | 75 | 10 |
| Schildtrank | +50 Schild | 100 | 4 |

Der Schild wird vor den Lebenspunkten verbraucht.

## Bauen und Material

- Wand, Boden und Rampe kosten je 10 Material. Das Material ist auf 500 begrenzt.
- Gebaut wird vor dir auf einem Raster von 8 Studs, höchstens 30 Studs weit.
- Bauteile haben Lebenspunkte: Wand 150, Boden 120, Rampe 110.
- Zwischen zwei Bauteilen liegen 0,25 Sekunden.

## Kisten und Beute

- Kisten stehen draußen und in den Häusern. Jede Kiste liefert drei Funde.
- Beute, die am Boden liegt, verschwindet nach 90 Sekunden.

## Öffnen und starten

**Fertige Datei:** `Die_letzte_Insel.rbxlx` in Roblox Studio öffnen (Datei › Öffnen) und starten. Die Datei enthält den Code und die Einstellungen. Die Insel und die Lobby baut der Server beim Start selbst.

**Allein testen:** In `src/shared/Config.lua` `Config.MinPlayers` auf `1` setzen und die Datei neu erzeugen (siehe unten).

**Mit mehreren Spielern:** Im Studio-Testmodus die Anzahl der Spieler auf 2 oder mehr setzen.

**Mit Rojo:** Im Projektordner `rojo serve` starten und Studio über das Rojo-Plugin mit `default.project.json` verbinden. Rojo wurde nicht getestet.

## Neu erzeugen

Nach Änderungen an den Quelldateien:

```
python3 build_rbxlx.py
```

Das erzeugt `Die_letzte_Insel.rbxlx` neu. Es braucht nur Python 3, keine weiteren Pakete.

## Aufbau

```
default.project.json   Zuordnung zu den Roblox-Diensten (Rojo)
build_rbxlx.py         erzeugt Die_letzte_Insel.rbxlx ohne Rojo
src/shared/            Config.lua (alle Zahlen), Rules.lua (Regeln ohne Roblox-Objekte)
src/server/            init.server.lua, Systems/: Net, PlayerState, Island, Pickups, Combat, Building, Zone, Match
src/client/            init.client.lua, Controllers/: Input, Glide, Effects, Hud
```

## Sicherheit

Der Server entscheidet über alles, was zählt: Schaden, Munition, Treffer, Bauen, Beute und Ausscheiden. Der Client schickt nur Wünsche, zum Beispiel die Zielrichtung. Jede Anfrage wird auf Typ, Wertebereich und Spielzustand geprüft und ist begrenzt (`Config.RateLimits`).

## Geprüft

Ohne Roblox Studio, mit einer Roblox-Attrappe außerhalb dieses Projekts:

- Syntax aller 16 Lua-Dateien: ohne Fehler.
- 66 Prüfungen der Regeln und Einstellungen: bestanden.
- Spielsimulation über 15 Runden mit zufälligem Spiel, Server-Seite: 153 Prüfungen bestanden, keine Laufzeitfehler. Dabei wurden Waffen aufgenommen, geschossen, nachgeladen, Gebäude gebaut, Gegenstände benutzt und Spieler in den Abgrund geschickt. Getestet mit zwei Spielern.
- Client-Test (Eingabe, HUD, Dauerfeuer, Sprint, Gleiten): 13 Prüfungen bestanden.
- `Die_letzte_Insel.rbxlx`: 16 Skripte, alle Quelltexte stimmen mit den Dateien überein.

Bei den Tests wurden zwei Fehler gefunden und behoben: Die Anzeige bekam nach Rundenstart und Lobby-Reset nicht den neuen Stand, und ein Spieler schied aus, wenn die alte Figur beim Neuladen starb.

## Nicht geprüft

- Ein echter Lauf in Roblox Studio. Die Attrappe nähert Roblox nur an: Strahlen sind vereinfacht, es gibt keine Physik, kein echtes Gleiten und keine echte Spielfigur.
- Optik und Spielgefühl: Gleiten, Schießen, Bauen, Nebel.
- Die Sounds (`bang.wav`, `victory.wav`) werden nicht abgespielt geprüft.
- Die Ausrichtung der Rampe (WedgePart) und des Nebelzylinders in Studio.
- Rojo.

## Bekannte Grenzen

- Bewegung, Sprint und Gleiten laufen auf dem Gerät des Spielers. Ein manipulierter Client kann damit schneller laufen oder fliegen. Schaden, Treffer und Munition bleiben beim Server.
- Keine Speicherung: Siege und Statistiken bleiben nicht erhalten (kein DataStore).
- Keine Skins, Emotes, Busse oder Minikarte.
- Die Nebelmitte liegt fest bei (0, 0, 0).
- Die Testskripte gehören nicht zum Projekt.
