-- Bauen: Wand, Boden und Rampe aus Material. Der Server rechnet Lage, Kosten und Platz aus.
local Workspace = game:GetService("Workspace")

local Building = {}

local ctx
local config
local rules
local net
local playerState
local folder

local KINDS = { Wand = true, Boden = true, Rampe = true }

-- Nur vier Richtungen, damit Bauteile am Raster stehen.
local function flatDir(dir)
	if math.abs(dir.X) > math.abs(dir.Z) then
		return Vector3.new(dir.X >= 0 and 1 or -1, 0, 0)
	end
	return Vector3.new(0, 0, dir.Z >= 0 and 1 or -1)
end

-- Lage (CFrame) und Größe eines Bauteils, abhängig von der getroffenen Stelle.
local function layout(kind, hit, dir)
	local g = config.Materials.Grid
	local p = hit.Position
	local x = rules.snap(p.X, g)
	local z = rules.snap(p.Z, g)
	local f = flatDir(dir)
	if kind == "Boden" then
		local pos = Vector3.new(x, math.floor(p.Y + 0.5) + 0.5, z)
		return CFrame.new(pos), Vector3.new(g, 1, g)
	elseif kind == "Wand" then
		local pos = Vector3.new(x, math.floor(p.Y) + 5, z)
		return CFrame.lookAt(pos, pos + f), Vector3.new(g, 10, 1)
	end
	local pos = Vector3.new(x, math.floor(p.Y) + 2, z)
	return CFrame.lookAt(pos, pos + f), Vector3.new(g, 4, g)
end

-- Passt ein Bauteil hierher? Nein, wenn ein Spieler oder ein anderes Bauteil im Weg ist.
local function fits(cf, size)
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = {}
	local parts = workspace:GetPartBoundsInBox(cf, size * 0.9, params)
	for _, part in ipairs(parts) do
		if part:GetAttribute("Struktur") then
			return false
		end
		local model = part:FindFirstAncestorOfClass("Model")
		if model and model:FindFirstChildOfClass("Humanoid") then
			return false
		end
	end
	return true
end

local function onBuild(player, kind, rawDir)
	if type(kind) ~= "string" or not KINDS[kind] then
		return
	end
	local dir = net.unitDir(rawDir)
	if not dir then
		return
	end
	local state = playerState.get(player)
	if not state or not state.Alive or state.Out then
		return
	end
	if ctx.Match.phase() ~= "Fight" then
		return
	end
	local now = os.clock()
	if now - state.LastBuild < config.Player.BuildCooldown then
		return
	end
	state.LastBuild = now
	local cost = config.Materials.Cost[kind]
	if state.Materials < cost then
		playerState.notice(state, "Zu wenig Material (" .. cost .. " nötig).", "warn")
		return
	end
	local char = player.Character
	local head = char and char:FindFirstChild("Head")
	if not head then
		return
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { char }
	local hit = workspace:Raycast(head.Position, dir * config.Materials.MaxDistance, params)
	if not hit then
		playerState.notice(state, "Hier ist kein Platz zum Bauen.", "warn")
		return
	end
	local cf, size = layout(kind, hit, dir)
	if math.abs(cf.Position.X) > config.Island.Size / 2 + 10 or math.abs(cf.Position.Z) > config.Island.Size / 2 + 10 then
		playerState.notice(state, "Außerhalb der Insel.", "warn")
		return
	end
	if not fits(cf, size) then
		playerState.notice(state, "Hier passt nichts hin.", "warn")
		return
	end
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "Bauten"
		folder.Parent = Workspace
	end
	local piece = Instance.new(kind == "Rampe" and "WedgePart" or "Part")
	piece.Name = kind
	piece.Anchored = true
	piece.Size = size
	piece.CFrame = cf
	piece.Color = config.Materials.Colors[kind]
	piece.Material = kind == "Boden" and Enum.Material.WoodPlanks or Enum.Material.Wood
	piece:SetAttribute("Struktur", true)
	piece:SetAttribute("Leben", config.Materials.Health[kind])
	piece.Parent = folder
	state.Materials = state.Materials - cost
	playerState.push(state)
end

function Building.clear()
	if folder then
		folder:Destroy()
		folder = nil
	end
end

function Building.init(c)
	ctx = c
	config = c.Config
	rules = c.Rules
	net = c.Net
	playerState = c.PlayerState
	net.on("Build", onBuild)
end

return Building
