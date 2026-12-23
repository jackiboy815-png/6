# Horrorhaus für Roblox Studio

![Vorschau](vorschau.png)
![Monster](monster.png)

Die Bilder sind außerhalb von Roblox gerendert. In Studio sehen Licht, Materialien und Schrift anders aus.

## Öffnen

`HorrorHaus.rbxl` enthält alles: Map, Monster, Licht und Skripte. Herunterladen, doppelklicken
(oder in Studio **File > Open from File**) und mit **F5** testen.

## Steuerung

- **E**: Türen öffnen und schließen
- **F**: Taschenlampe an und aus (auf dem Handy der Knopf „Licht“)

## Das Monster

- Startet nach 20 Sekunden im Keller und streift durchs ganze Haus.
- Sieht Spieler vor sich, hört Schritte in der Nähe und öffnet Türen.
- Verlässt das Haus nie. Im Garten ist man sicher.
- Flackern die Lampen stark, ist es in der Nähe.

Tempo, Sichtweite usw. stehen oben im Skript `ServerScriptService > Monster`.

## HorrorHaus.luau

Das Bauskript hinter der Datei. Wird nur gebraucht, um die Map in ein anderes Projekt einzubauen:
Inhalt in die Command Bar von Studio einfügen. Es ersetzt dort `Baseplate`, `SpawnLocation`,
Himmel und Effekte in `Lighting` sowie einen früheren Bau.
