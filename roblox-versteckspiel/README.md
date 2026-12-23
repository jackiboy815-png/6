# Versteckspiel mit Lilly – Roblox-Horrorspiel

Ein Horror-Versteckspiel für 1 bis 8 Spieler. Lilly, ein kleines Mädchen mit Puppe, zählt bis 12.
Dann sucht sie dich in einem dunklen Haus. Sammle **4 Knopfaugen** aus ihrer Puppe, dann öffnet sich
die Haustür, und du musst rausrennen.

## Spielregeln

- Lilly zählt zu Beginn bis 12. Versteck dich in einem Schrank!
- Sie **bleibt stehen, solange jemand sie ansieht**. Wer wegschaut, ist in Gefahr.
- Die **Taschenlampe** blendet sie kurz. Das schenkt dir ein paar Sekunden Ruhe.
- Sie öffnet Schränke und kann dich dort finden.
- Wenn sie dich fängt, kommt ein Schreck-Moment, und du startest neu.
- Hast du alle 4 Knopfaugen, geht die Haustür auf. Wer durchkommt, gewinnt die Runde.

## Steuerung

| Taste | Aktion |
|---|---|
| **E** | In einen Schrank verstecken und wieder rauskommen |
| **F** | Taschenlampe an und aus (die Batterie wird leerer) |
| **Shift** | Rennen (die Ausdauer wird dabei weniger) |

## Projekt in Roblox Studio öffnen

**Am einfachsten:** Die fertige Datei `Versteckspiel.rbxlx` liegt in diesem Ordner. Sie öffnest du in
Roblox Studio über **Datei › Öffnen**. Nach Änderungen an den Skripten baust du sie mit
`python3 build_rbxlx.py` neu. Dafür brauchst du nur Python, kein Rojo.

Alternativ dazu ist dieses Projekt für [Rojo](https://rojo.space) gebaut. Rojo legt die Skripte an den richtigen Stellen ab.

1. **Roblox Studio** installieren (über roblox.com/create).
2. **Rojo** installieren, zum Beispiel über Rokit oder Aftman (siehe rojo.space).
3. Im Ordner dieses Projekts ausführen:
   ```
   rojo build default.project.json -o Versteckspiel.rbxlx
   ```
   Danach die Datei `Versteckspiel.rbxlx` in Studio öffnen.
   Alternativ: `rojo serve` ausführen und das Rojo-Plugin in Studio verbinden. Dann werden Änderungen live übernommen.
4. In Studio auf **Play** klicken. Mit **Test → Spieler** kannst du auch mehrere Spieler testen.

### Ohne Rojo (von Hand)

Lege die Skripte so an:

| Datei in diesem Projekt | Ort in Roblox Studio | Typ |
|---|---|---|
| `src/shared/Config.lua` | ReplicatedStorage › Shared | ModuleScript |
| `src/shared/Layout.lua` | ReplicatedStorage › Shared | ModuleScript |
| `src/server/MapBuilder.lua` | ServerScriptService › Server | ModuleScript |
| `src/server/Lilly.lua` | ServerScriptService › Server | ModuleScript |
| `src/server/GameServer.server.lua` | ServerScriptService › Server | Script |
| `src/client/ClientMain.client.lua` | StarterPlayer › StarterPlayerScripts › Client | LocalScript |

Den Ordner `Shared` in ReplicatedStorage legst du als Folder an, ebenso `Server` und `Client`.

## Anpassen

- **`src/shared/Config.lua`**: Geschwindigkeiten von Lilly und Spielern, Anzahl der Knopfaugen, Reichweite der
  Taschenlampe, Batteriedauer und die Sounds.
- **`src/shared/Layout.lua`**: der Grundriss des Hauses. Jedes Zeichen ist eine Kachel (Legende steht im Skript).
  Du kannst Räume umbauen, neue Schränke setzen oder die Knopfaugen anders verteilen.
  Wichtig: Alle Zeilen müssen gleich lang sein, und es muss genau ein Spawn `S`, ein Startpunkt `L` und eine Tür `X` geben.
- **Sounds**: Die Sounds in `Config.Sounds` sind Platzhalter aus den Standard-Sounds von Roblox. Für echte Gruselstimmung
  kannst du eigene Sounds aus dem Creator Store eintragen, zum Beispiel Kinderlachen, Herzschlag und Türknarren.
  Die IDs müssen die Form `rbxassetid://…` haben.

## Veröffentlichen

In Studio: **Datei › Auf Roblox veröffentlichen**. Danach im Creator Dashboard Name, Beschreibung, Bilder und
Altersfreigabe einstellen. Horror ist auf Roblox erlaubt, aber die Community-Richtlinien gelten. Das Schreck-Bild in diesem
Spiel ist bewusst nicht blutig.

## Was ist geprüft, was nicht

- **Geprüft:** Die Syntax aller Skripte ist geprüft. Außerdem laufen die Spiellogik (Haus bauen, Knopfaugen, Tür,
  Schränke, Lillys Zählen, Jagen und Fangen sowie der Rundenablauf) in einer Testumgebung mit nachgebauter Roblox-Schnittstelle durch.
- **Nicht geprüft:** Ein echter Lauf in **Roblox Studio** hat noch nicht stattgefunden. Grafik, Sound, Wegfindung
  und Kollisionen musst du einmal selbst ausprobieren. Bei Fehlern oder Schwierigkeiten: Schreib einfach,
  was du siehst, dann passe ich das Skript an.
- **Hinweis zur Sicherheit:** Die Blickerkennung und die Taschenlampe werden vom Gerät des Spielers gemeldet.
  Für ein Spiel mit Freunden ist das in Ordnung. Für ein öffentliches Spiel mit vielen Fremden sollte man das
  auf dem Server nachrechnen.

## Dateien

```
default.project.json            Rojo-Projekt (Zuordnung der Ordner)
src/shared/Config.lua           Einstellungen (Tempo, Anzahl, Sounds)
src/shared/Layout.lua           Grundriss des Hauses
src/server/MapBuilder.lua       baut das Haus, Schränke, Lampen, Knopfaugen, Tür
src/server/Lilly.lua            Lillys Verhalten (zählen, suchen, jagen, fangen)
src/server/GameServer.server.lua  Rundenablauf, Spieler, Knopfaugen, Ausgang
src/client/ClientMain.client.lua  Anzeige, Taschenlampe, Rennen, Herzschlag, Schreck
```
