-- Spieler-Seite: Anzeigen, Taschenlampe, Rennen, Herzschlag, Lampenflackern und Schrecksekunde.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local SoundService = game:GetService("SoundService")
local Debris = game:GetService("Debris")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local remotes = ReplicatedStorage:WaitForChild("Remotes")
local MessageRemote = remotes:WaitForChild("Message")
local CountdownRemote = remotes:WaitForChild("Countdown")
local CaughtRemote = remotes:WaitForChild("Caught")
local EscapedRemote = remotes:WaitForChild("Escaped")
local EyesRemote = remotes:WaitForChild("EyesUpdate")
local ReportRemote = remotes:WaitForChild("Report")

local player = Players.LocalPlayer
local camera = workspace.CurrentCamera
local PC = Config.Player

local function make(className, props, parent)
	local obj = Instance.new(className)
	for k, v in pairs(props) do
		obj[k] = v
	end
	obj.Parent = parent
	return obj
end

local function playSound(id, volume, speed)
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = volume
	s.PlaybackSpeed = speed or 1
	s.Parent = SoundService
	s:Play()
	Debris:AddItem(s, 6)
end

-- ---------------------------------------------------------------- Oberfläche
local gui = make("ScreenGui", { Name = "VersteckspielHUD", ResetOnSpawn = false, IgnoreGuiInset = true }, player:WaitForChild("PlayerGui"))

-- Roter Rand, der bei Nähe zu Lilly aufleuchtet (zwei Verläufe: waagerecht und senkrecht)
local dangerH = make("Frame", {
	Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromRGB(160, 0, 0),
	BackgroundTransparency = 1, BorderSizePixel = 0, ZIndex = 1,
}, gui)
make("UIGradient", {
	Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.22, 1),
		NumberSequenceKeypoint.new(0.78, 1), NumberSequenceKeypoint.new(1, 0),
	}),
}, dangerH)
local dangerV = make("Frame", {
	Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromRGB(160, 0, 0),
	BackgroundTransparency = 1, BorderSizePixel = 0, ZIndex = 1,
}, gui)
make("UIGradient", {
	Rotation = 90,
	Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.2, 1),
		NumberSequenceKeypoint.new(0.8, 1), NumberSequenceKeypoint.new(1, 0),
	}),
}, dangerV)

-- Schrecksekunde: schwarzer Bildschirm mit einem blassen Kindergesicht
local scare = make("Frame", {
	Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.new(0, 0, 0),
	BorderSizePixel = 0, Visible = false, ZIndex = 50,
}, gui)
local face = make("Frame", {
	AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5),
	Size = UDim2.fromScale(0.05, 0.05), BackgroundColor3 = Color3.fromRGB(236, 226, 214),
	BorderSizePixel = 0, ZIndex = 51,
}, scare)
make("UICorner", { CornerRadius = UDim.new(1, 0) }, face)
for _, x in ipairs({ 0.34, 0.66 }) do
	local eye = make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(x, 0.42),
		Size = UDim2.fromScale(0.13, 0.18), BackgroundColor3 = Color3.new(0, 0, 0),
		BorderSizePixel = 0, ZIndex = 52,
	}, face)
	make("UICorner", { CornerRadius = UDim.new(1, 0) }, eye)
end
local mouth = make("Frame", {
	AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.72),
	Size = UDim2.fromScale(0.5, 0.07), BackgroundColor3 = Color3.fromRGB(70, 8, 14),
	BorderSizePixel = 0, ZIndex = 52,
}, face)
make("UICorner", { CornerRadius = UDim.new(1, 0) }, mouth)

local hud = make("Frame", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 2 }, gui)

local eyesLabel = make("TextLabel", {
	Position = UDim2.fromScale(0.03, 0.03), Size = UDim2.fromScale(0.4, 0.045),
	BackgroundTransparency = 1, Font = Enum.Font.GothamBlack, TextScaled = true,
	TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = Color3.fromRGB(255, 240, 170),
	TextStrokeTransparency = 0.3, Text = "Knopfaugen 0/" .. Config.EyesNeeded,
}, hud)

local countLabel = make("TextLabel", {
	AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.12), Size = UDim2.fromScale(0.8, 0.07),
	BackgroundTransparency = 1, Font = Enum.Font.GothamBlack, TextScaled = true,
	TextColor3 = Color3.fromRGB(230, 60, 60), TextStrokeTransparency = 0, Text = "",
}, hud)

local msgLabel = make("TextLabel", {
	AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.42), Size = UDim2.fromScale(0.9, 0.09),
	BackgroundTransparency = 1, Font = Enum.Font.GothamBold, TextScaled = true,
	TextColor3 = Color3.new(1, 1, 1), TextStrokeTransparency = 0, Text = "",
}, hud)

local escapeLabel = make("TextLabel", {
	AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.3), Size = UDim2.fromScale(0.9, 0.1),
	BackgroundTransparency = 1, Font = Enum.Font.GothamBlack, TextScaled = true,
	TextColor3 = Color3.fromRGB(120, 255, 150), TextStrokeTransparency = 0, Visible = false, Text = "",
}, hud)

local hintLabel = make("TextLabel", {
	AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 0.98), Size = UDim2.fromScale(0.94, 0.04),
	BackgroundTransparency = 1, Font = Enum.Font.GothamMedium, TextScaled = true,
	TextColor3 = Color3.fromRGB(220, 220, 230), TextStrokeTransparency = 0.5,
	Text = "E: Verstecken   F: Taschenlampe   Shift: Rennen   Lilly bewegt sich nicht, wenn du sie ansiehst",
}, hud)

local function bar(x, y, color)
	local back = make("Frame", {
		AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(x, y), Size = UDim2.fromScale(0.2, 0.018),
		BackgroundColor3 = Color3.fromRGB(20, 20, 26), BackgroundTransparency = 0.3, BorderSizePixel = 0,
	}, hud)
	return make("Frame", {
		Size = UDim2.fromScale(1, 1), BackgroundColor3 = color, BorderSizePixel = 0,
	}, back)
end
local staminaFill = bar(0.03, 0.9, Color3.fromRGB(120, 230, 120))
local batteryFill = bar(0.77, 0.9, Color3.fromRGB(255, 220, 90))

-- ---------------------------------------------------------------- Meldungen
local msgToken = 0
local function showMessage(text, seconds)
	msgToken += 1
	local my = msgToken
	msgLabel.Text = text
	msgLabel.TextTransparency = 0
	msgLabel.TextStrokeTransparency = 0
	task.delay(seconds or 3, function()
		if my == msgToken then
			TweenService:Create(msgLabel, TweenInfo.new(0.6), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
		end
	end)
end

task.delay(14, function()
	TweenService:Create(hintLabel, TweenInfo.new(2), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
end)

-- ---------------------------------------------------------------- Schrecksekunde und Kamerazittern
local shakeUntil = 0
local shakeLevel = 0

RunService:BindToRenderStep("VersteckspielKamera", Enum.RenderPriority.Camera.Value + 1, function()
	local amount = 0
	if os.clock() < shakeUntil then
		amount = 0.9
	elseif shakeLevel > 0 then
		amount = shakeLevel
	end
	if amount > 0 then
		camera.CFrame = camera.CFrame * CFrame.new((math.random() - 0.5) * amount, (math.random() - 0.5) * amount, 0)
	end
end)

local function jumpscare()
	playSound(Config.Sounds.Scare, 1, 1)
	scare.Visible = true
	face.Size = UDim2.fromScale(0.05, 0.05)
	TweenService:Create(face, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
		Size = UDim2.fromScale(0.55, 0.55),
	}):Play()
	shakeUntil = os.clock() + 1.2
	task.delay(1.7, function()
		scare.Visible = false
	end)
end

-- ---------------------------------------------------------------- Taschenlampe
local flashAnchor = make("Part", {
	Name = "Taschenlampe", Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false,
	Transparency = 1, Size = Vector3.new(0.2, 0.2, 0.2),
}, workspace)
local flashLight = make("SpotLight", {
	Brightness = 2.4, Range = PC.FlashRange, Angle = PC.FlashAngle, Face = Enum.NormalId.Front,
	Color = Color3.fromRGB(255, 246, 220), Enabled = false,
}, flashAnchor)

local battery = PC.BatteryMax
local stamina = PC.StaminaMax
local sprintHeld = false
local flashOn = false

local function setFlash(on)
	if on and battery <= 0 then
		showMessage("Die Batterie ist leer.", 2)
		return
	end
	flashOn = on
	flashLight.Enabled = on
end

-- ---------------------------------------------------------------- Herzschlag und Lampen
local nextHeart = 0
local function heartbeatTick(now, closeness)
	if now < nextHeart then
		return
	end
	nextHeart = now + 1.1 - 0.65 * closeness
	playSound(Config.Sounds.Heart, 0.4 + 0.5 * closeness, 0.8)
	task.delay(0.22, function()
		playSound(Config.Sounds.Heart, 0.3 + 0.4 * closeness, 0.7)
	end)
end

local lamps = {}
task.spawn(function()
	local haus = workspace:WaitForChild("Haus")
	for _, d in ipairs(haus:GetDescendants()) do
		if d.Name == "Gluehbirne" then
			local light = d:FindFirstChildOfClass("PointLight")
			if light then
				table.insert(lamps, light)
			end
		end
	end
end)

-- Lampen in Lillys Nähe flackern unregelmäßig
task.spawn(function()
	while true do
		task.wait(0.12)
		local lilly = workspace:FindFirstChild("Lilly")
		local root = lilly and lilly:FindFirstChild("HumanoidRootPart")
		if root then
			for _, light in ipairs(lamps) do
				local bulb = light.Parent
				if bulb and (bulb.Position - root.Position).Magnitude < 40 and math.random() < 0.18 then
					light.Enabled = false
					task.delay(0.05 + math.random() * 0.12, function()
						light.Enabled = true
					end)
				end
			end
		end
	end
end)

-- ---------------------------------------------------------------- Blick auf Lilly melden
local function reportLook(char, lilly, flashHit)
	local head = lilly and lilly:FindFirstChild("Head")
	if not head then
		ReportRemote:FireServer(false, false)
		return
	end
	local origin = camera.CFrame.Position
	local toHead = head.Position - origin
	local looking, flash = false, false
	if toHead.Magnitude < 60 then
		local dot = toHead.Unit:Dot(camera.CFrame.LookVector)
		if dot > 0.6 then
			local params = RaycastParams.new()
			params.FilterType = Enum.RaycastFilterType.Exclude
			params.FilterDescendantsInstances = { char, flashAnchor }
			local hit = workspace:Raycast(origin, toHead, params)
			if hit and hit.Instance:IsDescendantOf(lilly) then
				looking = true
				flash = flashHit and dot > 0.9
			end
		end
	end
	ReportRemote:FireServer(looking, flash)
end

-- ---------------------------------------------------------------- Eingaben
UserInputService.InputBegan:Connect(function(input, processed)
	if processed then
		return
	end
	if input.KeyCode == Enum.KeyCode.F then
		setFlash(not flashOn)
	elseif input.KeyCode == Enum.KeyCode.LeftShift then
		sprintHeld = true
	end
end)

UserInputService.InputEnded:Connect(function(input)
	if input.KeyCode == Enum.KeyCode.LeftShift then
		sprintHeld = false
	end
end)

-- ---------------------------------------------------------------- Figur-Wechsel
player.CharacterAdded:Connect(function()
	battery = PC.BatteryMax
	stamina = PC.StaminaMax
	setFlash(false)
end)

-- ---------------------------------------------------------------- Server-Meldungen
MessageRemote.OnClientEvent:Connect(function(text, seconds)
	showMessage(text, seconds)
end)

CountdownRemote.OnClientEvent:Connect(function(n)
	if n > 0 then
		countLabel.Text = "Lilly zählt … " .. n
	else
		countLabel.Text = "Sie sucht dich!"
		task.delay(2, function()
			if countLabel.Text == "Sie sucht dich!" then
				countLabel.Text = ""
			end
		end)
	end
end)

EyesRemote.OnClientEvent:Connect(function(got, need)
	eyesLabel.Text = "Knopfaugen " .. got .. "/" .. need
end)

CaughtRemote.OnClientEvent:Connect(function()
	jumpscare()
end)

EscapedRemote.OnClientEvent:Connect(function(name)
	playSound(Config.Sounds.Win, 0.9, 1)
	escapeLabel.Text = (name == player.Name) and "DU BIST ENTKOMMEN!" or (name .. " ist entkommen!")
	escapeLabel.Visible = true
	task.delay(Config.RoundResetSeconds - 1, function()
		escapeLabel.Visible = false
	end)
end)

-- ---------------------------------------------------------------- Hauptschleife (jeden Frame)
local lastReport = 0

RunService.Heartbeat:Connect(function(dt)
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	if not hum or not hrp then
		return
	end
	local hidden = player:GetAttribute("Hidden") == true
	local alive = hum.Health > 0

	flashAnchor.CFrame = camera.CFrame

	if hidden and flashOn then
		setFlash(false)
	end

	-- Rennen und Ausdauer
	if alive and not hidden then
		local moving = hum.MoveDirection.Magnitude > 0.1
		if sprintHeld and moving and stamina > 0 then
			stamina = math.max(0, stamina - PC.StaminaDrain * dt)
			hum.WalkSpeed = PC.SprintSpeed
		else
			stamina = math.min(PC.StaminaMax, stamina + PC.StaminaRegen * dt)
			hum.WalkSpeed = PC.WalkSpeed
		end
	end
	staminaFill.Size = UDim2.fromScale(stamina / PC.StaminaMax, 1)

	-- Batterie der Taschenlampe
	if flashOn then
		battery = math.max(0, battery - PC.BatteryDrain * dt)
		if battery <= 0 then
			setFlash(false)
			showMessage("Die Batterie ist leer.", 2)
		end
	end
	batteryFill.Size = UDim2.fromScale(battery / PC.BatteryMax, 1)

	-- Nähe zu Lilly: roter Rand, Herzschlag, Kamerazittern
	local lilly = workspace:FindFirstChild("Lilly")
	local lillyRoot = lilly and lilly:FindFirstChild("HumanoidRootPart")
	local dist = lillyRoot and (lillyRoot.Position - hrp.Position).Magnitude or math.huge
	local closeness = math.clamp(1 - dist / 35, 0, 1)
	if hidden then
		closeness = 0
	end
	dangerH.BackgroundTransparency = 1 - closeness * 0.75
	dangerV.BackgroundTransparency = 1 - closeness * 0.75
	shakeLevel = math.max(0, closeness - 0.6) * 0.5
	if closeness > 0 then
		heartbeatTick(os.clock(), closeness)
	end

	-- Blick und Taschenlampe alle 0,2 Sekunden an den Server melden
	local now = os.clock()
	if now - lastReport >= 0.2 then
		lastReport = now
		reportLook(char, lilly, flashOn)
	end
end)

setFlash(false)
showMessage("Lilly spielt Versteckspiel. Du bist dran.", 5)
