-- Rundenablauf: Lobby -> Absprung -> Kampf -> Ende. Hier wird entschieden, wer gewinnt.
local Players = game:GetService("Players")

local Match = {}

local config
local net
local playerState
local island
local pickups
local zone
local building

local phase = "Lobby"  -- Lobby, Drop, Fight, Ende
local roundId = 0      -- zählt Runden hoch, damit alte Timer nichts mehr auslösen
local countdown = nil
local winnerName = ""
local ending = false

function Match.phase()
	return phase
end

local function countAlive()
	local n = 0
	playerState.each(function(state)
		if state.Alive then
			n = n + 1
		end
	end)
	return n
end

local function broadcast()
	net.sendAll("Match", phase, countAlive(), #Players:GetPlayers(), countdown or 0, winnerName)
end

-- Lädt die Figur neu. Ohne das würde Roblox sie nicht automatisch erzeugen (CharacterAutoLoads ist aus).
-- Während des Ladens ignorieren wir den Tod der alten Figur (state.Spawning).
local function loadCharacter(player)
	local state = playerState.get(player)
	task.spawn(function()
		if player.Parent then
			if state then
				state.Spawning = true
			end
			pcall(function()
				player:LoadCharacter()
			end)
			if state then
				state.Spawning = false
			end
		end
	end)
end

-- Die Lobby ist ein Podest weit weg von der Insel.
local function buildLobby()
	local folder = Instance.new("Folder")
	folder.Name = "Lobby"
	local floor = Instance.new("Part")
	floor.Name = "Lobbyboden"
	floor.Anchored = true
	floor.Size = Vector3.new(120, 2, 120)
	floor.CFrame = CFrame.new(1200, 39, 1200)
	floor.Color = Color3.fromRGB(70, 70, 90)
	floor.Material = Enum.Material.Metal
	floor.Parent = folder
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "Lobbyspawn"
	spawn.Anchored = true
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Size = Vector3.new(12, 1, 12)
	spawn.CFrame = CFrame.new(1200, 40.5, 1200)
	spawn.Color = Color3.fromRGB(120, 120, 150)
	spawn.Parent = folder
	folder.Parent = workspace
end

-- Beendet die Runde. winner ist der Sieger (Zustand) oder nil bei Unentschieden.
local function endRound(winner)
	if ending or phase == "Lobby" or phase == "Ende" then
		return
	end
	ending = true
	phase = "Ende"
	zone.stop()
	winnerName = winner and winner.Player.DisplayName or ""
	if winner then
		winner.Placement = 1
		playerState.notice(winner, "SIEG! Du bist der letzte Überlebende.", "good")
		playerState.push(winner)
	end
	broadcast()
	task.spawn(function()
		task.wait(config.WinnerSeconds)
		pickups.clear()
		building.clear()
		island.clear()
		playerState.each(function(state)
			playerState.reset(state)
			playerState.push(state) -- der Client soll den leeren Stand sehen, nicht den alten
		end)
		phase = "Lobby"
		countdown = nil
		winnerName = ""
		ending = false
		for _, p in ipairs(Players:GetPlayers()) do
			loadCharacter(p)
		end
		broadcast()
	end)
end

-- Gibt es nur noch einen (oder keinen) Lebenden, ist die Runde vorbei.
local function checkWin()
	if phase ~= "Fight" and phase ~= "Drop" then
		return
	end
	local alive = {}
	playerState.each(function(state)
		if state.Alive then
			alive[#alive + 1] = state
		end
	end)
	if #alive <= 1 then
		endRound(alive[1])
	end
end

-- Scheidet einen Spieler aus. placement = Platz (wie viele noch lebten, als er starb).
local function eliminate(state, placement)
	state.Out = true
	state.Placement = placement
	local player = state.Player
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	local where = root and root.Position or Vector3.new(0, 20, 0)
	local killerName = ""
	local killer = state.LastAttacker
	if killer and os.clock() - state.LastHitAt < 12 and killer.Player.Parent then
		killer.Kills = killer.Kills + 1
		killerName = killer.Player.DisplayName
		playerState.push(killer)
	end
	net.sendAll("KillFeed", killerName, player.DisplayName, state.LastWeapon or "Unbekannt")
	pickups.dropItems(where, playerState.takeAll(state))
	playerState.notice(state, "Ausgeschieden – Platz " .. placement .. ".", "bad")
	playerState.push(state)
	checkWin()
end

local function onDied(player, char)
	if player.Character ~= char then
		return -- eine alte Figur, die beim Neuladen stirbt
	end
	local state = playerState.get(player)
	if not state or state.Spawning then
		return
	end
	if not state.Alive then
		if phase == "Lobby" then
			task.delay(config.RespawnLobbySeconds, function()
				if player.Parent and phase == "Lobby" then
					loadCharacter(player)
				end
			end)
		end
		return
	end
	local placement = countAlive()
	state.Alive = false
	eliminate(state, placement)
end

-- Wer in den Abgrund fällt, scheidet aus.
local function onAbyss(hit)
	local model = hit:FindFirstAncestorOfClass("Model")
	local player = model and Players:GetPlayerFromCharacter(model)
	local state = player and playerState.get(player)
	if state and state.Alive and not state.Out then
		playerState.kill(state, "Ins Meer gestürzt")
	end
end

local function startFight(id)
	if id ~= roundId or phase ~= "Drop" then
		return
	end
	phase = "Fight"
	zone.begin()
	playerState.each(function(state)
		if state.InMatch and state.Alive then
			playerState.notice(state, "Der Kampf beginnt! Finde Waffen und Material.", "warn")
		end
	end)
	broadcast()
	task.delay(config.MatchSeconds, function()
		if id == roundId and phase == "Fight" then
			endRound(nil)
		end
	end)
end

-- Setzt einen Spieler über dem Absprungpunkt ab.
local function dropPlayer(player, state, spot)
	task.spawn(function()
		state.Spawning = true
		local ok = pcall(function()
			player:LoadCharacter()
		end)
		state.Spawning = false
		local char = player.Character
		if not ok or not char then
			state.Alive = false
			state.Out = true
			return
		end
		char:WaitForChild("HumanoidRootPart", 5)
		if char.Parent then
			char:PivotTo(CFrame.new(spot))
		end
	end)
end

local function startRound()
	roundId = roundId + 1
	local id = roundId
	phase = "Drop"
	countdown = nil
	winnerName = ""
	ending = false
	local info = island.build({ OnAbyss = onAbyss })
	pickups.spawnChests(info.Chests)
	local spawns = info.Spawns
	for i, player in ipairs(Players:GetPlayers()) do
		local state = playerState.get(player)
		if state then
			playerState.reset(state)
			state.InMatch = true
			state.Alive = true
			playerState.push(state)
			dropPlayer(player, state, spawns[((i - 1) % #spawns) + 1])
		end
	end
	task.delay(config.DropSeconds, function()
		startFight(id)
	end)
	broadcast()
end

local function onCharacter(player, char)
	local hum = char:WaitForChild("Humanoid", 10)
	if not hum then
		return
	end
	hum.MaxHealth = config.Player.MaxHealth
	hum.Health = config.Player.MaxHealth
	hum.WalkSpeed = config.Player.WalkSpeed
	hum.Died:Connect(function()
		onDied(player, char)
	end)
end

local function hookPlayer(player)
	player.CharacterAdded:Connect(function(char)
		onCharacter(player, char)
	end)
end

local function onJoin(player)
	hookPlayer(player)
	loadCharacter(player)
	local state = playerState.get(player)
	if state then
		playerState.push(state) -- der Client bekommt den Anfangsstand
		if phase ~= "Lobby" then
			playerState.notice(state, "Es läuft gerade eine Runde. Du spielst ab der nächsten mit.", "info")
		end
	end
	broadcast()
end

local function onLeave(player)
	local state = playerState.get(player)
	if state and state.Alive then
		state.Alive = false
		state.Out = true
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart")
		pickups.dropItems(root and root.Position or Vector3.new(0, 20, 0), playerState.takeAll(state))
	end
	playerState.remove(player)
	checkWin()
	broadcast()
end

function Match.init(c)
	config = c.Config
	net = c.Net
	playerState = c.PlayerState
	island = c.Island
	pickups = c.Pickups
	zone = c.Zone
	building = c.Building
	buildLobby()
	Players.PlayerAdded:Connect(onJoin)
	Players.PlayerRemoving:Connect(onLeave)
	for _, p in ipairs(Players:GetPlayers()) do
		hookPlayer(p)
	end
end

-- Lobby-Schleife: zählt herunter, sobald genug Spieler da sind.
function Match.start()
	while true do
		task.wait(1)
		if phase == "Lobby" then
			if #Players:GetPlayers() >= config.MinPlayers then
				if countdown == nil then
					countdown = config.LobbyCountdown
				end
				countdown = countdown - 1
				if countdown <= 0 then
					countdown = nil
					startRound()
				end
			else
				countdown = nil
			end
			broadcast()
		end
	end
end

return Match
