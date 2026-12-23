-- Einstieg des Servers. Lädt alle Systeme und startet sie in zwei Phasen:
-- erst init (verdrahten, keine Schleifen) für alle, danach start (Schleifen) für alle.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

-- Figuren laden wir selbst (Lobby, Absprung). Roblox soll das nicht automatisch tun.
Players.CharacterAutoLoads = false

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ctx = {
	Config = require(Shared:WaitForChild("Config")),
	Rules = require(Shared:WaitForChild("Rules")),
}

local Systems = script:WaitForChild("Systems")
local order = { "Net", "PlayerState", "Island", "Pickups", "Combat", "Building", "Zone", "Match" }

for _, name in ipairs(order) do
	ctx[name] = require(Systems:WaitForChild(name))
end

for _, name in ipairs(order) do
	local system = ctx[name]
	if type(system.init) == "function" then
		system.init(ctx)
	end
end

for _, name in ipairs(order) do
	local system = ctx[name]
	if type(system.start) == "function" then
		task.spawn(system.start)
	end
end
