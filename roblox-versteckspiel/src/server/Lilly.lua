-- Lilly: das kleine Kind. Zählt, sucht, bleibt stehen, wenn man sie ansieht,
-- lässt sich mit der Taschenlampe blenden, öffnet Schränke und jagt mit Wegfindung.
local PathfindingService = game:GetService("PathfindingService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local LC = Config.Lilly

local DRESS = Color3.fromRGB(150, 30, 50)
local SKIN = Color3.fromRGB(236, 218, 204)
local HAIR = Color3.fromRGB(18, 14, 20)

local Lilly = {}
Lilly.__index = Lilly

-- Baut Lillys Körper aus Teilen. Die Teile sind mit der HumanoidRootPart verschweißt,
-- damit der Humanoid sich normal bewegt (R6-Aufbau: Torso und Kopf sind vorhanden).
local function buildBody(spawnPos)
	local model = Instance.new("Model")
	model.Name = "Lilly"

	local root = Instance.new("Part")
	root.Name = "HumanoidRootPart"
	root.Size = Vector3.new(2, 2, 1)
	root.Transparency = 1
	root.CanCollide = false
	root.CFrame = CFrame.new(spawnPos)
	root.Parent = model

	local function add(name, size, offset, color, material)
		local p = Instance.new("Part")
		p.Name = name
		p.Size = size
		p.CFrame = root.CFrame * CFrame.new(offset)
		p.Color = color
		p.Material = material or Enum.Material.SmoothPlastic
		p.TopSurface = Enum.SurfaceType.Smooth
		p.BottomSurface = Enum.SurfaceType.Smooth
		p.Parent = model
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = root
		weld.Part1 = p
		weld.Parent = p
		return p
	end

	local torso = add("Torso", Vector3.new(2, 2, 1), Vector3.new(0, 0, 0), DRESS)
	local head = add("Head", Vector3.new(2.4, 2.4, 2.4), Vector3.new(0, 2.2, 0), SKIN)
	add("Haare", Vector3.new(2.6, 1.1, 2.6), Vector3.new(0, 3.6, 0.1), HAIR)
	add("ZopfLinks", Vector3.new(0.9, 2.6, 0.9), Vector3.new(-1.5, 2.6, 0.4), HAIR)
	add("ZopfRechts", Vector3.new(0.9, 2.6, 0.9), Vector3.new(1.5, 2.6, 0.4), HAIR)
	add("SchleifeLinks", Vector3.new(0.6, 0.6, 0.6), Vector3.new(-1.5, 4.0, 0.4), Color3.fromRGB(200, 30, 40))
	add("SchleifeRechts", Vector3.new(0.6, 0.6, 0.6), Vector3.new(1.5, 4.0, 0.4), Color3.fromRGB(200, 30, 40))
	add("AugeLinks", Vector3.new(0.55, 0.7, 0.2), Vector3.new(-0.6, 2.4, -1.25), Color3.fromRGB(255, 40, 40), Enum.Material.Neon)
	add("AugeRechts", Vector3.new(0.55, 0.7, 0.2), Vector3.new(0.6, 2.4, -1.25), Color3.fromRGB(255, 40, 40), Enum.Material.Neon)
	add("Mund", Vector3.new(1.5, 0.18, 0.15), Vector3.new(0, 1.5, -1.25), Color3.fromRGB(40, 10, 14))
	add("Rock", Vector3.new(2.6, 1.4, 1.5), Vector3.new(0, -1.6, 0), DRESS)
	add("BeinLinks", Vector3.new(1, 2, 1), Vector3.new(-0.5, -2, 0), SKIN)
	add("BeinRechts", Vector3.new(1, 2, 1), Vector3.new(0.5, -2, 0), SKIN)
	add("ArmLinks", Vector3.new(1, 2, 1), Vector3.new(-1.5, 0, 0), SKIN)
	add("ArmRechts", Vector3.new(1, 2, 1), Vector3.new(1.5, 0, 0), SKIN)

	local glow = Instance.new("PointLight")
	glow.Color = Color3.fromRGB(255, 40, 40)
	glow.Brightness = 0.6
	glow.Range = 7
	glow.Parent = head

	-- Ein leises Kichern, das bei jeder Jagd zu hören ist
	local giggle = Instance.new("Sound")
	giggle.Name = "Kichern"
	giggle.SoundId = Config.Sounds.Giggle
	giggle.Volume = 0.7
	giggle.PlaybackSpeed = 1.5
	giggle.RollOffMaxDistance = 80
	giggle.Parent = head

	local humanoid = Instance.new("Humanoid")
	humanoid.WalkSpeed = LC.WalkSpeed
	humanoid.BreakJointsOnDeath = false
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	humanoid.Parent = model

	model.PrimaryPart = root
	return model, root, humanoid
end

function Lilly.new(map, callbacks)
	local model, root, humanoid = buildBody(map.LillySpawn)
	local self = setmetatable({}, Lilly)
	self.map = map
	self.cb = callbacks               -- OnCount(n), OnCatch(player), OnChase(player)
	self.model = model
	self.root = root
	self.humanoid = humanoid
	self.state = "Count"
	self.countLeft = Config.CountSeconds
	self.lastShown = nil
	self.frozen = true
	self.watch = {}                   -- Player -> { looking, flash, time }
	self.stunnedUntil = 0
	self.stunCooldownUntil = 0
	self.target = nil
	self.goal = nil
	self.goalSetAt = 0
	self.pathId = 0
	self.nextRepath = 0
	self.running = false
	model.Parent = workspace
	return self
end

-- Teleportiert Lilly zurück in ihr Zimmer und startet das Zählen
function Lilly:Reset(seconds)
	self.model:PivotTo(CFrame.new(self.map.LillySpawn))
	self:StartCount(seconds or Config.CountSeconds)
end

function Lilly:StartCount(seconds)
	self.pathId += 1
	self.state = "Count"
	self.countLeft = seconds
	self.lastShown = nil
	self.frozen = true
	self.target = nil
	self.goal = nil
	self.humanoid:MoveTo(self.root.Position)
end

-- Wird vom Client gemeldet: schaut der Spieler auf Lilly, blendet er sie gerade mit der Taschenlampe?
function Lilly:Report(player, looking, flash)
	self.watch[player] = { looking = looking, flash = flash, time = os.clock() }
end

function Lilly:_isWatched(now)
	for player, w in pairs(self.watch) do
		if w.looking and now - w.time < Config.WatchWindow and player.Parent then
			local char = player.Character
			local hum = char and char:FindFirstChildOfClass("Humanoid")
			if hum and hum.Health > 0 then
				return true
			end
		end
	end
	return false
end

function Lilly:_flashHit(now)
	for player, w in pairs(self.watch) do
		if w.flash and w.looking and now - w.time < Config.WatchWindow and player.Parent then
			return true
		end
	end
	return false
end

local function isAlive(player)
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	return char ~= nil and hum ~= nil and hum.Health > 0 and char:FindFirstChild("HumanoidRootPart") ~= nil
end

-- Ein Spieler gilt als gesucht, wenn er lebt, nicht versteckt ist, nah genug ist und sie ihn sieht
function Lilly:_findVictim()
	local origin = self.root.Position + Vector3.new(0, 1.5, 0)
	local best, bestDist = nil, LC.DetectRange
	for _, player in ipairs(Players:GetPlayers()) do
		if isAlive(player) and not player:GetAttribute("Hidden") then
			local hrp = player.Character.HumanoidRootPart
			local dist = (hrp.Position - origin).Magnitude
			if dist < bestDist then
				local params = RaycastParams.new()
				params.FilterType = Enum.RaycastFilterType.Exclude
				params.FilterDescendantsInstances = { self.model, player.Character }
				local hit = workspace:Raycast(origin, hrp.Position - origin, params)
				if hit == nil then
					best, bestDist = player, dist
				end
			end
		end
	end
	return best
end

local function isValidTarget(player)
	return player ~= nil and player.Parent ~= nil and isAlive(player) and not player:GetAttribute("Hidden")
end

-- Hat sie gerade jemand im Schrank versteckt und ist sie nah dran, öffnet sie ihn vielleicht
function Lilly:_checkHides(now)
	for _, hide in ipairs(self.map.Hides) do
		local occupant = hide.Occupant
		if occupant and now - hide.LastCheck > LC.HideCheckCooldown then
			if (self.root.Position - hide.Center).Magnitude < LC.HideCheckRange then
				hide.LastCheck = now
				if math.random() < LC.HideFindChance then
					self:_catch(occupant)
					return true
				end
			end
		end
	end
	return false
end

function Lilly:_pickPatrolPoint()
	local points = self.map.Patrol
	local here = self.root.Position
	local choice = nil
	for _ = 1, 8 do
		local p = points[math.random(1, #points)]
		if (p - here).Magnitude > 25 then
			choice = p
			break
		end
		choice = p
	end
	return choice
end

-- Wartet, bis Lilly am Wegpunkt angekommen ist (oder die Zeit um ist)
function Lilly:_waitMove(timeout, myId)
	local done = false
	local conn = self.humanoid.MoveToFinished:Connect(function()
		done = true
	end)
	local t0 = os.clock()
	while not done and os.clock() - t0 < timeout and myId == self.pathId and self.state ~= "Count" do
		task.wait(0.05)
	end
	conn:Disconnect()
end

-- Läuft mit Wegfindung zum Ziel. Ein neuer Aufruf bricht den alten Weg ab.
function Lilly:_walkPath(goal)
	self.pathId += 1
	local myId = self.pathId
	task.spawn(function()
		local path = PathfindingService:CreatePath({
			AgentRadius = 2.2,
			AgentHeight = 4.8,
			AgentCanJump = false,
		})
		local ok = pcall(function()
			path:ComputeAsync(self.root.Position, goal)
		end)
		if ok and path.Status == Enum.PathStatus.Success then
			for _, wp in ipairs(path:GetWaypoints()) do
				while self.frozen and myId == self.pathId and self.state ~= "Count" do
					self.humanoid:MoveTo(self.root.Position)
					task.wait(0.1)
				end
				if myId ~= self.pathId or self.state == "Count" then
					return
				end
				self.humanoid:MoveTo(wp.Position)
				self:_waitMove(3, myId)
				if wp.Action == Enum.PathWaypointAction.Jump then
					self.humanoid.Jump = true
				end
			end
		elseif myId == self.pathId then
			self.humanoid:MoveTo(goal)
			self:_waitMove(4, myId)
		end
	end)
end

function Lilly:_catch(player)
	if not player or not player.Parent then
		return
	end
	self.cb.OnCatch(player)
	self:StartCount(Config.RecountSeconds)
end

-- Pausiert Lilly (z. B. nach dem Ende einer Runde). Sie steht dann still.
function Lilly:Pause()
	self.pathId += 1
	self.state = "Pause"
	self.frozen = true
	self.target = nil
	self.humanoid:MoveTo(self.root.Position)
end

function Lilly:_tick(now, dt)
	if self.state == "Pause" then
		self.humanoid:MoveTo(self.root.Position)
		return
	end

	if self.state == "Count" then
		self.countLeft -= dt
		local n = math.max(0, math.ceil(self.countLeft))
		if n ~= self.lastShown then
			self.lastShown = n
			self.cb.OnCount(n)
		end
		if self.countLeft <= 0 then
			self.state = "Patrol"
			self.frozen = false
			self.goal = nil
		end
		return
	end

	-- Blendung durch die Taschenlampe
	if now >= self.stunnedUntil and now >= self.stunCooldownUntil and self:_flashHit(now) then
		self.stunnedUntil = now + LC.StunSeconds
		self.stunCooldownUntil = now + LC.StunSeconds + LC.StunCooldown
		self.humanoid:MoveTo(self.root.Position)
	end
	if now < self.stunnedUntil then
		self.humanoid:MoveTo(self.root.Position)
		return
	end

	if self:_checkHides(now) then
		return
	end

	-- Beim Umherlaufen bleibt sie stehen, solange jemand sie ansieht
	self.frozen = (self.state == "Patrol") and self:_isWatched(now)
	if self.frozen then
		self.humanoid:MoveTo(self.root.Position)
		return
	end

	if self.state == "Chase" and not isValidTarget(self.target) then
		self.state = "Patrol"
		self.target = nil
		self.goal = nil
	end

	if self.state ~= "Chase" then
		local victim = self:_findVictim()
		if victim then
			self.state = "Chase"
			self.target = victim
			self.humanoid.WalkSpeed = LC.ChaseSpeed
			local giggle = self.model.Head:FindFirstChild("Kichern")
			if giggle then
				giggle:Play()
			end
			self.cb.OnChase(victim)
		end
	end

	if self.state == "Chase" then
		local tgt = self.target
		local dist = (tgt.Character.HumanoidRootPart.Position - self.root.Position).Magnitude
		if dist < LC.CatchRange then
			self:_catch(tgt)
			return
		end
		if now >= self.nextRepath then
			self.nextRepath = now + 0.8
			self:_walkPath(tgt.Character.HumanoidRootPart.Position)
		end
	else
		self.humanoid.WalkSpeed = LC.WalkSpeed
		local reached = self.goal and (self.root.Position - self.goal).Magnitude < 4
		local stuck = self.goal and now - self.goalSetAt > 20
		if not self.goal or reached or stuck then
			self.goal = self:_pickPatrolPoint()
			self.goalSetAt = now
			self:_walkPath(self.goal)
		end
	end
end

function Lilly:Start()
	if self.running then
		return
	end
	self.running = true
	task.spawn(function()
		local last = os.clock()
		while self.running do
			task.wait(0.1)
			local now = os.clock()
			local ok, err = pcall(self._tick, self, now, now - last)
			if not ok then
				warn("Lilly-Fehler: " .. tostring(err))
			end
			last = now
		end
	end)
end

function Lilly:Stop()
	self.running = false
end

return Lilly
