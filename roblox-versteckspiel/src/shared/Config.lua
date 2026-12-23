-- Zentrale Einstellungen für "Versteckspiel mit Lilly".
-- Alles Wichtige steht hier, damit du Schwierigkeit, Tempo und Sounds leicht anpassen kannst.
local Config = {}

Config.GameName = "Versteckspiel mit Lilly"

-- Haus
Config.TileSize = 12          -- Größe einer Kachel aus dem Grundriss (in Studs)
Config.WallHeight = 14        -- Höhe der Wände

-- Runde
Config.CountSeconds = 12      -- Lilly zählt zu Beginn so lange
Config.RecountSeconds = 7     -- Nach einem Fang zählt sie kürzer neu
Config.EyesNeeded = 4         -- Knopfaugen, damit die Haustür aufgeht
Config.RoundResetSeconds = 12 -- Pause nach dem Ende einer Runde
Config.WatchWindow = 0.7      -- Sekunden, in denen ein Blick auf Lilly zählt

-- Lilly
Config.Lilly = {
	WalkSpeed = 13,           -- beim Umherlaufen
	ChaseSpeed = 17,          -- beim Jagen
	DetectRange = 46,         -- ab dieser Entfernung sieht sie dich (mit freier Sicht)
	CatchRange = 4.5,         -- so nah muss sie kommen, um dich zu fangen
	StunSeconds = 1.8,        -- Taschenlampe im Gesicht: so lange bleibt sie stehen
	StunCooldown = 9,         -- danach kann man sie wieder blenden
	HideCheckRange = 9,       -- so nah an einem Schrank prüft sie, ob jemand drin ist
	HideFindChance = 0.45,    -- Chance, dass sie den Schrank öffnet
	HideCheckCooldown = 2.5,  -- Sekunden zwischen zwei Prüfungen
}

-- Spieler
Config.Player = {
	WalkSpeed = 14,
	SprintSpeed = 22,
	StaminaMax = 100,
	StaminaDrain = 24,        -- pro Sekunde beim Rennen
	StaminaRegen = 14,        -- pro Sekunde beim Ruhen
	BatteryMax = 100,
	BatteryDrain = 1.1,       -- pro Sekunde mit eingeschalteter Taschenlampe
	FlashRange = 40,
	FlashAngle = 50,
}

-- Sounds. Das sind Platzhalter aus den Standard-Sounds von Roblox.
-- Eigene Sounds (z. B. echtes Kinderlachen, Herzschlag, Türknarren) kannst du hier eintragen.
Config.Sounds = {
	Scare = "rbxasset://sounds/bang.wav",
	Giggle = "rbxasset://sounds/uuhhh.mp3",
	Heart = "rbxasset://sounds/hit.wav",
	Stun = "rbxasset://sounds/swoosh.wav",
	Collect = "rbxasset://sounds/button.wav",
	Ping = "rbxasset://sounds/electronicpingshort.wav",
	Win = "rbxasset://sounds/victory.wav",
	Unlock = "rbxasset://sounds/snap.wav",
}

Config.Colors = {
	Lamp = Color3.fromRGB(255, 214, 160),
	Eye = Color3.fromRGB(255, 240, 170),
	Exit = Color3.fromRGB(255, 70, 60),
	ExitOpen = Color3.fromRGB(90, 255, 130),
}

return Config
