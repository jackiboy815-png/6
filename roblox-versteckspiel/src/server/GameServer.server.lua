-- Spielleitung (Server): Remotes, Licht, Haus, Lilly, Spieler, Knopfaugen, Ausgang und Rundenablauf.
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local MapBuilder = require(script.Parent:WaitForChild("MapBuilder"))
local Lilly = require(script.Parent:WaitForChild("Lilly"))

-- ---------------------------------------------------------------- Verbindungen zu den Clients
local remotes = Instance.new("Folder")
remotes.Name = "Remotes"
remotes.Parent = ReplicatedStorage

local function makeRemote(name)
	local r = Instance.new("RemoteEvent")
	r.Name = name
	r.Parent = remotes
	return r
end

local MessageRemote = makeRemote("Message")        -- (Text, Sekunden)
local CountdownRemote = makeRemote("Countdown")    -- (Zahl)
local CaughtRemote = makeRemote("Caught")          -- Lilly hat dich gefangen
local EscapedRemote = makeRemote("Escaped")        -- (Name) ist entkommen
local EyesRemote = makeRemote("EyesUpdate")        -- (gesammelt, nötig)
local ReportRemote = makeRemote("Report")          -- vom Client: (Blick auf Lilly, Taschenlampe an)

-- ---------------------------------------------------------------- Licht und Stimmung
local function setupLighting()
	Lighting.Brightness = 0.4
	Lighting.Ambient = Color3.fromRGB(18, 16, 24)
	Lighting.OutdoorAmbient = Color3.fromRGB(18, 16, 24)
	Lighting.ClockTime = 0
	Lighting.FogColor = Color3.fromRGB(10, 9, 14)
	Lighting.FogStart = 60
	Lighting.FogEnd = 220
	Lighting.EnvironmentDiffuseScale = 0.2
	Lighting.EnvironmentSpecularScale = 0.2

	local atmosphere = Instance.new("Atmosphere")
	atmosphere.Density = 0.35
	atmosphere.Color = Color3.fromRGB(120, 110, 140)
	atmosphere.Decay = Color3.fromRGB(40, 30, 50)
	atmosphere.Haze = 1.2
	atmosphere.Parent = Lighting

	local grade = Instance.new("ColorCorrectionEffect")
	grade.Contrast = 0.12
	grade.Saturation = -0.35
	grade.TintColor = Color3.fromRGB(230, 220, 255)
	grade.Parent = Lighting

	local bloom = Instance.new("BloomEffect")
	bloom.Intensity = 0.6
	bloom.Size = 18
	bloom.Parent = Lighting
end

-- ---------------------------------------------------------------- Hilfsfunktionen
local function broadcast(text, seconds)
	MessageRemote:FireAllClients(text, seconds)
end

local function setVisible(char, visible)
	if not char then
		return
	end
	for _, d in ipairs(char:GetDescendants()) do
		if d:IsA("BasePart") and d.Name ~= "HumanoidRootPart" then
			d.Transparency = visible and 0 or 1
		elseif d:IsA("Decal") then
			d.Transparency = visible and 0 or 1
		end
	end
end

local function teleport(char, pos)
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	if hrp then
		hrp.CFrame = CFrame.new(pos)
	end
end

-- ---------------------------------------------------------------- Zustand der Runde
local map
local lilly
local eyesCollected = 0
local eyesNeeded = Config.EyesNeeded
local collected = {}
local roundOver = false
local startRound

local function leaveHide(player)
	for _, hide in ipairs(map.Hides) do
		if hide.Occupant == player then
			hide.Occupant = nil
			local char = player.Character
			teleport(char, hide.Exit)
			setVisible(char, true)
			local hum = char and char:FindFirstChildOfClass("Humanoid")
			if hum then
				hum.WalkSpeed = Config.Player.WalkSpeed
				hum.JumpPower = 50
			end
			break
		end
	end
	player:SetAttribute("Hidden", false)
end

local function enterHide(player, hide)
	local char = player.Character
	if not char or not char:FindFirstChild("HumanoidRootPart") then
		return
	end
	hide.Occupant = player
	player:SetAttribute("Hidden", true)
	teleport(char, hide.Center)
	setVisible(char, false)
	local hum = char:FindFirstChildOfClass("Humanoid")
	if hum then
		hum.WalkSpeed = 0
		hum.JumpPower = 0
	end
	MessageRemote:FireClient(player, "Du bist versteckt. Bleib still … und drück E zum Rauskommen.", 4)
end

local function onHidePrompt(player, hide)
	if hide.Occupant == player then
		leaveHide(player)
	elseif hide.Occupant == nil and not player:GetAttribute("Hidden") then
		enterHide(player, hide)
	end
end

local function onCollect(player, index)
	if roundOver or collected[index] then
		return
	end
	collected[index] = true
	eyesCollected += 1
	MapBuilder.HideEye(map.Eyes[index])
	EyesRemote:FireAllClients(eyesCollected, eyesNeeded)
	MessageRemote:FireClient(player, "Knopfauge gefunden! (" .. eyesCollected .. "/" .. eyesNeeded .. ")", 2.5)
	if eyesCollected >= eyesNeeded then
		MapBuilder.SetDoorOpen(map, true)
		broadcast("Alle Knopfaugen da! Die Haustür ist offen. Lauf raus!", 6)
	end
end

local function onExit(player)
	if roundOver then
		return
	end
	if eyesCollected < eyesNeeded then
		MessageRemote:FireClient(player, "Die Tür ist noch zu. Du brauchst alle Knopfaugen!", 3)
		return
	end
	roundOver = true
	lilly:Pause()
	EscapedRemote:FireAllClients(player.Name)
	task.delay(Config.RoundResetSeconds, function()
		startRound(true)
	end)
end

local function onLillyCount(n)
	CountdownRemote:FireAllClients(n)
end

local function onLillyCatch(player)
	leaveHide(player)
	CaughtRemote:FireClient(player)
	task.delay(0.9, function()
		local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		if hum and hum.Health > 0 then
			hum.Health = 0
		end
	end)
end

local function onLillyChase(player)
	MessageRemote:FireClient(player, "Lilly hat dich gesehen! Lauf!", 2.5)
end

-- Startet eine neue Runde. reload = true lädt alle Figuren neu (nach einem Ende oder Neustart).
startRound = function(reload)
	roundOver = false
	eyesCollected = 0
	collected = {}
	MapBuilder.ResetEyes(map)
	MapBuilder.SetDoorOpen(map, false)
	for _, hide in ipairs(map.Hides) do
		hide.Occupant = nil
	end
	for _, player in ipairs(Players:GetPlayers()) do
		player:SetAttribute("Hidden", false)
		if reload then
			task.spawn(function()
				player:LoadCharacter()
			end)
		end
	end
	EyesRemote:FireAllClients(eyesCollected, eyesNeeded)
	lilly:Reset(Config.CountSeconds)
	broadcast("Lilly zählt bis " .. Config.CountSeconds .. ". Versteck dich!", 4)
end

-- ---------------------------------------------------------------- Aufbau
setupLighting()

map = MapBuilder.Build({
	OnCollect = onCollect,
	OnExit = onExit,
	OnHidePrompt = onHidePrompt,
})
eyesNeeded = math.min(Config.EyesNeeded, #map.Eyes)

lilly = Lilly.new(map, {
	OnCount = onLillyCount,
	OnCatch = onLillyCatch,
	OnChase = onLillyChase,
})
lilly:Start()

local function setupCharacter(player, char)
	local hum = char:WaitForChild("Humanoid")
	hum.WalkSpeed = Config.Player.WalkSpeed
	hum.Died:Connect(function()
		for _, hide in ipairs(map.Hides) do
			if hide.Occupant == player then
				hide.Occupant = nil
			end
		end
		player:SetAttribute("Hidden", false)
	end)
end

Players.PlayerAdded:Connect(function(player)
	player:SetAttribute("Hidden", false)
	player.CharacterAdded:Connect(function(char)
		setupCharacter(player, char)
	end)
	if player.Character then
		setupCharacter(player, player.Character)
	end
end)

Players.PlayerRemoving:Connect(function(player)
	leaveHide(player)
	lilly.watch[player] = nil
end)

ReportRemote.OnServerEvent:Connect(function(player, looking, flash)
	if typeof(looking) ~= "boolean" or typeof(flash) ~= "boolean" then
		return
	end
	lilly:Report(player, looking, flash)
end)

startRound(false)
