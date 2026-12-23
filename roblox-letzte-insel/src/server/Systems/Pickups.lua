-- Kisten und Beute am Boden. Aufgenommen wird nur über PlayerState.grant,
-- und vorher prüft der Server, dass der Spieler in Reichweite und lebendig ist.
local Workspace = game:GetService("Workspace")
local Debris = game:GetService("Debris")

local Pickups = {}

local config
local rules
local playerState
local dropFolder
local onDropTaken -- wird unten definiert (spawnDrop und onDropTaken hängen voneinander ab)

local function makePrompt(parent, objectText, actionText)
	local prompt = Instance.new("ProximityPrompt")
	prompt.ObjectText = objectText
	prompt.ActionText = actionText
	prompt.MaxActivationDistance = config.Player.PickupRange
	prompt.HoldDuration = 0
	prompt.RequiresLineOfSight = false
	prompt.KeyboardKeyCode = Enum.KeyCode.E
	prompt.Parent = parent
	return prompt
end

-- Steht der Spieler nah genug am Ziel? Der Client darf die Reichweite nicht vorgeben.
local function inReach(player, target)
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if not root then
		return false
	end
	return (root.Position - target.Position).Magnitude <= config.Player.PickupRange + 4
end

function Pickups.itemName(item)
	if item.Kind == "weapon" then
		return config.Weapons[item.Id].Name
	elseif item.Kind == "ammo" then
		return config.AmmoNames[item.Id]
	elseif item.Kind == "item" then
		return config.Items[item.Id].Name
	end
	return "Material (" .. tostring(item.Amount) .. ")"
end

local function itemColor(item)
	if item.Kind == "weapon" then
		return config.Weapons[item.Id].Color
	elseif item.Kind == "item" then
		return config.Items[item.Id].Color
	elseif item.Kind == "ammo" then
		return Color3.fromRGB(230, 230, 120)
	end
	return Color3.fromRGB(200, 170, 120)
end

local function spawnDrop(position, item)
	if not dropFolder then
		dropFolder = Instance.new("Folder")
		dropFolder.Name = "Beute"
		dropFolder.Parent = Workspace
	end
	local p = Instance.new("Part")
	p.Name = "Beute"
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.Size = Vector3.new(2, 1.2, 2)
	p.CFrame = CFrame.new(position + Vector3.new(0, 1.5, 0))
	p.Color = itemColor(item)
	p.Material = Enum.Material.Neon
	p:SetAttribute("Kind", item.Kind)
	p:SetAttribute("Id", item.Id or "")
	p:SetAttribute("Amount", item.Amount or 1)
	p:SetAttribute("Mag", item.Mag or 0)
	local prompt = makePrompt(p, Pickups.itemName(item), "Aufheben")
	prompt.Triggered:Connect(function(player)
		onDropTaken(player, p)
	end)
	p.Parent = dropFolder
	Debris:AddItem(p, config.Drops.Lifetime)
	return p
end

-- Legt eine Liste von Gegenständen verteilt am Boden ab (z.B. nach dem Tod).
function Pickups.dropItems(position, list)
	for _, item in ipairs(list) do
		local jitter = Vector3.new((math.random() - 0.5) * 6, 0, (math.random() - 0.5) * 6)
		spawnDrop(position + jitter, item)
	end
end

onDropTaken = function(player, p)
	if not p.Parent then
		return
	end
	local state = playerState.get(player)
	if not state or not state.Alive or not inReach(player, p) then
		return
	end
	local item = {
		Kind = p:GetAttribute("Kind"),
		Id = p:GetAttribute("Id"),
		Amount = p:GetAttribute("Amount"),
		Mag = p:GetAttribute("Mag"),
	}
	if item.Id == "" then
		item.Id = nil
	end
	if item.Mag == 0 then
		item.Mag = nil
	end
	local position = p.Position
	p:Destroy()
	local rest = playerState.grant(state, item)
	if rest then
		spawnDrop(position, rest)
	end
	playerState.notice(state, "Aufgenommen: " .. Pickups.itemName(item), "good")
	playerState.push(state)
end

local function onChestOpened(player, chest, prompt)
	if not chest.Parent or chest:GetAttribute("Offen") then
		return
	end
	local state = playerState.get(player)
	if not state or not state.Alive or not inReach(player, chest) then
		return
	end
	chest:SetAttribute("Offen", true)
	prompt.Enabled = false
	chest.Color = Color3.fromRGB(90, 90, 90)
	local names = {}
	local items = rules.rollLoot(config.LootTable, config.ChestRolls, math.random)
	for _, item in ipairs(items) do
		local rest = playerState.grant(state, item)
		if rest then
			spawnDrop(chest.Position + Vector3.new(0, 2, 0), rest)
		end
		names[#names + 1] = Pickups.itemName(item)
	end
	playerState.push(state)
	playerState.notice(state, "Kiste: " .. table.concat(names, ", "), "good")
end

-- Macht jede Kiste öffnbar.
function Pickups.spawnChests(chests)
	for _, chest in ipairs(chests) do
		local prompt = makePrompt(chest, "Kiste", "Öffnen")
		prompt.Triggered:Connect(function(player)
			onChestOpened(player, chest, prompt)
		end)
	end
end

function Pickups.init(ctx)
	config = ctx.Config
	rules = ctx.Rules
	playerState = ctx.PlayerState
end

-- Entfernt alle Beute am Boden (am Ende einer Runde).
function Pickups.clear()
	if dropFolder then
		dropFolder:Destroy()
		dropFolder = nil
	end
end

return Pickups
