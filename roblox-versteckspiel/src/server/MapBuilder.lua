-- Baut das Haus aus dem Grundriss (Layout) zur Laufzeit in den Workspace.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Layout = require(Shared:WaitForChild("Layout"))

local T = Config.TileSize
local H = Config.WallHeight
local ROWS = #Layout.Rows
local COLS = #Layout.Rows[1]

local WALKABLE = { ["."] = true, D = true, S = true, E = true, L = true, l = true }
local WALL_COLOR = Color3.fromRGB(122, 104, 98)

local MapBuilder = {}

local function newPart(parent, name, size, cframe, color, material)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cframe
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local function addLight(part, color, brightness, range)
	local light = Instance.new("PointLight")
	light.Color = color
	light.Brightness = brightness
	light.Range = range
	light.Parent = part
	return light
end

-- Schrank: offen nach Süden, innen genug Platz zum Verstecken.
local function buildWardrobe(folder, c, r)
	local ox, oz = c * T, r * T
	local cx, cz = ox + T / 2, oz + T / 2
	local wood = Color3.fromRGB(104, 68, 44)
	local model = Instance.new("Model")
	model.Name = "Schrank"
	model.Parent = folder
	local wh = 11
	newPart(model, "Rueckwand", Vector3.new(T, wh, 1), CFrame.new(cx, wh / 2, oz + 0.5), wood, Enum.Material.Wood)
	newPart(model, "SeiteLinks", Vector3.new(1, wh, 10), CFrame.new(ox + 0.5, wh / 2, oz + 5), wood, Enum.Material.Wood)
	newPart(model, "SeiteRechts", Vector3.new(1, wh, 10), CFrame.new(ox + T - 0.5, wh / 2, oz + 5), wood, Enum.Material.Wood)
	newPart(model, "Deckel", Vector3.new(T, 1, 10), CFrame.new(cx, wh + 0.5, oz + 5), wood, Enum.Material.Wood)
	newPart(model, "Schublade", Vector3.new(4, 1.2, 0.4), CFrame.new(cx, 8.5, oz + 0.6), Color3.fromRGB(150, 100, 66), Enum.Material.Wood)

	-- Unsichtbarer Punkt vor dem Schrank: dort erscheint die Aktion "Verstecken"
	local anchor = newPart(model, "Aktion", Vector3.new(2, 2, 2), CFrame.new(cx, 3, oz + 13), WALL_COLOR)
	anchor.Transparency = 1
	anchor.CanCollide = false
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = "Verstecken"
	prompt.ObjectText = "Schrank"
	prompt.KeyboardKeyCode = Enum.KeyCode.E
	prompt.HoldDuration = 0.2
	prompt.MaxActivationDistance = 6
	prompt.Parent = anchor

	return {
		Center = Vector3.new(cx, 3, cz),   -- Platz im Schrank
		Exit = Vector3.new(cx, 3, oz + 15), -- Platz davor, wenn man wieder rauskommt
		Prompt = prompt,
		Occupant = nil,
		LastCheck = 0,
	}
end

local function buildEye(folder, c, r, index)
	local eye = Instance.new("Part")
	eye.Name = "Knopfauge" .. index
	eye.Shape = Enum.PartType.Ball
	eye.Size = Vector3.new(2.2, 2.2, 2.2)
	eye.Position = Vector3.new(c * T + T / 2, 2.5, r * T + T / 2)
	eye.Anchored = true
	eye.CanCollide = false
	eye.Material = Enum.Material.Neon
	eye.Color = Config.Colors.Eye
	eye.Parent = folder
	addLight(eye, Config.Colors.Eye, 0.9, 9)
	return eye
end

local function buildLamp(folder, c, r, lamps)
	local cx, cz = c * T + T / 2, r * T + T / 2
	newPart(folder, "Lampe", Vector3.new(2, 0.6, 2), CFrame.new(cx, H - 0.3, cz),
		Color3.fromRGB(40, 40, 46), Enum.Material.Metal)
	local bulb = newPart(folder, "Gluehbirne", Vector3.new(1.4, 0.4, 1.4), CFrame.new(cx, H - 0.9, cz),
		Config.Colors.Lamp, Enum.Material.Neon)
	bulb.CanCollide = false
	local light = addLight(bulb, Config.Colors.Lamp, 1.6, 24)
	table.insert(lamps, { Light = light, Bulb = bulb })
end

local function buildBed(folder, c, r)
	local ox, oz = c * T, r * T
	newPart(folder, "BettRahmen", Vector3.new(7, 1.6, 10), CFrame.new(ox + T / 2, 1.1, oz + T / 2),
		Color3.fromRGB(214, 160, 206), Enum.Material.Fabric)
	newPart(folder, "BettKopf", Vector3.new(7.4, 4, 0.8), CFrame.new(ox + T / 2, 3.2, oz + 1.2),
		Color3.fromRGB(128, 92, 140), Enum.Material.Wood)
	newPart(folder, "Kissen", Vector3.new(4, 0.8, 2), CFrame.new(ox + T / 2, 2.2, oz + 2.6),
		Color3.fromRGB(245, 245, 245), Enum.Material.Fabric)
end

local function buildTable(folder, c, r)
	local cx, cz = c * T + T / 2, r * T + T / 2
	local wood = Color3.fromRGB(110, 76, 50)
	newPart(folder, "TischPlatte", Vector3.new(7, 0.8, 4.5), CFrame.new(cx, 3, cz), Color3.fromRGB(150, 104, 70), Enum.Material.Wood)
	for _, dx in ipairs({ -3, 3 }) do
		for _, dz in ipairs({ -1.8, 1.8 }) do
			newPart(folder, "TischBein", Vector3.new(0.6, 2.6, 0.6), CFrame.new(cx + dx, 1.3, cz + dz), wood, Enum.Material.Wood)
		end
	end
end

local function buildCounter(folder, c, r)
	local cx, cz = c * T + T / 2, r * T + T / 2
	newPart(folder, "Kuechenzeile", Vector3.new(T - 0.6, 3.4, T - 0.6), CFrame.new(cx, 1.7, cz),
		Color3.fromRGB(230, 226, 214), Enum.Material.SmoothPlastic)
	newPart(folder, "Arbeitsplatte", Vector3.new(T - 0.4, 0.4, T - 0.4), CFrame.new(cx, 3.6, cz),
		Color3.fromRGB(70, 66, 70), Enum.Material.Marble)
end

local function buildSpawn(folder, c, r)
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "Spawn"
	spawn.Anchored = true
	spawn.Size = Vector3.new(8, 1, 8)
	spawn.CFrame = CFrame.new(c * T + T / 2, 0.5, r * T + T / 2)
	spawn.Transparency = 1
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Parent = folder
	return spawn
end

-- Haustür (zu Beginn verschlossen) mit Rahmen, Schlossanzeige und Ausgangszone davor
local function buildExit(folder, c, r, info)
	local ox, oz = c * T, r * T
	local cx = ox + T / 2
	local dz = oz + T - 0.5
	local stone = Color3.fromRGB(122, 104, 98)
	newPart(folder, "Vorplatz", Vector3.new(T, 1, T), CFrame.new(cx, -0.5, oz + T + T / 2),
		Color3.fromRGB(78, 78, 88), Enum.Material.Concrete)
	newPart(folder, "TuerSeiteLinks", Vector3.new(1, H, 1), CFrame.new(ox + 0.5, H / 2, dz), stone, Enum.Material.Concrete)
	newPart(folder, "TuerSeiteRechts", Vector3.new(1, H, 1), CFrame.new(ox + T - 0.5, H / 2, dz), stone, Enum.Material.Concrete)
	newPart(folder, "TuerSturz", Vector3.new(T, 3, 1), CFrame.new(cx, H - 1.5, dz), stone, Enum.Material.Concrete)
	local door = newPart(folder, "Haustuer", Vector3.new(T - 2, H - 3, 1), CFrame.new(cx, (H - 3) / 2, dz),
		Color3.fromRGB(84, 52, 36), Enum.Material.Wood)
	local knob = newPart(folder, "Tuergriff", Vector3.new(0.7, 0.7, 0.7), CFrame.new(cx + 3.6, 4.5, dz + 0.8),
		Color3.fromRGB(230, 190, 80), Enum.Material.Metal)
	knob.Shape = Enum.PartType.Ball
	local strip = newPart(folder, "Schlossanzeige", Vector3.new(5, 0.8, 0.3), CFrame.new(cx, H - 1.5, dz + 0.6),
		Config.Colors.Exit, Enum.Material.Neon)
	strip.CanCollide = false
	local zone = newPart(folder, "AusgangZone", Vector3.new(T, 6, 5), CFrame.new(cx, 3, oz + T + T / 2),
		Color3.new(1, 1, 1))
	zone.Transparency = 1
	zone.CanCollide = false
	info.Door = door
	info.DoorStrip = strip
	info.ExitZone = zone
end

-- callbacks: OnCollect(player, index), OnExit(player), OnHidePrompt(player, hideSpot)
function MapBuilder.Build(callbacks)
	local folder = Instance.new("Folder")
	folder.Name = "Haus"
	folder.Parent = workspace

	local info = {
		Folder = folder,
		Patrol = {},
		Hides = {},
		Lamps = {},
		Eyes = {},
		EyeSpawns = {},
		PlayerSpawn = nil,
		LillySpawn = nil,
	}

	newPart(folder, "Boden", Vector3.new(COLS * T, 1, ROWS * T), CFrame.new(COLS * T / 2, -0.5, ROWS * T / 2),
		Color3.fromRGB(96, 66, 48), Enum.Material.WoodPlanks)
	newPart(folder, "Decke", Vector3.new(COLS * T, 1, ROWS * T), CFrame.new(COLS * T / 2, H + 0.5, ROWS * T / 2),
		Color3.fromRGB(36, 32, 40), Enum.Material.Concrete)

	local eyeCount = 0
	for r = 0, ROWS - 1 do
		local row = Layout.Rows[r + 1]
		for c = 0, COLS - 1 do
			local ch = row:sub(c + 1, c + 1)
			local cx, cz = c * T + T / 2, r * T + T / 2
			if ch == "#" then
				newPart(folder, "Wand", Vector3.new(T, H, T), CFrame.new(cx, H / 2, cz), WALL_COLOR, Enum.Material.Concrete)
			elseif ch == "C" then
				table.insert(info.Hides, buildWardrobe(folder, c, r))
			elseif ch == "E" then
				eyeCount += 1
				local eye = buildEye(folder, c, r, eyeCount)
				table.insert(info.Eyes, eye)
				table.insert(info.EyeSpawns, eye.Position)
			elseif ch == "B" then
				buildBed(folder, c, r)
			elseif ch == "T" then
				buildTable(folder, c, r)
			elseif ch == "K" then
				buildCounter(folder, c, r)
			elseif ch == "l" then
				buildLamp(folder, c, r, info.Lamps)
			elseif ch == "S" then
				info.PlayerSpawn = buildSpawn(folder, c, r)
			elseif ch == "L" then
				info.LillySpawn = Vector3.new(cx, 3, cz)
			elseif ch == "X" then
				buildExit(folder, c, r, info)
			end
			if WALKABLE[ch] then
				table.insert(info.Patrol, Vector3.new(cx, 3, cz))
			end
		end
	end

	for i, eye in ipairs(info.Eyes) do
		eye.Touched:Connect(function(hit)
			local player = Players:GetPlayerFromCharacter(hit.Parent)
			if player then
				callbacks.OnCollect(player, i)
			end
		end)
	end

	for _, hide in ipairs(info.Hides) do
		hide.Prompt.Triggered:Connect(function(player)
			callbacks.OnHidePrompt(player, hide)
		end)
	end

	info.ExitZone.Touched:Connect(function(hit)
		local player = Players:GetPlayerFromCharacter(hit.Parent)
		if player then
			callbacks.OnExit(player)
		end
	end)

	return info
end

-- Setzt alle Knopfaugen zurück (neue Runde)
function MapBuilder.ResetEyes(info)
	for _, eye in ipairs(info.Eyes) do
		eye.Transparency = 0
		eye.CanTouch = true
		local light = eye:FindFirstChildOfClass("PointLight")
		if light then
			light.Enabled = true
		end
	end
end

-- Versteckt ein eingesammeltes Knopfauge
function MapBuilder.HideEye(eye)
	eye.Transparency = 1
	eye.CanTouch = false
	local light = eye:FindFirstChildOfClass("PointLight")
	if light then
		light.Enabled = false
	end
end

-- Haustür auf- oder zuschließen
function MapBuilder.SetDoorOpen(info, open)
	if open then
		info.Door.CanCollide = false
		info.Door.Transparency = 0.55
		info.DoorStrip.Color = Config.Colors.ExitOpen
	else
		info.Door.CanCollide = true
		info.Door.Transparency = 0
		info.DoorStrip.Color = Config.Colors.Exit
	end
end

return MapBuilder
