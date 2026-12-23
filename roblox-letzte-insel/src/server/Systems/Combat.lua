-- Kampf: Schüsse, Treffer, Nachladen, Items benutzen. Der Client schickt nur eine Blickrichtung.
-- Ursprung, Streuung, Reichweite, Feuerrate, Schaden und Treffer entscheidet der Server.
local Players = game:GetService("Players")

local Combat = {}

local ctx
local config
local rules
local net
local playerState

-- Streuung: zufällige Abweichung innerhalb des Winkels, vom Server gewürfelt.
local function spread(dir, degrees)
	if degrees <= 0 then
		return dir
	end
	local r = math.rad(degrees)
	local cf = CFrame.lookAt(Vector3.new(0, 0, 0), dir)
		* CFrame.Angles((math.random() * 2 - 1) * r, (math.random() * 2 - 1) * r, 0)
	return cf.LookVector
end

local function rayParams(char)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { char }
	return params
end

-- Auswertung eines Treffers: Spieler oder bauliche Struktur.
local function registerHit(shooter, shooterState, result, def)
	local inst = result.Instance
	local model = inst:FindFirstAncestorOfClass("Model")
	local hum = model and model:FindFirstChildOfClass("Humanoid")
	local victim = model and Players:GetPlayerFromCharacter(model)
	if victim and hum and hum.Health > 0 then
		local vs = playerState.get(victim)
		if not vs or not vs.Alive or vs.Out then
			return
		end
		local head = inst.Name == "Head"
		local dmg = rules.damage(def.Damage, head and config.HeadshotMultiplier or 1)
		playerState.takeDamage(vs, dmg, shooterState, def.Name)
		net.send(shooter, "Hit", head, hum.Health <= 0)
		return
	end
	if inst:GetAttribute("Struktur") then
		local hp = inst:GetAttribute("Leben") - def.Damage
		if hp <= 0 then
			inst:Destroy()
		else
			inst:SetAttribute("Leben", hp)
		end
	end
end

local function onFire(player, rawDir)
	local dir = net.unitDir(rawDir)
	if not dir then
		return
	end
	local state = playerState.get(player)
	if not state or not state.Alive or state.Out or state.Reloading then
		return
	end
	if ctx.Match.phase() ~= "Fight" then
		return
	end
	local slot = state.Slots[state.Selected]
	if not slot then
		return
	end
	local def = config.Weapons[slot.Id]
	local now = os.clock()
	if now - state.LastShot < def.FireRate * 0.8 then
		return
	end
	state.LastShot = now
	if slot.Mag <= 0 then
		playerState.notice(state, "Leer! Drücke R zum Nachladen.", "warn")
		return
	end
	local char = player.Character
	local head = char and char:FindFirstChild("Head")
	if not head then
		return
	end
	slot.Mag = slot.Mag - 1
	local origin = head.Position
	local params = rayParams(char)
	for pellet = 1, def.Pellets do
		local d = spread(dir, def.Spread)
		local result = workspace:Raycast(origin, d * def.Range, params)
		local stop = origin + d * def.Range
		if result then
			stop = result.Position
			registerHit(player, state, result, def)
		end
		if pellet == 1 then
			net.sendAll("Fx", origin, stop, def.Color)
		end
	end
	playerState.push(state)
end

local function onReload(player)
	local state = playerState.get(player)
	if not state or not state.Alive or state.Out or state.Reloading then
		return
	end
	if ctx.Match.phase() ~= "Fight" then
		return
	end
	local slot = state.Slots[state.Selected]
	if not slot then
		return
	end
	local def = config.Weapons[slot.Id]
	if slot.Mag >= def.Mag then
		return
	end
	if state.Ammo[def.Ammo] <= 0 then
		playerState.notice(state, "Keine Munition für " .. def.Name .. ".", "warn")
		return
	end
	state.Reloading = true
	playerState.notice(state, "Lade nach ...", "info")
	task.delay(def.ReloadTime, function()
		state.Reloading = false
		-- Das Magazin gehört nur, wenn die Waffe noch im Slot steckt und der Spieler lebt.
		local still = false
		for i = 1, config.Player.InventorySlots do
			if state.Slots[i] == slot then
				still = true
			end
		end
		if not still or not state.Alive then
			return
		end
		local mag, left, used = rules.reload(slot.Mag, def.Mag, state.Ammo[def.Ammo])
		if used > 0 then
			slot.Mag = mag
			state.Ammo[def.Ammo] = left
		end
		playerState.push(state)
	end)
end

local function onSelect(player, index)
	if not rules.isInt(index, 1, config.Player.InventorySlots) then
		return
	end
	local state = playerState.get(player)
	if not state or state.Out then
		return
	end
	if state.Slots[index] then
		state.Selected = index
		playerState.push(state)
	end
end

local function onUse(player, itemId)
	if typeof(itemId) ~= "string" then
		return
	end
	local state = playerState.get(player)
	if not state or not state.Alive or state.Out then
		return
	end
	playerState.useItem(state, itemId)
end

function Combat.init(c)
	ctx = c
	config = c.Config
	rules = c.Rules
	net = c.Net
	playerState = c.PlayerState
	net.on("Fire", onFire)
	net.on("Reload", onReload)
	net.on("SelectSlot", onSelect)
	net.on("Use", onUse)
end

return Combat
