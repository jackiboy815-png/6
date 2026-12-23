-- Anzeige: Leben, Schild, Waffen, Munition, Material, Nebel, Lebende, Kill-Feed,
-- Hinweise und das Ende einer Runde. Alle Werte kommen vom Server (Stats, Match, Zone).
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Debris = game:GetService("Debris")

local Hud = {}

local ctx
local gui
local ui = {}

local NOTICE_COLORS = {
	info = Color3.fromRGB(235, 235, 240),
	good = Color3.fromRGB(120, 235, 120),
	warn = Color3.fromRGB(255, 180, 70),
	bad = Color3.fromRGB(255, 90, 90),
}

local function mk(class, props, parent)
	local o = Instance.new(class)
	for k, v in pairs(props) do
		o[k] = v
	end
	o.Parent = parent
	return o
end

local function label(parent, props)
	local base = {
		BackgroundTransparency = 1,
		Font = Enum.Font.GothamBold,
		TextColor3 = Color3.fromRGB(255, 255, 255),
		TextStrokeTransparency = 0.4,
		TextSize = 18,
		Text = "",
	}
	for k, v in pairs(props) do
		base[k] = v
	end
	return mk("TextLabel", base, parent)
end

local function box(parent, props)
	local base = { BorderSizePixel = 0, BackgroundColor3 = Color3.fromRGB(20, 20, 28), BackgroundTransparency = 0.25 }
	for k, v in pairs(props) do
		base[k] = v
	end
	return mk("Frame", base, parent)
end

local function build()
	gui = Instance.new("ScreenGui")
	gui.Name = "LetzteInselHUD"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	-- Nebel-Tönung am Bildrand, wenn man außerhalb des Rings steht
	ui.storm = box(gui, { Size = UDim2.new(1, 0, 1, 0), BackgroundColor3 = ctx.Config.Colors.Storm, BackgroundTransparency = 1 })

	-- Fadenkreuz und Trefferanzeige
	box(gui, { Size = UDim2.new(0, 4, 0, 4), Position = UDim2.new(0.5, -2, 0.5, -2), BackgroundColor3 = Color3.fromRGB(255, 255, 255), BackgroundTransparency = 0 })
	box(gui, { Size = UDim2.new(0, 2, 0, 10), Position = UDim2.new(0.5, -1, 0.5, -18), BackgroundColor3 = Color3.fromRGB(255, 255, 255), BackgroundTransparency = 0.1 })
	box(gui, { Size = UDim2.new(0, 2, 0, 10), Position = UDim2.new(0.5, -1, 0.5, 8), BackgroundColor3 = Color3.fromRGB(255, 255, 255), BackgroundTransparency = 0.1 })
	box(gui, { Size = UDim2.new(0, 10, 0, 2), Position = UDim2.new(0.5, -18, 0.5, -1), BackgroundColor3 = Color3.fromRGB(255, 255, 255), BackgroundTransparency = 0.1 })
	box(gui, { Size = UDim2.new(0, 10, 0, 2), Position = UDim2.new(0.5, 8, 0.5, -1), BackgroundColor3 = Color3.fromRGB(255, 255, 255), BackgroundTransparency = 0.1 })
	ui.hit = label(gui, { Size = UDim2.new(0, 40, 0, 40), Position = UDim2.new(0.5, -20, 0.5, -20), Text = "X", TextSize = 30, Visible = false })

	-- Leben und Schild unten links
	local hpBack = box(gui, { Size = UDim2.new(0, 300, 0, 22), Position = UDim2.new(0, 24, 1, -70) })
	ui.hpFill = box(hpBack, { Size = UDim2.new(1, 0, 1, 0), BackgroundColor3 = Color3.fromRGB(90, 220, 90), BackgroundTransparency = 0 })
	ui.hpText = label(hpBack, { Size = UDim2.new(1, 0, 1, 0), TextSize = 14 })
	local shBack = box(gui, { Size = UDim2.new(0, 300, 0, 12), Position = UDim2.new(0, 24, 1, -40) })
	ui.shFill = box(shBack, { Size = UDim2.new(0, 0, 1, 0), BackgroundColor3 = Color3.fromRGB(90, 200, 255), BackgroundTransparency = 0 })
	ui.items = label(gui, { Size = UDim2.new(0, 500, 0, 22), Position = UDim2.new(0, 24, 1, -104), TextXAlignment = Enum.TextXAlignment.Left, TextSize = 16 })

	-- Waffen-Slots unten rechts
	local slots = box(gui, {
		Size = UDim2.new(0, 420, 0, 70), AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -24, 1, -24),
		BackgroundTransparency = 1,
	})
	mk("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Right, Padding = UDim.new(0, 10), SortOrder = Enum.SortOrder.LayoutOrder }, slots)
	ui.slots = {}
	for i = 1, ctx.Config.Player.InventorySlots do
		local frame = box(slots, { Size = UDim2.new(0, 200, 1, 0), LayoutOrder = i })
		local stroke = mk("UIStroke", { Color = Color3.fromRGB(255, 220, 60), Thickness = 3, Enabled = false }, frame)
		local name = label(frame, { Size = UDim2.new(1, -12, 0, 28), Position = UDim2.new(0, 8, 0, 4), TextXAlignment = Enum.TextXAlignment.Left, TextSize = 16 })
		local ammo = label(frame, { Size = UDim2.new(1, -12, 0, 30), Position = UDim2.new(0, 8, 0, 34), TextXAlignment = Enum.TextXAlignment.Left, TextSize = 22 })
		ui.slots[i] = { frame = frame, stroke = stroke, name = name, ammo = ammo }
	end

	-- Oben: Banner, Nebel, Lebende, Kills
	ui.banner = label(gui, { Size = UDim2.new(0, 800, 0, 40), Position = UDim2.new(0.5, -400, 0, 28), TextSize = 26 })
	ui.zone = label(gui, { Size = UDim2.new(0, 800, 0, 26), Position = UDim2.new(0.5, -400, 0, 72), TextSize = 18, TextColor3 = Color3.fromRGB(215, 170, 255) })
	ui.alive = label(gui, { Size = UDim2.new(0, 260, 0, 30), Position = UDim2.new(1, -284, 0, 24), TextXAlignment = Enum.TextXAlignment.Right, TextSize = 22 })
	ui.kills = label(gui, { Size = UDim2.new(0, 260, 0, 22), Position = UDim2.new(1, -284, 0, 54), TextXAlignment = Enum.TextXAlignment.Right, TextSize = 16 })
	ui.feed = box(gui, { Size = UDim2.new(0, 420, 0, 180), Position = UDim2.new(1, -444, 0, 90), BackgroundTransparency = 1 })
	mk("UIListLayout", { HorizontalAlignment = Enum.HorizontalAlignment.Right, Padding = UDim.new(0, 4), SortOrder = Enum.SortOrder.LayoutOrder }, ui.feed)

	-- Hinweise in der Mitte unten
	ui.notices = box(gui, { Size = UDim2.new(0, 560, 0, 200), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -110), BackgroundTransparency = 1 })
	mk("UIListLayout", { HorizontalAlignment = Enum.HorizontalAlignment.Center, Padding = UDim.new(0, 4), VerticalAlignment = Enum.VerticalAlignment.Bottom, SortOrder = Enum.SortOrder.LayoutOrder }, ui.notices)
end

-- Ältere Einträge fortschieben, damit die Liste nicht endlos wächst.
local function trim(container, maxCount)
	local children = {}
	for _, child in ipairs(container:GetChildren()) do
		if child:IsA("TextLabel") then
			children[#children + 1] = child
		end
	end
	for i = 1, #children - maxCount do
		children[i]:Destroy()
	end
end

local function fadeLater(l, after)
	task.delay(after, function()
		if l.Parent then
			TweenService:Create(l, TweenInfo.new(1), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
		end
	end)
end

local function notice(text, kind)
	local l = label(ui.notices, {
		Size = UDim2.new(1, 0, 0, 24), TextColor3 = NOTICE_COLORS[kind] or NOTICE_COLORS.info, TextSize = 18, Text = text,
	})
	trim(ui.notices, 5)
	fadeLater(l, 3)
	Debris:AddItem(l, 5)
end

local function killFeed(killer, victim, how)
	local text
	if killer ~= "" then
		text = killer .. "  ▸  " .. victim .. "   (" .. how .. ")"
	else
		text = victim .. "   (" .. how .. ")"
	end
	local l = label(ui.feed, { Size = UDim2.new(1, 0, 0, 22), TextXAlignment = Enum.TextXAlignment.Right, TextSize = 15, Text = text })
	trim(ui.feed, 6)
	fadeLater(l, 6)
	Debris:AddItem(l, 8)
end

local function hitMarker(head, killed)
	if killed then
		ui.hit.TextColor3 = Color3.fromRGB(255, 60, 60)
	elseif head then
		ui.hit.TextColor3 = Color3.fromRGB(255, 210, 60)
	else
		ui.hit.TextColor3 = Color3.fromRGB(255, 255, 255)
	end
	ui.hit.Visible = true
	task.delay(0.18, function()
		ui.hit.Visible = false
	end)
end

local function bannerText()
	local m = ctx.State.Match
	local s = ctx.State.Stats
	if m.Phase == "Lobby" then
		if m.Countdown > 0 then
			return "Start in " .. m.Countdown .. " s"
		end
		return string.format("Warten auf Spieler (%d/%d)", m.Total, ctx.Config.MinPlayers)
	elseif m.Phase == "Drop" then
		if s.Alive then
			return "Absprung! Leertaste zum Gleiten, dann landen"
		end
		return "Die Runde läuft – du spielst ab der nächsten mit"
	elseif m.Phase == "Ende" then
		if m.Winner == Players.LocalPlayer.DisplayName then
			return "SIEG! Du bist der letzte Überlebende"
		elseif m.Winner ~= "" then
			return "Sieger: " .. m.Winner
		end
		return "Runde vorbei – niemand hat gewonnen"
	end
	if s.Out and s.Placement > 0 then
		return "Ausgeschieden – Platz " .. s.Placement
	end
	return ""
end

local function render()
	local S = ctx.State.Stats
	local M = ctx.State.Match
	local Z = ctx.State.Zone
	local char = Players.LocalPlayer.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local root = char and char:FindFirstChild("HumanoidRootPart")
	local maxHp = ctx.Config.Player.MaxHealth
	local hp = hum and math.max(0, math.floor(hum.Health)) or 0

	ui.hpFill.Size = UDim2.new(ctx.Rules.clamp(hp / maxHp, 0, 1), 0, 1, 0)
	ui.hpText.Text = "Leben " .. hp .. " / " .. maxHp
	local shieldFrac = S.Shield / ctx.Config.Player.MaxShield
	ui.shFill.Size = UDim2.new(shieldFrac, 0, 1, 0)

	local items = S.Items or {}
	ui.items.Text = string.format("Material %d    Medkit %d    Verband %d    Schildtrank %d",
		S.Materials or 0, items.medkit or 0, items.bandage or 0, items.shieldpot or 0)

	for i, box_ in ipairs(ui.slots) do
		local slot = S.Slots and S.Slots[i]
		if slot then
			box_.name.Text = slot.Name
			box_.ammo.Text = slot.Mag .. " / " .. tostring((S.Ammo or {})[slot.Ammo] or 0)
		else
			box_.name.Text = "leer"
			box_.ammo.Text = ""
		end
		box_.stroke.Enabled = (i == S.Selected)
	end

	ui.banner.Text = bannerText()
	local zoneText = ""
	if M.Phase == "Fight" and Z.Known then
		if Z.Shrinking then
			zoneText = string.format("Der Nebel zieht sich zusammen – noch %d s", math.ceil(Z.NextIn))
		elseif Z.NextIn > 0 then
			zoneText = string.format("Nächste Verengung in %d s", math.ceil(Z.NextIn))
		else
			zoneText = "Endphase des Nebels"
		end
	end
	ui.zone.Text = zoneText

	local alive = (M.Phase == "Fight") and M.Alive or M.Total
	ui.alive.Text = "Lebende: " .. tostring(alive)
	ui.kills.Text = "Kills: " .. tostring(S.Kills or 0)

	local outside = false
	if M.Phase == "Fight" and Z.Known and root then
		outside = not ctx.Rules.insideCircle(root.Position.X, root.Position.Z, Z.Center.X, Z.Center.Z, Z.Radius)
	end
	ui.storm.BackgroundTransparency = outside and 0.72 or 1
end

function Hud.init(c)
	ctx = c
	build()
	ctx.Remotes.Notice.OnClientEvent:Connect(notice)
	ctx.Remotes.KillFeed.OnClientEvent:Connect(killFeed)
	ctx.Remotes.Hit.OnClientEvent:Connect(hitMarker)
end

function Hud.start()
	RunService.RenderStepped:Connect(render)
end

return Hud
