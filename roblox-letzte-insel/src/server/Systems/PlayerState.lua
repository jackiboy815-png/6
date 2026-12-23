-- Zustand jedes Spielers: Waffen, Munition, Items, Material und Schild.
-- Jede Änderung läuft über dieses Modul. Der Client bekommt nur eine Kopie (Stats).
local Players = game:GetService("Players")

local PlayerState = {}

local config
local rules
local net
local states = {} -- [Player] = Zustand

local function newState(player)
	local ammo, items = {}, {}
	for id in pairs(config.AmmoMax) do
		ammo[id] = 0
	end
	for id in pairs(config.Items) do
		items[id] = 0
	end
	return {
		Player = player,
		InMatch = false,   -- nimmt an dieser Runde teil
		Alive = false,     -- lebt in der laufenden Runde
		Out = false,       -- ist ausgeschieden
		Kills = 0,
		Placement = 0,
		Slots = {},        -- [1..n] = { Id, Mag } oder nil
		Selected = 1,
		Ammo = ammo,
		Items = items,
		Materials = 0,
		Shield = 0,
		Reloading = false,
		Spawning = false,  -- true, solange die Figur gerade neu geladen wird
		LastShot = 0,
		LastBuild = 0,
		LastAttacker = nil, -- Zustand des letzten Angreifers
		LastWeapon = nil,   -- Waffenname oder Ursache (z.B. "Der Nebel")
		LastHitAt = 0,
	}
end

function PlayerState.init(ctx)
	config = ctx.Config
	rules = ctx.Rules
	net = ctx.Net
	for _, p in ipairs(Players:GetPlayers()) do
		states[p] = newState(p)
	end
	Players.PlayerAdded:Connect(function(p)
		states[p] = newState(p)
	end)
end

function PlayerState.get(player)
	return states[player]
end

function PlayerState.remove(player)
	states[player] = nil
end

function PlayerState.each(fn)
	for _, state in pairs(states) do
		fn(state)
	end
end

function PlayerState.humanoidOf(player)
	local char = player.Character
	return char and char:FindFirstChildOfClass("Humanoid")
end

function PlayerState.notice(state, text, kind)
	net.send(state.Player, "Notice", text, kind or "info")
end

-- Setzt alles zurück, außer dem Spielerobjekt selbst.
function PlayerState.reset(state)
	state.InMatch = false
	state.Alive = false
	state.Out = false
	state.Kills = 0
	state.Placement = 0
	state.Slots = {}
	state.Selected = 1
	for id in pairs(state.Ammo) do
		state.Ammo[id] = 0
	end
	for id in pairs(state.Items) do
		state.Items[id] = 0
	end
	state.Materials = 0
	state.Shield = 0
	state.Reloading = false
	state.LastAttacker = nil
	state.LastWeapon = nil
end

local function slotInfo(state, slot)
	local def = config.Weapons[slot.Id]
	return {
		Id = slot.Id,
		Name = def.Name,
		Ammo = def.Ammo,
		Mag = slot.Mag,
		MagSize = def.Mag,
		Auto = def.Auto,
		FireRate = def.FireRate,
	}
end

-- Schickt dem Spieler den aktuellen Stand. Wird nach jeder Änderung aufgerufen.
function PlayerState.push(state)
	local slots = {}
	for i = 1, config.Player.InventorySlots do
		local slot = state.Slots[i]
		if slot then
			slots[i] = slotInfo(state, slot)
		else
			slots[i] = false
		end
	end
	local ammo, items = {}, {}
	for id, n in pairs(state.Ammo) do
		ammo[id] = n
	end
	for id, n in pairs(state.Items) do
		items[id] = n
	end
	net.send(state.Player, "Stats", {
		Slots = slots,
		Selected = state.Selected,
		Ammo = ammo,
		Items = items,
		Materials = state.Materials,
		Shield = state.Shield,
		Kills = state.Kills,
		Alive = state.Alive,
		Out = state.Out,
		Placement = state.Placement,
	})
end

-- Nimmt einen Gegenstand auf. Gibt zurück, was nicht mehr passt (der Aufrufer legt es am Boden ab).
function PlayerState.grant(state, item)
	if item.Kind == "weapon" then
		local def = config.Weapons[item.Id]
		if not def then
			return nil
		end
		local mag = item.Mag or def.Mag
		-- Dieselbe Waffe schon dabei: das Magazin wird zu Munition.
		for i = 1, config.Player.InventorySlots do
			local slot = state.Slots[i]
			if slot and slot.Id == item.Id then
				local count, rest = rules.stack(state.Ammo[def.Ammo], mag, config.AmmoMax[def.Ammo])
				state.Ammo[def.Ammo] = count
				if rest > 0 then
					return { Kind = "ammo", Id = def.Ammo, Amount = rest }
				end
				return nil
			end
		end
		local idx = rules.pickSlot(state.Slots, config.Player.InventorySlots, state.Selected)
		local old = state.Slots[idx]
		state.Slots[idx] = { Id = item.Id, Mag = mag }
		state.Selected = idx
		if old then
			return { Kind = "weapon", Id = old.Id, Amount = 1, Mag = old.Mag }
		end
		return nil
	elseif item.Kind == "ammo" then
		local max = config.AmmoMax[item.Id]
		if not max then
			return nil
		end
		local count, rest = rules.stack(state.Ammo[item.Id], item.Amount, max)
		state.Ammo[item.Id] = count
		if rest > 0 then
			return { Kind = "ammo", Id = item.Id, Amount = rest }
		end
		return nil
	elseif item.Kind == "item" then
		local def = config.Items[item.Id]
		if not def then
			return nil
		end
		local count, rest = rules.stack(state.Items[item.Id], item.Amount, def.Stack)
		state.Items[item.Id] = count
		if rest > 0 then
			return { Kind = "item", Id = item.Id, Amount = rest }
		end
		return nil
	elseif item.Kind == "materials" then
		local count, rest = rules.stack(state.Materials, item.Amount, config.Materials.Max)
		state.Materials = count
		if rest > 0 then
			return { Kind = "materials", Amount = rest }
		end
		return nil
	end
	return nil
end

-- Benutzt ein Item (Heilung oder Schild). Gibt true zurück, wenn es verbraucht wurde.
function PlayerState.useItem(state, id)
	local def = config.Items[id]
	if not def or state.Items[id] <= 0 then
		return false
	end
	if def.Kind == "heal" then
		local hum = PlayerState.humanoidOf(state.Player)
		if not hum or hum.Health <= 0 or hum.Health >= def.Cap then
			return false
		end
		hum.Health = rules.heal(hum.Health, def.Amount, def.Cap)
	elseif def.Kind == "shield" then
		if state.Shield >= config.Player.MaxShield then
			return false
		end
		state.Shield = math.min(config.Player.MaxShield, state.Shield + def.Amount)
	else
		return false
	end
	state.Items[id] = state.Items[id] - 1
	PlayerState.push(state)
	return true
end

-- Schaden: erst das Schild, dann die Gesundheit. attacker ist ein Zustand oder nil (z.B. Nebel).
function PlayerState.takeDamage(state, amount, attacker, cause)
	local hum = PlayerState.humanoidOf(state.Player)
	if not hum or hum.Health <= 0 or not state.Alive then
		return false
	end
	local rest
	state.Shield, rest = rules.absorb(state.Shield, amount)
	state.LastAttacker = attacker
	state.LastWeapon = cause
	state.LastHitAt = os.clock()
	if rest > 0 then
		hum:TakeDamage(rest)
	end
	PlayerState.push(state)
	return true
end

-- Tod durch Ursache ohne Angreifer (Abgrund). Der Humanoid stirbt dann von selbst.
function PlayerState.kill(state, cause)
	local hum = PlayerState.humanoidOf(state.Player)
	if not hum or hum.Health <= 0 then
		return
	end
	state.LastAttacker = nil
	state.LastWeapon = cause
	state.LastHitAt = os.clock()
	hum.Health = 0
end

-- Alles, was der Spieler besitzt, als Liste von Beute. Leert das Inventar.
function PlayerState.takeAll(state)
	local list = {}
	for i = 1, config.Player.InventorySlots do
		local slot = state.Slots[i]
		if slot then
			list[#list + 1] = { Kind = "weapon", Id = slot.Id, Amount = 1, Mag = slot.Mag }
		end
		state.Slots[i] = nil
	end
	for id, n in pairs(state.Ammo) do
		if n > 0 then
			list[#list + 1] = { Kind = "ammo", Id = id, Amount = n }
			state.Ammo[id] = 0
		end
	end
	for id, n in pairs(state.Items) do
		if n > 0 then
			list[#list + 1] = { Kind = "item", Id = id, Amount = n }
			state.Items[id] = 0
		end
	end
	if state.Materials > 0 then
		list[#list + 1] = { Kind = "materials", Amount = state.Materials }
		state.Materials = 0
	end
	state.Selected = 1
	return list
end

return PlayerState
