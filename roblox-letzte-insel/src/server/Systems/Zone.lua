-- Der Nebelring: zieht sich in Phasen zusammen und fügt allen außerhalb Schaden zu.
local Zone = {}

local ctx
local config
local rules
local playerState
local net

local active = false
local startedAt = 0
local lastSend = -10
local center = Vector3.new(0, 0, 0)

function Zone.init(c)
	ctx = c
	config = c.Config
	rules = c.Rules
	playerState = c.PlayerState
	net = c.Net
end

-- Startet den Ring. Wird zu Beginn des Kampfes aufgerufen.
function Zone.begin()
	startedAt = os.clock()
	active = true
	lastSend = -10
end

function Zone.stop()
	active = false
end

local function broadcast(z)
	net.sendAll("Zone", center, z.Radius, z.Dps, z.Phase, z.NextIn, z.Shrinking)
end

function Zone.start()
	while true do
		task.wait(config.Storm.TickSeconds)
		if active and ctx.Match.phase() == "Fight" then
			local z = rules.zoneAt(os.clock() - startedAt, config.Storm.Start, config.Storm.Phases, config.Storm.ShrinkSeconds)
			playerState.each(function(state)
				if state.Alive and not state.Out and z.Dps > 0 then
					local char = state.Player.Character
					local root = char and char:FindFirstChild("HumanoidRootPart")
					if root and not rules.insideCircle(root.Position.X, root.Position.Z, center.X, center.Z, z.Radius) then
						playerState.takeDamage(state, z.Dps * config.Storm.TickSeconds, nil, "Der Nebel")
					end
				end
			end)
			local now = os.clock()
			if now - lastSend >= 1 then
				lastSend = now
				broadcast(z)
			end
		end
	end
end

return Zone
