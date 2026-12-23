-- Netzwerk: legt alle RemoteEvents an, begrenzt Anfragen pro Spieler und ruft Handler sicher auf.
-- Alle Anfragen vom Client sind feindlich, deshalb prüft hier jeder Handler zuerst Typ und Bereich.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")

local Net = {}

local config
local folder
local remotes = {}
local buckets = {} -- [Player][Anfrage] = { tokens, last }

function Net.init(ctx)
	config = ctx.Config
	folder = Instance.new("Folder")
	folder.Name = "Remotes"
	for _, name in ipairs(config.RemoteNames) do
		local event = Instance.new("RemoteEvent")
		event.Name = name
		event.Parent = folder
		remotes[name] = event
	end
	folder.Parent = ReplicatedStorage
	Players.PlayerRemoving:Connect(function(player)
		buckets[player] = nil
	end)
end

-- Token-Bucket: pro Spieler und Anfrage gibt es einen Vorrat, der sich langsam auffüllt.
local function allow(player, name)
	local limit = config.RateLimits[name] or { 10, 10 }
	local perSecond, burst = limit[1], limit[2]
	local now = os.clock()
	local mine = buckets[player]
	if not mine then
		mine = {}
		buckets[player] = mine
	end
	local b = mine[name]
	if not b then
		b = { tokens = burst, last = now }
		mine[name] = b
	end
	b.tokens = math.min(burst, b.tokens + (now - b.last) * perSecond)
	b.last = now
	if b.tokens < 1 then
		return false
	end
	b.tokens = b.tokens - 1
	return true
end

-- Registriert einen Handler für eine Anfrage vom Client. Ein Fehler im Handler bricht nichts ab.
function Net.on(name, handler)
	remotes[name].OnServerEvent:Connect(function(player, ...)
		if not allow(player, name) then
			return
		end
		local ok, err = pcall(handler, player, ...)
		if not ok then
			warn("[Net] Fehler in " .. name .. ": " .. tostring(err))
		end
	end)
end

function Net.send(player, name, ...)
	remotes[name]:FireClient(player, ...)
end

function Net.sendAll(name, ...)
	remotes[name]:FireAllClients(...)
end

-- Gibt einen Richtungsvektor nur zurück, wenn er endlich und nicht null ist. Sonst nil.
function Net.unitDir(v)
	if typeof(v) ~= "Vector3" then
		return nil
	end
	local m = v.Magnitude
	if m ~= m or m < 0.001 or m > 1000000 then
		return nil
	end
	return v.Unit
end

return Net
