-- Gleiten: beim Absprung und solange Leertaste gehalten wird, sinkst du langsam und steuerst seitlich.
-- Das läuft auf dem Gerät des Spielers, weil dort auch die Figur bewegt wird.
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Players = game:GetService("Players")

local Glide = {}

local ctx

function Glide.init(c)
	ctx = c
end

function Glide.start()
	RunService.Heartbeat:Connect(function()
		local char = Players.LocalPlayer.Character
		local hum = char and char:FindFirstChildOfClass("Humanoid")
		local root = char and char:FindFirstChild("HumanoidRootPart")
		if not hum or not root or hum.Health <= 0 then
			ctx.State.Gliding = false
			return
		end
		local falling = hum:GetState() == Enum.HumanoidStateType.Freefall
		local wanted = ctx.State.Match.Phase == "Drop" or UserInputService:IsKeyDown(Enum.KeyCode.Space)
		local active = falling and wanted
		ctx.State.Gliding = active
		if not active then
			return
		end
		local v = root.AssemblyLinearVelocity
		local move = hum.MoveDirection * ctx.Config.Glide.MoveSpeed
		local vy = math.max(v.Y, -ctx.Config.Glide.FallSpeed)
		root.AssemblyLinearVelocity = Vector3.new(move.X, vy, move.Z)
	end)
end

return Glide
