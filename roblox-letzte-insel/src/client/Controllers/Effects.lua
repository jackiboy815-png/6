-- Sichtbare Effekte: Schussspuren, Schussgeräusche aus der richtigen Entfernung und die Nebelwand.
local TweenService = game:GetService("TweenService")
local Debris = game:GetService("Debris")

local Effects = {}

local ctx
local wall
local wallReady = false

local function tracer(from, to, color)
	local dist = (to - from).Magnitude
	if dist < 0.5 then
		return
	end
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Material = Enum.Material.Neon
	p.Color = color or Color3.fromRGB(255, 230, 120)
	p.Size = Vector3.new(0.12, 0.12, dist)
	p.CFrame = CFrame.lookAt(from, to) * CFrame.new(0, 0, -dist / 2)
	p.Parent = workspace
	TweenService:Create(p, TweenInfo.new(0.25), { Transparency = 1 }):Play()
	Debris:AddItem(p, 0.3)
end

local function shotSound(pos)
	local anchor = Instance.new("Part")
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.CanQuery = false
	anchor.Transparency = 1
	anchor.Size = Vector3.new(0.2, 0.2, 0.2)
	anchor.CFrame = CFrame.new(pos)
	local sound = Instance.new("Sound")
	sound.SoundId = ctx.Config.Sounds.Shot
	sound.Volume = 0.6
	sound.RollOffMaxDistance = 220
	sound.Parent = anchor
	anchor.Parent = workspace
	sound:Play()
	Debris:AddItem(anchor, 3)
end

-- Die Nebelwand ist ein großer, halbdurchsichtiger Zylinder um die Mitte.
local function ensureWall()
	if wall then
		return wall
	end
	wall = Instance.new("Part")
	wall.Name = "Nebelwand"
	wall.Shape = Enum.PartType.Cylinder
	wall.Anchored = true
	wall.CanCollide = false
	wall.CanQuery = false
	wall.CanTouch = false
	wall.CastShadow = false
	wall.Material = Enum.Material.ForceField
	wall.Color = ctx.Config.Colors.Storm
	wall.Transparency = 0.7
	wall.Parent = workspace
	return wall
end

local function updateWall(center, radius)
	local w = ensureWall()
	local height = 400
	local size = Vector3.new(height, radius * 2, radius * 2)
	-- Der Zylinder liegt längs der X-Achse. Um 90 Grad gedreht steht er senkrecht.
	local cf = CFrame.new(center.X, height / 2 - 20, center.Z) * CFrame.Angles(0, 0, math.rad(90))
	if not wallReady then
		w.Size = size
		w.CFrame = cf
		wallReady = true
	else
		TweenService:Create(w, TweenInfo.new(1), { Size = size, CFrame = cf }):Play()
	end
end

function Effects.init(c)
	ctx = c
	ctx.Remotes.Fx.OnClientEvent:Connect(function(from, to, color)
		tracer(from, to, color)
		shotSound(from)
	end)
	ctx.Remotes.Zone.OnClientEvent:Connect(function(center, radius)
		updateWall(center, radius)
	end)
end

return Effects
