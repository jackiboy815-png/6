-- Einstellungen für "Die letzte Insel". Alle Zahlen zum Anpassen stehen hier.
-- Der Server prüft alles. Der Client zeigt nur an, was der Server ihm sagt.
local Config = {}

Config.Name = "Die letzte Insel"

-- Runde und Lobby
Config.MinPlayers = 2            -- ab so vielen Spielern startet der Countdown (zum Alleintesten auf 1 setzen)
Config.LobbyCountdown = 10       -- Sekunden bis zum Start
Config.DropSeconds = 25          -- Absprung-Phase, danach beginnt der Kampf
Config.MatchSeconds = 900        -- Obergrenze der Kampfphase
Config.WinnerSeconds = 8         -- Siegerbild, danach nächste Runde
Config.RespawnLobbySeconds = 3   -- Wartezeit, bis man in der Lobby neu erscheint

-- Insel
Config.Island = {
	Size = 400,                  -- Kantenlänge (Studs)
	Trees = 70,
	Rocks = 45,
	Houses = 9,                  -- höchstens 9 (Raster 3x3)
	ChestsOutside = 28,
	ChestsPerHouse = 2,
	DropHeight = 260,            -- Höhe des Absprungs
	SpawnPoints = 40,            -- Absprungpunkte (mehr als Spieler)
	AbyssDepth = 60,             -- Abgrund unter dem Meer: wer hineinfällt, scheidet aus
}

-- Spieler
Config.Player = {
	MaxHealth = 100,
	MaxShield = 100,
	WalkSpeed = 16,
	SprintSpeed = 24,
	PickupRange = 12,            -- Studs: wie nah man an Kiste oder Beute stehen muss
	InventorySlots = 2,          -- Waffen-Slots
	BuildCooldown = 0.25,        -- Sekunden zwischen zwei Bauteilen
}

-- Gleiten beim Absprung und mit gehaltener Leertaste
Config.Glide = {
	FallSpeed = 26,              -- maximale Sinkgeschwindigkeit (Studs/s)
	MoveSpeed = 60,              -- Geschwindigkeit seitlich beim Gleiten
}

-- Waffen. Damage pro Treffer, FireRate in Sekunden, Spread in Grad, Pellets = Schrotkugeln.
Config.HeadshotMultiplier = 2

Config.AmmoMax = { light = 240, heavy = 150, shells = 60, sniper = 40 }
Config.AmmoNames = {
	light = "Leichte Munition",
	heavy = "Schwere Munition",
	shells = "Schrotpatronen",
	sniper = "Präzisionsmunition",
}

Config.Weapons = {
	pistol = {
		Name = "Pistole", Ammo = "light", Damage = 18, FireRate = 0.25, Mag = 12, ReloadTime = 1.3,
		Range = 350, Spread = 1.2, Pellets = 1, Auto = false, Color = Color3.fromRGB(235, 235, 240),
	},
	smg = {
		Name = "Maschinenpistole", Ammo = "light", Damage = 11, FireRate = 0.09, Mag = 30, ReloadTime = 1.6,
		Range = 220, Spread = 2.5, Pellets = 1, Auto = true, Color = Color3.fromRGB(255, 200, 70),
	},
	rifle = {
		Name = "Sturmgewehr", Ammo = "heavy", Damage = 27, FireRate = 0.15, Mag = 30, ReloadTime = 2.1,
		Range = 450, Spread = 1.6, Pellets = 1, Auto = true, Color = Color3.fromRGB(80, 160, 255),
	},
	shotgun = {
		Name = "Schrotflinte", Ammo = "shells", Damage = 12, FireRate = 0.9, Mag = 5, ReloadTime = 2.7,
		Range = 90, Spread = 6, Pellets = 7, Auto = false, Color = Color3.fromRGB(190, 110, 255),
	},
	sniper = {
		Name = "Scharfschützengewehr", Ammo = "sniper", Damage = 90, FireRate = 1.5, Mag = 5, ReloadTime = 3.0,
		Range = 1200, Spread = 0.2, Pellets = 1, Auto = false, Color = Color3.fromRGB(255, 190, 60),
	},
}

-- Verbrauchsgüter. Kind: "heal" heilt Leben, "shield" gibt Schild. Stack = wie viele man tragen kann.
Config.Items = {
	medkit = { Name = "Medkit", Kind = "heal", Amount = 100, Cap = 100, Stack = 3, Color = Color3.fromRGB(255, 90, 120) },
	bandage = { Name = "Verband", Kind = "heal", Amount = 25, Cap = 75, Stack = 10, Color = Color3.fromRGB(245, 245, 245) },
	shieldpot = { Name = "Schildtrank", Kind = "shield", Amount = 50, Cap = 100, Stack = 4, Color = Color3.fromRGB(90, 200, 255) },
}

-- Baumaterial und Bauteile
Config.Materials = {
	Max = 500,
	PickupAmount = 40,           -- Material in einer Kiste oder Beute
	Grid = 8,                    -- Bauraster (Studs)
	MaxDistance = 30,            -- wie weit man bauen kann
	Cost = { Wand = 10, Boden = 10, Rampe = 10 },
	Health = { Wand = 150, Boden = 120, Rampe = 110 },
	Colors = {
		Wand = Color3.fromRGB(200, 160, 110),
		Boden = Color3.fromRGB(150, 100, 60),
		Rampe = Color3.fromRGB(180, 130, 80),
	},
}

-- Kisten: so viele Ziehungen aus der Beutetabelle. Gewicht = wie oft etwas kommt.
Config.ChestRolls = 3
Config.LootTable = {
	{ Kind = "weapon", Id = "pistol", Amount = 1, Weight = 18 },
	{ Kind = "weapon", Id = "smg", Amount = 1, Weight = 16 },
	{ Kind = "weapon", Id = "rifle", Amount = 1, Weight = 15 },
	{ Kind = "weapon", Id = "shotgun", Amount = 1, Weight = 9 },
	{ Kind = "weapon", Id = "sniper", Amount = 1, Weight = 5 },
	{ Kind = "ammo", Id = "light", Amount = 30, Weight = 14 },
	{ Kind = "ammo", Id = "heavy", Amount = 20, Weight = 10 },
	{ Kind = "ammo", Id = "shells", Amount = 8, Weight = 7 },
	{ Kind = "ammo", Id = "sniper", Amount = 5, Weight = 4 },
	{ Kind = "item", Id = "medkit", Amount = 1, Weight = 5 },
	{ Kind = "item", Id = "bandage", Amount = 2, Weight = 10 },
	{ Kind = "item", Id = "shieldpot", Amount = 1, Weight = 7 },
	{ Kind = "materials", Amount = 40, Weight = 8 },
}

-- Beute am Boden verschwindet nach so vielen Sekunden
Config.Drops = { Lifetime = 90 }

-- Der Nebelring. Start = Anfangsradius. Jede Phase: Wait = Pause, dann zieht er sich
-- in ShrinkSeconds auf Radius zusammen. Dps = Schaden pro Sekunde außerhalb.
Config.Storm = {
	Start = 330,
	ShrinkSeconds = 25,
	TickSeconds = 1,
	Phases = {
		{ Wait = 45, Radius = 150, Dps = 1 },
		{ Wait = 35, Radius = 80, Dps = 3 },
		{ Wait = 30, Radius = 35, Dps = 6 },
		{ Wait = 25, Radius = 10, Dps = 12 },
	},
}

-- Netzwerk: nur diese Namen gibt es. Der Server legt sie an, der Client nutzt sie.
Config.RemoteNames = {
	"Fire", "Reload", "SelectSlot", "Use", "Build",         -- Client -> Server (Anfragen)
	"Stats", "Notice", "KillFeed", "Hit", "Fx", "Zone", "Match", -- Server -> Client (Anzeige)
}

-- Anfragen pro Sekunde und kurzer Vorrat pro Spieler (siehe Net.lua)
Config.RateLimits = {
	Fire = { 15, 8 },
	Reload = { 2, 2 },
	SelectSlot = { 6, 6 },
	Use = { 4, 4 },
	Build = { 4, 4 },
}

-- Sounds: Platzhalter aus den Standard-Sounds von Roblox. Eigene IDs kann man hier eintragen.
Config.Sounds = {
	Shot = "rbxasset://sounds/bang.wav",
	Win = "rbxasset://sounds/victory.wav",
}

Config.Colors = {
	Ground = Color3.fromRGB(96, 170, 84),
	Sea = Color3.fromRGB(40, 120, 200),
	Storm = Color3.fromRGB(150, 70, 230),
	Wall = Color3.fromRGB(230, 200, 150),
	Roof = Color3.fromRGB(120, 60, 50),
}

return Config
