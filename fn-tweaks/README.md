# Fortnite: weniger Delay, mehr FPS

Reihenfolge nach Wirkung: **BIOS (RAM) → Monitor-Hz → Ingame-Settings → Skript**. Das Skript ist der kleinste Teil.

## 1. Skript (Windows)

Ordner auf den PC laden und entpacken, dann doppelklicken:

| Datei | Was passiert |
|---|---|
| `1-Check.bat` | Zeigt RAM-Takt, Monitor-Hz, BIOS-Version, Secure Boot. Ändert nichts. |
| `2-Tweaks-anwenden.bat` | Sichert die alten Werte und setzt die Tweaks. Danach neu starten. |
| `3-Rueckgaengig.bat` | Stellt alles wieder her. |

Gesetzt werden: Spielmodus an, Hintergrund-Aufnahme aus, Mausbeschleunigung aus, Transparenz aus,
schnelle GPU für Fortnite, eigener Höchstleistungs-Energieplan ohne USB-Energiesparen.
Bei Laptops und Ryzen-X3D-CPUs mit zwei CCDs (z. B. 7950X3D) bleibt der Energieplan, wie er ist.

Die Aufnahme der Xbox Game Bar ist danach aus. Wer damit clippt, nimmt NVIDIA App, AMD Adrenalin oder OBS.

## 2. BIOS

Beim Start `Entf` oder `F2` drücken. **Vorher alle Seiten mit dem Handy abfotografieren** und immer nur eine Sache ändern.
Nutzt du BitLocker/Geräteverschlüsselung, sichere zuerst den Wiederherstellungsschlüssel (account.microsoft.com/devices/recoverykey).

| Einstellung | Wert | Bringt |
|---|---|---|
| XMP (Intel) / EXPO oder DOCP (AMD) | Profil 1 | Am meisten, wenn der RAM bisher zu langsam lief. Vor allem bessere 1%-Lows. |
| Above 4G Decoding + Resizable BAR / SAM | An | Je nach GPU ein paar Prozent. Braucht UEFI-Boot (CSM aus). |
| Precision Boost Overdrive (nur AMD) | Auto oder Enabled | Wenig, dafür mehr Wärme. Nur mit guter Kühlung. |
| Lüfterkurve CPU | Früher hochdrehen | Hilft, wenn die CPU heiß wird und drosselt. |
| PCIe-Slot der GPU | Auto / x16 | Nur prüfen. |

**Anlassen:** Secure Boot, TPM 2.0 (Intel PTT / AMD fTPM) und IOMMU (Intel VT-d / AMD-Vi).
Epic verlangt alle drei für Fortnite-Turniere. Guides, die sie abschalten, sperren dich dort aus.

**Finger weg:** Spannungen von Hand, CPU-Kerne oder C-States abschalten.

- CSM nur ausschalten, wenn Windows im UEFI-Modus läuft (`msinfo32` → BIOS-Modus: UEFI). Sonst startet Windows nicht mehr.
- PC startet nach XMP/EXPO nicht? Ein paar Minuten warten (RAM-Training, vor allem DDR5). Sonst CMOS-Reset laut Mainboard-Handbuch, dann ist alles auf Standard.
- Übertakten einschließlich XMP/EXPO läuft außerhalb der CPU-Spezifikation und kann die Garantie betreffen.
- BIOS-Update nur, wenn es ein Problem löst, und nie den Strom dabei trennen.

## 3. Fortnite

| Einstellung | Wert |
|---|---|
| Fenstermodus | Vollbild |
| V-Sync | Aus |
| Rendering-Modus | Leistung (Performance) |
| Bildratenlimit | Mindestens Monitor-Hz. Einen Wert nehmen, den der PC auch im Endgame hält. |
| 3D-Auflösung | 100 %. Weniger nur, wenn die GPU am Limit ist. |
| Sichtweite | Mittel (Nah, wenn die CPU am Limit ist) |
| Schatten, Effekte, Post-Processing | Aus / Niedrig |
| Meshes | Niedrig |
| NVIDIA Reflex | An + Boost |
| Replays aufzeichnen | Alle aus |

Nach Updates ruckelt es oft ein paar Runden, weil Shader neu gebaut werden. Das ist normal.

## 4. Windows, Treiber, Hardware

- **Monitor-Hz:** Einstellungen → System → Bildschirm → Erweiterte Anzeige → höchster Wert. Kabel in die Grafikkarte, nicht ins Mainboard.
- **NVIDIA:** Energieverwaltungsmodus für Fortnite auf „Maximale Leistung bevorzugen“. **AMD:** Anti-Lag testen.
- **Maus:** 1000 Hz Polling. 4000/8000 Hz kosten CPU-Leistung und können FPS drücken.
- **Netzwerk:** LAN-Kabel statt WLAN, richtige Matchmaking-Region. Das senkt den Ping, kein Tweak ersetzt es.
- **Autostart:** Task-Manager → Autostart → Unnötiges aus. Overlays (Discord usw.) testweise aus.

**Speicherintegrität** (Kernisolierung) abschalten kann einige Prozent FPS bringen, macht Windows aber angreifbarer
und könnte mit Anti-Cheat-Regeln kollidieren. Deshalb macht das Skript es nicht.

## Bewusst nicht dabei

`TcpAckFrequency`, `NetworkThrottlingIndex`, HPET/`bcdedit`, Timer-Tools, „Debloater“, Defender aus:
bringt meist nichts Messbares oder schafft Probleme.

## Testen

Immer gleich messen: gleiche Map, FPS-Anzeige an, vorher und nachher. Wird etwas schlechter, zurücknehmen.
