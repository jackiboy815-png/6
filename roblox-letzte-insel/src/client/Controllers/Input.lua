-- Eingaben: Maus = schießen (gehalten bei Automatikwaffen), R = nachladen, 1/2 = Waffe,
-- H = Heilung, J = Schildtrank, Z/X/C = Wand/Boden/Rampe bauen, Linke Shift = Sprint.
-- Der Client schickt nur Wünsche. Der Server prüft alles.
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")

local Input = {}

local ctx
local firing = false
local lastShot = 0

local BUILD_KEYS = {
	[Enum.KeyCode.Z] = "Wand",
	[Enum.KeyCode.X] = "Boden",
	[Enum.KeyCode.C] = "Rampe",
}

local function currentSlot()
	local stats = ctx.State.Stats
	local slot = stats.Slots[stats.Selected]
	if slot then
		return slot
	end
	return nil
end

local function aim()
	return workspace.CurrentCamera.CFrame.LookVector
end

local function tryFire()
	local slot = currentSlot()
	if not slot or not ctx.State.Stats.Alive or ctx.State.Match.Phase ~= "Fight" then
		return
	end
	if slot.Mag <= 0 then
		return
	end
	local now = os.clock()
	if now - lastShot < slot.FireRate * 0.9 then
		return
	end
	lastShot = now
	ctx.Remotes.Fire:FireServer(aim())
end

local function setSprint(on)
	local char = Players.LocalPlayer.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	if hum then
		if on then
			hum.WalkSpeed = ctx.Config.Player.SprintSpeed
		else
			hum.WalkSpeed = ctx.Config.Player.WalkSpeed
		end
	end
end

local function healItemId()
	local items = ctx.State.Stats.Items or {}
	if (items.medkit or 0) > 0 then
		return "medkit"
	end
	return "bandage"
end

function Input.init(c)
	ctx = c
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed then
			return
		end
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			firing = true
			local slot = currentSlot()
			if slot and not slot.Auto then
				tryFire()
			end
		elseif input.KeyCode == Enum.KeyCode.R then
			ctx.Remotes.Reload:FireServer()
		elseif input.KeyCode == Enum.KeyCode.One then
			ctx.Remotes.SelectSlot:FireServer(1)
		elseif input.KeyCode == Enum.KeyCode.Two then
			ctx.Remotes.SelectSlot:FireServer(2)
		elseif input.KeyCode == Enum.KeyCode.H then
			ctx.Remotes.Use:FireServer(healItemId())
		elseif input.KeyCode == Enum.KeyCode.J then
			ctx.Remotes.Use:FireServer("shieldpot")
		elseif BUILD_KEYS[input.KeyCode] then
			ctx.Remotes.Build:FireServer(BUILD_KEYS[input.KeyCode], aim())
		elseif input.KeyCode == Enum.KeyCode.LeftShift then
			setSprint(true)
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			firing = false
		elseif input.KeyCode == Enum.KeyCode.LeftShift then
			setSprint(false)
		end
	end)
end

function Input.start()
	RunService.Heartbeat:Connect(function()
		if firing then
			local slot = currentSlot()
			if slot and slot.Auto then
				tryFire()
			end
		end
	end)
end

return Input
