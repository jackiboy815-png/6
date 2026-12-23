-- Einstieg des Clients. Wartet auf die Verbindungen, füllt den Zustand aus den Server-Nachrichten
-- und startet die Controller in zwei Phasen (init, dann start). Der Client entscheidet nichts Wichtiges.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local config = require(Shared:WaitForChild("Config"))
local remoteFolder = ReplicatedStorage:WaitForChild("Remotes")

local remotes = {}
for _, name in ipairs(config.RemoteNames) do
	remotes[name] = remoteFolder:WaitForChild(name)
end

-- Gemeinsamer Zustand. Nur der Server ändert die Werte, der Client zeigt sie an.
local ctx = {
	Config = config,
	Remotes = remotes,
	Rules = require(Shared:WaitForChild("Rules")),
	State = {
		Stats = { Slots = {}, Selected = 1, Ammo = {}, Items = {}, Materials = 0, Shield = 0, Kills = 0, Alive = false, Out = false, Placement = 0 },
		Match = { Phase = "Lobby", Alive = 0, Total = 0, Countdown = 0, Winner = "" },
		Zone = { Known = false, Center = Vector3.new(0, 0, 0), Radius = 9999, Dps = 0, Phase = 0, NextIn = 0, Shrinking = false },
		Gliding = false,
	},
}

remotes.Stats.OnClientEvent:Connect(function(payload)
	ctx.State.Stats = payload
end)

remotes.Match.OnClientEvent:Connect(function(phase, alive, total, countdown, winner)
	ctx.State.Match = { Phase = phase, Alive = alive, Total = total, Countdown = countdown, Winner = winner }
end)

remotes.Zone.OnClientEvent:Connect(function(center, radius, dps, phase, nextIn, shrinking)
	ctx.State.Zone = { Known = true, Center = center, Radius = radius, Dps = dps, Phase = phase, NextIn = nextIn, Shrinking = shrinking }
end)

local Controllers = script:WaitForChild("Controllers")
local order = { "Effects", "Hud", "Glide", "Input" }

local loaded = {}
for _, name in ipairs(order) do
	loaded[name] = require(Controllers:WaitForChild(name))
end
for _, name in ipairs(order) do
	if type(loaded[name].init) == "function" then
		loaded[name].init(ctx)
	end
end
for _, name in ipairs(order) do
	if type(loaded[name].start) == "function" then
		task.spawn(loaded[name].start)
	end
end
