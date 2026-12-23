-- Insel: wird jede Runde neu gebaut. Boden, Meer, Abgrund, Häuser, Bäume, Felsen,
-- Kisten und Absprungpunkte. Die Insel selbst ist nicht zerstörbar.
local Workspace = game:GetService("Workspace")

local Island = {}

local config
local colors
local folder

local function rand(a, b)
	return a + math.random() * (b - a)
end

local function shuffle(list)
	for i = #list, 2, -1 do
		local j = math.random(1, i)
		list[i], list[j] = list[j], list[i]
	end
end

local function makePart(parent, props)
	local p = Instance.new("Part")
	p.Anchored = true
	for k, v in pairs(props) do
		p[k] = v
	end
	p.Parent = parent
	return p
end

-- Liegt der Punkt in einem Hausrechteck (mit Rand)?
local function inHouse(x, z, rects, margin)
	for _, r in ipairs(rects) do
		if x > r.x1 - margin and x < r.x2 + margin and z > r.z1 - margin and z < r.z2 + margin then
			return true
		end
	end
	return false
end

local HW, HD = 13, 11 -- halbe Breite und Tiefe eines Hauses (26 x 22 Studs)
local WALL_H = 14
local WALL_T = 1
local DOOR = 6

local function buildHouse(hx, hz, chestSpots)
	local W, D = HW * 2, HD * 2
	makePart(folder, {
		Name = "Hausboden", Size = Vector3.new(W, 0.6, D), CFrame = CFrame.new(hx, 0.3, hz),
		Color = Color3.fromRGB(185, 140, 95), Material = Enum.Material.WoodPlanks,
	})
	local function wall(name, x, z, sx, sz)
		makePart(folder, {
			Name = name, Size = Vector3.new(sx, WALL_H, sz), CFrame = CFrame.new(x, WALL_H / 2 + 0.6, z),
			Color = colors.Wall, Material = Enum.Material.Brick,
		})
	end
	wall("Nordwand", hx, hz - HD, W, WALL_T)
	wall("Ostwand", hx + HW, hz, WALL_T, D)
	wall("Westwand", hx - HW, hz, WALL_T, D)
	local seg = (W - DOOR) / 2
	wall("Suedwand links", hx - DOOR / 2 - seg / 2, hz + HD, seg, WALL_T)
	wall("Suedwand rechts", hx + DOOR / 2 + seg / 2, hz + HD, seg, WALL_T)
	makePart(folder, {
		Name = "Dach", Size = Vector3.new(W + 2, 1, D + 2), CFrame = CFrame.new(hx, WALL_H + 1.1, hz),
		Color = colors.Roof, Material = Enum.Material.Slate,
	})
	for _ = 1, config.Island.ChestsPerHouse do
		chestSpots[#chestSpots + 1] = Vector3.new(hx + rand(-HW + 3, HW - 3), 1.6, hz + rand(-HD + 3, HD - 3))
	end
end

-- Baut die Insel neu. callbacks.OnAbyss(hit) wird aufgerufen, wenn etwas in den Abgrund fällt.
-- Rückgabe: Folder, Spawns (Absprungpunkte), Chests (Kisten als Parts).
function Island.build(callbacks)
	Island.clear()
	local size = config.Island.Size
	local half = size / 2
	folder = Instance.new("Folder")
	folder.Name = "Insel"

	makePart(folder, {
		Name = "Meer", Size = Vector3.new(1600, 1, 1600), CFrame = CFrame.new(0, -3, 0),
		Color = colors.Sea, Material = Enum.Material.Glass, Transparency = 0.25, CanCollide = false,
		CanQuery = false,
	})
	local abyss = makePart(folder, {
		Name = "Abgrund", Size = Vector3.new(1600, 20, 1600), CFrame = CFrame.new(0, -config.Island.AbyssDepth, 0), -- 20 dick, damit schnell Fallende die Fläche nicht überspringen
		Transparency = 1, CanCollide = false, CanQuery = false,
	})
	abyss.Touched:Connect(function(hit)
		callbacks.OnAbyss(hit)
	end)

	makePart(folder, {
		Name = "Boden", Size = Vector3.new(size, 2, size), CFrame = CFrame.new(0, -1, 0),
		Color = colors.Ground, Material = Enum.Material.Grass,
	})

	-- Häuser: jedes in einem anderen Feld des 3x3-Rasters, mit Abstand zum Feldrand.
	local cells = {}
	local cell = size / 3
	for i = 1, 3 do
		for j = 1, 3 do
			cells[#cells + 1] = { i = i, j = j }
		end
	end
	shuffle(cells)
	local houseCount = math.min(config.Island.Houses, #cells)
	local rects = {}
	local chestSpots = {}
	for n = 1, houseCount do
		local c = cells[n]
		local cx = -half + cell * (c.i - 0.5)
		local cz = -half + cell * (c.j - 0.5)
		local hx = cx + rand(-(cell / 2 - 30), cell / 2 - 30)
		local hz = cz + rand(-(cell / 2 - 30), cell / 2 - 30)
		rects[#rects + 1] = { x1 = hx - HW, x2 = hx + HW, z1 = hz - HD, z2 = hz + HD }
		buildHouse(hx, hz, chestSpots)
	end

	-- Bäume
	local placed, tries = 0, 0
	while placed < config.Island.Trees and tries < 800 do
		tries = tries + 1
		local x, z = rand(-half + 12, half - 12), rand(-half + 12, half - 12)
		if not inHouse(x, z, rects, 8) then
			placed = placed + 1
			local h = rand(12, 18)
			makePart(folder, {
				Name = "Baumstamm", Size = Vector3.new(2, h, 2), CFrame = CFrame.new(x, h / 2, z),
				Color = Color3.fromRGB(110, 75, 45), Material = Enum.Material.Wood,
			})
			makePart(folder, {
				Name = "Laub", Shape = Enum.PartType.Ball, Size = Vector3.new(10, 10, 10),
				CFrame = CFrame.new(x, h + 2, z), Color = Color3.fromRGB(60, 140, 60),
				Material = Enum.Material.Grass, CanCollide = false,
			})
		end
	end

	-- Felsen
	placed, tries = 0, 0
	while placed < config.Island.Rocks and tries < 800 do
		tries = tries + 1
		local x, z = rand(-half + 10, half - 10), rand(-half + 10, half - 10)
		if not inHouse(x, z, rects, 6) then
			placed = placed + 1
			local s = Vector3.new(rand(4, 9), rand(3, 6), rand(4, 9))
			makePart(folder, {
				Name = "Fels", Size = s, CFrame = CFrame.new(x, s.Y / 2, z) * CFrame.Angles(0, rand(0, 6.28), 0),
				Color = Color3.fromRGB(125, 125, 130), Material = Enum.Material.Slate,
			})
		end
	end

	-- Kisten draußen
	local chestParts = {}
	local function chestAt(pos)
		local p = makePart(folder, {
			Name = "Kiste", Size = Vector3.new(3, 2, 2), CFrame = CFrame.new(pos),
			Color = Color3.fromRGB(205, 160, 60), Material = Enum.Material.Wood,
		})
		p:SetAttribute("Offen", false)
		chestParts[#chestParts + 1] = p
	end
	for _, pos in ipairs(chestSpots) do
		chestAt(pos)
	end
	placed, tries = 0, 0
	while placed < config.Island.ChestsOutside and tries < 800 do
		tries = tries + 1
		local x, z = rand(-half + 12, half - 12), rand(-half + 12, half - 12)
		if not inHouse(x, z, rects, 6) then
			placed = placed + 1
			chestAt(Vector3.new(x, 1, z))
		end
	end

	-- Absprungpunkte über der Insel
	local spawns = {}
	for _ = 1, config.Island.SpawnPoints do
		spawns[#spawns + 1] = Vector3.new(rand(-half * 0.75, half * 0.75), config.Island.DropHeight, rand(-half * 0.75, half * 0.75))
	end

	folder.Parent = Workspace
	return { Folder = folder, Spawns = spawns, Chests = chestParts }
end

function Island.clear()
	if folder then
		folder:Destroy()
		folder = nil
	end
end

function Island.init(ctx)
	config = ctx.Config
	colors = config.Colors
end

return Island
