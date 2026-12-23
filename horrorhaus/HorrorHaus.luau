-- HORRORHAUS: baut die komplette Map in Roblox Studio.
-- Neues Baseplate-Projekt öffnen, alles hier kopieren, in die Command Bar einfügen, Enter.
-- 1 Einheit = 1 Stud. Vorderseite des Hauses zeigt nach +Z.
-- Ersetzt: Baseplate und SpawnLocation der Vorlage, Lichteffekte in Lighting,
-- sowie einen früheren Bau dieses Skripts. Strg+Z macht alles rückgängig.
local workspace = game:GetService("Workspace")
local ChangeHistoryService = game:GetService("ChangeHistoryService")
ChangeHistoryService:SetWaypoint("Vor HorrorHaus")
for _, name in { "HorrorHaus", "Baseplate", "SpawnLocation" } do
	local alt = workspace:FindFirstChild(name)
	if alt then
		alt.Parent = nil
	end
end

local M = Enum.Material
local V, rgb, rad = Vector3.new, Color3.fromRGB, math.rad

-- Eigener Zufallsgenerator, damit jeder Bau gleich aussieht.
local saat = 1337
local function zufall(a, b)
	saat = (saat * 16807) % 2147483647
	return a + (b - a) * saat / 2147483647
end

---------------------------------------------------------------- Grundbausteine
local F = {
	fassade = rgb(62, 60, 64), tapeteU = rgb(84, 52, 50), tapeteO = rgb(66, 76, 70),
	holz = rgb(74, 48, 32), dunkel = rgb(44, 29, 21), diele = rgb(88, 62, 42),
	stein = rgb(92, 92, 96), beton = rgb(70, 70, 72), metall = rgb(48, 48, 52),
	stoff = rgb(98, 26, 30), weiss = rgb(188, 182, 168), gras = rgb(48, 60, 38),
	erde = rgb(62, 48, 36), dach = rgb(38, 36, 42), flamme = rgb(255, 170, 80),
	gold = rgb(140, 108, 50), schwarz = rgb(14, 13, 15), putz = rgb(112, 104, 94),
}

local function ordner(name, eltern)
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = eltern
	return f
end
local map = Instance.new("Model")
map.Name = "HorrorHaus"
map.ModelStreamingMode = Enum.ModelStreamingMode.Persistent -- kleine Map, immer ganz laden
map.Parent = workspace

local function teil(eltern, name, groesse, cf, farbe, material, extra)
	extra = extra or {}
	local p = Instance.new(extra.klasse or "Part")
	p.Name = name
	p.Anchored = true
	p.Size = groesse
	p.CFrame = cf
	p.Color = farbe
	p.Material = material or M.Wood
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	if extra.form then
		p.Shape = extra.form
	end
	p.Transparency = extra.durch or 0
	p.CanCollide = extra.fest ~= false
	p.CastShadow = extra.schatten ~= false
	p.Parent = eltern
	return p
end

-- Achsenparalleler Quader von Ecke zu Ecke.
local function quader(eltern, name, x0, x1, y0, y1, z0, z1, farbe, material, extra)
	return teil(eltern, name, V(x1 - x0, y1 - y0, z1 - z0),
		CFrame.new((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), farbe, material, extra)
end

-- Möbel: eigenes Modell, dessen Teile relativ zu einem Punkt am Boden stehen.
local function moebel(eltern, name, x, y, z, dreh)
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = eltern
	local basis = CFrame.new(x, y, z) * CFrame.Angles(0, rad(dreh or 0), 0)
	local function add(n, sx, sy, sz, px, py, pz, farbe, material, extra)
		extra = extra or {}
		local r = extra.dreh or { 0, 0, 0 }
		return teil(m, n, V(sx, sy, sz),
			basis * CFrame.new(px, py, pz) * CFrame.Angles(rad(r[1]), rad(r[2]), rad(r[3])), farbe, material, extra)
	end
	return add, m, basis
end

-- Stehender Zylinder (Roblox-Zylinder liegen von Haus aus auf der X-Achse).
local function saeule(add, name, d, h, px, py, pz, farbe, material, extra)
	extra = extra or {}
	extra.form = Enum.PartType.Cylinder
	extra.dreh = { 0, 0, 90 }
	return add(name, h, d, d, px, py, pz, farbe, material, extra)
end

local function licht(eltern, farbe, reichweite, staerke, tag, schatten)
	local l = Instance.new("PointLight")
	l.Color = farbe
	l.Range = reichweite
	l.Brightness = staerke
	l.Shadows = schatten == true
	l.Parent = eltern
	if tag then
		l:AddTag(tag)
	end
	return l
end

local function drehpunkt(m, cf, tag, attribute)
	local p = teil(m, "Drehpunkt", V(0.2, 0.2, 0.2), cf, F.schwarz, M.SmoothPlastic, { durch = 1, fest = false, schatten = false })
	p.CanQuery = false
	m.PrimaryPart = p
	m:AddTag(tag)
	for k, v in attribute do
		m:SetAttribute(k, v)
	end
end

local function kerze(eltern, x, y, z, h, reichweite)
	local add = moebel(eltern, "Kerze", x, y, z)
	h = h or 0.8
	saeule(add, "Wachs", 0.35, h, 0, h / 2, 0, F.weiss, M.SmoothPlastic, { fest = false })
	local fl = add("Flamme", 0.16, 0.32, 0.16, 0, h + 0.18, 0, F.flamme, M.Neon, { fest = false, schatten = false })
	licht(fl, F.flamme, reichweite or 14, 1.1, "Kerzenlicht")
end

local function schrift(p, seite, text, farbe, px)
	local g = Instance.new("SurfaceGui")
	g.Face = seite
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = px or 40
	g.LightInfluence = 1
	local t = Instance.new("TextLabel")
	t.Size = UDim2.new(1, 0, 1, 0)
	t.BackgroundTransparency = 1
	t.Text = text
	t.TextScaled = true
	t.TextColor3 = farbe
	t.FontFace = Font.fromEnum(Enum.Font.Creepster)
	t.Parent = g
	g.Parent = p
end

---------------------------------------------------------------- Türen, Fenster, Wände
-- cf: Mitte der Öffnung am Boden, X-Achse läuft entlang der Wand.
local function tuer(eltern, cf, w, h, winkel, farbe)
	-- Rahmen
	for _, s in { -1, 1 } do
		teil(eltern, "Türrahmen", V(0.4, h, 1.4), cf * CFrame.new(s * (w / 2 - 0.2), h / 2, 0), F.dunkel, M.Wood)
	end
	teil(eltern, "Türrahmen", V(w, 0.4, 1.4), cf * CFrame.new(0, h - 0.2, 0), F.dunkel, M.Wood)

	local function fluegel(seite, breite)
		local m = Instance.new("Model")
		m.Name = "Tür"
		m.Parent = eltern
		local mitte = cf * CFrame.new(seite * (w / 2 - 0.4 - breite / 2), 0, 0)
		teil(m, "Blatt", V(breite - 0.05, h - 0.5, 0.35), mitte * CFrame.new(0, (h - 0.4) / 2 + 0.02, 0), farbe or F.holz, M.Wood)
		for _, v in { -1, 1 } do
			for _, y in { 0.27, 0.72 } do
				teil(m, "Füllung", V(breite * 0.66, h * 0.32, 0.08), mitte * CFrame.new(0, h * y, v * 0.2), F.dunkel, M.Wood, { fest = false })
			end
			teil(m, "Knauf", V(0.3, 0.3, 0.3), mitte * CFrame.new(-seite * (breite / 2 - 0.45), h * 0.46, v * 0.32), F.gold, M.Metal, { fest = false, form = Enum.PartType.Ball })
		end
		drehpunkt(m, cf * CFrame.new(seite * (w / 2 - 0.4), 0, 0), "HorrorTuer", { Winkel = winkel * -seite })
	end
	if w > 7 then
		fluegel(-1, (w - 0.8) / 2)
		fluegel(1, (w - 0.8) / 2)
	else
		fluegel(-1, w - 0.8)
	end
end

-- cf: Mitte des Fensters, +Z zeigt nach außen.
local function fenster(eltern, cf, w, h, bretter)
	teil(eltern, "Glas", V(w, h, 0.15), cf, rgb(110, 130, 150), M.Glass, { durch = 0.55, schatten = false })
	for _, s in { -1, 1 } do
		teil(eltern, "Fensterrahmen", V(0.35, h + 0.7, 1.3), cf * CFrame.new(s * w / 2, 0, 0), F.dunkel, M.Wood)
		teil(eltern, "Fensterrahmen", V(w - 0.35, 0.35, 1.3), cf * CFrame.new(0, s * h / 2, 0), F.dunkel, M.Wood)
	end
	teil(eltern, "Sprosse", V(0.2, h - 0.35, 0.3), cf, F.dunkel, M.Wood)
	teil(eltern, "Sprosse", V(w - 0.35, 0.2, 0.3), cf * CFrame.new(0, h * 0.1, 0), F.dunkel, M.Wood)
	if bretter then
		for i = 1, 3 do
			teil(eltern, "Brett", V(w + 1.6, 0.9, 0.2),
				cf * CFrame.new(zufall(-0.3, 0.3), (i - 2) * h * 0.3, 0.8 + i * 0.03) * CFrame.Angles(0, 0, rad(zufall(-14, 14))),
				rgb(82, 66, 50), M.WoodPlanks)
		end
	end
end

-- Wand mit Öffnungen. achse "x": läuft entlang X bei z = fest; "z" umgekehrt.
-- schichten: { {versatz, dicke, farbe, material}, ... }
-- oeffnungen: { {art, mitte, breite, unterkante, höhe, ...}, ... } nach mitte sortiert
local function wand(eltern, achse, fest, von, bis, y0, y1, schichten, oeffnungen)
	local function stueck(a, b, u, o)
		if b - a < 0.01 or o - u < 0.01 then
			return
		end
		for _, s in schichten do
			local m = fest + s[1]
			if achse == "x" then
				quader(eltern, "Wand", a, b, u, o, m - s[2] / 2, m + s[2] / 2, s[3], s[4])
			else
				quader(eltern, "Wand", m - s[2] / 2, m + s[2] / 2, u, o, a, b, s[3], s[4])
			end
		end
	end
	local pos = von
	for _, o in oeffnungen or {} do
		local a, b, u, ob = o.mitte - o.w / 2, o.mitte + o.w / 2, y0 + (o.y or 0), y0 + (o.y or 0) + o.h
		stueck(pos, a, y0, y1)
		stueck(a, b, y0, u)
		stueck(a, b, ob, y1)
		pos = b
		local cf
		if achse == "x" then
			cf = CFrame.new(o.mitte, u, fest) * CFrame.Angles(0, if fest < 0 then math.pi else 0, 0)
		else
			cf = CFrame.new(fest, u, o.mitte) * CFrame.Angles(0, if fest < 0 then -math.pi / 2 else math.pi / 2, 0)
		end
		if o.art == "tuer" then
			tuer(eltern, cf, o.w, o.h, o.winkel or 95, o.farbe)
		elseif o.art == "fenster" then
			fenster(eltern, cf * CFrame.new(0, o.h / 2, 0), o.w, o.h, o.bretter)
		end
	end
	stueck(pos, bis, y0, y1)
end

-- Boden/Decke mit einem rechteckigen Loch.
local function platteMitLoch(eltern, name, x0, x1, y0, y1, z0, z1, lx0, lx1, lz0, lz1, farbe, material)
	local function p(a, b, c, d)
		if b - a > 0.01 and d - c > 0.01 then
			quader(eltern, name, a, b, y0, y1, c, d, farbe, material)
		end
	end
	p(x0, x1, z0, lz0)
	p(x0, x1, lz1, z1)
	p(x0, lx0, lz0, lz1)
	p(lx1, x1, lz0, lz1)
end

---------------------------------------------------------------- Rohbau
-- Erdgeschoss-Boden 1, Obergeschoss-Boden 16, Dachboden 31, Kellerboden -13
local EG, OG, KG = 1, 16, -13
local bau = ordner("Gebäude", map)
local waende, boeden = ordner("Wände", bau), ordner("Böden", bau)

platteMitLoch(boeden, "Boden EG", -39.5, 39.5, 0, 1, -29.5, 29.5, 31.5, 39.5, -27, -5, F.diele, M.WoodPlanks)
platteMitLoch(boeden, "Boden OG", -39.5, 39.5, 15, 16, -29.5, 29.5, -11.5, -3, -14.5, 8, F.diele, M.WoodPlanks)
quader(boeden, "Decke OG", -40.5, 40.5, 30, 31, -30.5, 30.5, F.dunkel, M.WoodPlanks)

local function fe(mitte, bretter, w, y, h)
	return { art = "fenster", mitte = mitte, w = w or 6, y = y or 4, h = h or 7, bretter = bretter }
end
local function tu(mitte, winkel, w, h)
	return { art = "tuer", mitte = mitte, w = w or 5.4, h = h or 8.5, winkel = winkel }
end

for etage = 1, 2 do
	local y0, y1 = if etage == 1 then 0 else 15, if etage == 1 then 15 else 30
	local tapete = if etage == 1 then F.tapeteU else F.tapeteO
	-- Außenwände beginnen eine Stufe unter dem Fußboden
	local function aussen(s)
		return { { s * 0.25, 0.5, F.fassade, M.WoodPlanks }, { -s * 0.25, 0.5, tapete, M.Fabric } }
	end
	local vorn = { fe(-31, etage == 1, nil, 5), fe(-20, false, nil, 5) }
	if etage == 1 then
		local haustuer = tu(0, -95, 8.4, 9.5)
		haustuer.y = 1
		haustuer.farbe = rgb(70, 24, 22)
		table.insert(vorn, haustuer)
	else
		table.insert(vorn, fe(0, false, 8, 5))
	end
	table.insert(vorn, fe(20, etage == 2, nil, 5))
	table.insert(vorn, fe(31, false, nil, 5))
	wand(waende, "x", 30, -40.5, 40.5, y0, y1, aussen(1), vorn)
	wand(waende, "x", -30, -40.5, 40.5, y0, y1, aussen(-1),
		{ fe(-26, etage == 1, nil, 5), fe(0, false, nil, 5), fe(20, true, nil, 5) })
	wand(waende, "z", -40, -29.5, 29.5, y0, y1, aussen(-1),
		if etage == 1 then { fe(-15, false, nil, 5) } else { fe(-19, true, nil, 5), fe(11, false, nil, 5) })
	wand(waende, "z", 40, -29.5, 29.5, y0, y1, aussen(1),
		if etage == 1 then { fe(15, true, nil, 5) } else { fe(-15, false, nil, 5), fe(15, false, nil, 5) })

	-- Innenwände
	local b0, b1 = y0 + 1, y1
	local innen = { { 0, 1, tapete, M.Fabric } }
	wand(waende, "z", -12, -29.5, 29.5, b0, b1, innen, { tu(-22, 95), tu(18, 95) })
	wand(waende, "z", 12, -29.5, 29.5, b0, b1, innen, { tu(-15, 95), tu(18, 95) })
	wand(waende, "x", 0, 12.5, 39.5, b0, b1, innen)
	if etage == 1 then
		wand(waende, "x", 0, -39.5, -12.5, b0, b1, innen, { { art = "bogen", mitte = -26, w = 10, h = 10 } })
		-- Abgetrennter Kellerabgang neben der Küche
		wand(waende, "z", 31, -29.5, -0.5, b0, b1, innen, { tu(-3.5, 95, 5, 8.5) })
	else
		wand(waende, "x", -8, -39.5, -12.5, b0, b1, innen)
	end
end

-- Fußleisten in den Fluren
for _, y in { EG, OG } do
	for _, x in { -11.4, 11.4 } do
		for _, s in (if x < 0 then { { -29.5, -24.7 }, { -19.3, 15.3 }, { 20.7, 29.5 } } else { { -29.5, -17.7 }, { -12.3, 15.3 }, { 20.7, 29.5 } }) do
			quader(waende, "Leiste", x - 0.1, x + 0.1, y, y + 1, s[1], s[2], F.dunkel, M.Wood, { fest = false })
		end
	end
end

-- Haupttreppe
local treppe = ordner("Haupttreppe", bau)
for i = 1, 15 do
	local z1 = 8 - 1.5 * (i - 1)
	quader(treppe, "Stufe", -11.5, -3, EG, EG + i, z1 - 1.5, z1, F.holz, M.WoodPlanks)
	if i < 15 then
		quader(treppe, "Läufer", -9.5, -5, EG + i, EG + i + 0.06, z1 - 1.5, z1, F.stoff, M.Fabric, { fest = false })
	end
	quader(treppe, "Geländerstab", -3.35, -3.1, EG + i, EG + i + 3, z1 - 0.9, z1 - 0.65, F.dunkel, M.Wood)
end
do
	local a, b = V(-3.22, EG + 1 + 3, 8.4), V(-3.22, EG + 15 + 3, 8 - 21)
	teil(treppe, "Handlauf", V(0.45, 0.35, (b - a).Magnitude), CFrame.lookAt((a + b) / 2, b), F.dunkel, M.Wood)
	quader(treppe, "Pfosten", -3.6, -2.8, EG, EG + 4.6, 8, 8.8, F.dunkel, M.Wood)
end
-- Geländer oben um das Treppenloch
quader(treppe, "Handlauf", -2.95, -2.5, OG + 3, OG + 3.35, -14.5, 8.5, F.dunkel, M.Wood)
quader(treppe, "Handlauf", -11.5, -2.5, OG + 3, OG + 3.35, 8.05, 8.5, F.dunkel, M.Wood)
for z = -14.3, 8, 1.5 do
	quader(treppe, "Geländerstab", -2.85, -2.6, OG, OG + 3, z, z + 0.25, F.dunkel, M.Wood)
end
for x = -11.3, -3, 1.5 do
	quader(treppe, "Geländerstab", x, x + 0.25, OG, OG + 3, 8.15, 8.4, F.dunkel, M.Wood)
end

-- Keller
local keller = ordner("Keller", bau)
quader(keller, "Kellerboden", -13, 41, KG - 1, KG, -31, 1, rgb(58, 56, 54), M.Cobblestone)
for _, w in {
	{ -13, 41, -31, -30 }, { -13, 41, 0, 1 }, { -13, -12, -30, 0 }, { 40, 41, -30, 0 },
} do
	quader(keller, "Kellerwand", w[1], w[2], KG, 0, w[3], w[4], F.beton, M.Brick)
end
wand(keller, "z", 12, -30, 0, KG, 0, { { 0, 1, F.beton, M.Brick } }, { tu(-15, 95) })
for i = 1, 13 do
	local z1 = -5 - 1.5 * (i - 1)
	quader(keller, "Kellerstufe", 31.5, 40, KG, EG - i, z1 - 1.5, z1, F.stein, M.Concrete)
end
quader(keller, "Treppenwand", 30.5, 31.5, KG, 0, -26, 0, F.beton, M.Brick)
quader(keller, "Treppenabschluss", 31.5, 40, KG, 0, -5, 0, F.beton, M.Brick)

---------------------------------------------------------------- Dach, Gaube, Schornstein, Veranda
local dach = ordner("Dach", bau)
do
	local anstieg, lauf, ueber = 22, 30.5, 3
	local a = math.atan(anstieg / lauf)
	local laenge = (lauf + ueber) / math.cos(a)
	local mitte = (lauf + ueber) / 2
	for _, s in { -1, 1 } do
		teil(dach, "Dachfläche", V(88, 1, laenge),
			CFrame.new(0, 53 - mitte * math.tan(a) + 0.5 / math.cos(a), s * mitte) * CFrame.Angles(s * a, 0, 0), F.dach, M.Slate)
		for _, x in { -40, 40 } do
			teil(dach, "Giebel", V(1, anstieg, lauf), CFrame.new(x, 31 + anstieg / 2, s * lauf / 2) * CFrame.Angles(0, if s > 0 then math.pi else 0, 0),
				F.fassade, M.WoodPlanks, { klasse = "WedgePart" })
		end
	end
	quader(dach, "First", -44, 44, 53.3, 54.4, -0.7, 0.7, F.schwarz, M.Metal)
	-- Gaube mit Silhouette im Fenster
	quader(dach, "Gaube", -6, 6, 34, 43, 12, 26, F.fassade, M.WoodPlanks)
	for _, s in { -1, 1 } do
		teil(dach, "Gaubendach", V(17, 5, 7), CFrame.new(s * 3.5, 45.5, 18.5) * CFrame.Angles(0, -s * math.pi / 2, 0), F.dach, M.Slate, { klasse = "WedgePart" })
	end
	local glut = quader(dach, "Dachbodenfenster", -2.6, 2.6, 35.8, 42, 26, 26.1, rgb(190, 84, 34), M.Neon, { schatten = false })
	licht(glut, rgb(255, 110, 50), 22, 1.4, "Kerzenlicht")
	quader(dach, "Silhouette", -1, 1, 35.8, 39.2, 26.1, 26.16, F.schwarz, M.SmoothPlastic)
	teil(dach, "Silhouette", V(0.08, 1.5, 1.5), CFrame.new(0, 39.9, 26.13) * CFrame.Angles(0, math.pi / 2, 0), F.schwarz, M.SmoothPlastic, { form = Enum.PartType.Cylinder })
	for _, x in { -2.8, 0, 2.8 } do
		quader(dach, "Rahmen", x - 0.18, x + 0.18, 35.6, 42.2, 26.1, 26.4, F.dunkel, M.Wood)
	end
	for _, y in { 35.6, 39, 42.2 } do
		quader(dach, "Rahmen", -3, 3, y - 0.18, y + 0.18, 26.1, 26.35, F.dunkel, M.Wood)
	end
	quader(dach, "Schornstein", -44.5, -40.5, 0, 58, 12, 18, F.stein, M.Brick)
	quader(dach, "Schornsteinkopf", -45, -40, 58, 59, 11.5, 18.5, F.beton, M.Concrete)
end

local veranda = ordner("Veranda", bau)
quader(veranda, "Boden", -18, 18, 0, 1, 30.5, 42, F.diele, M.WoodPlanks)
quader(veranda, "Stufe", -5, 5, 0, 0.5, 42, 43.5, F.diele, M.WoodPlanks)
teil(veranda, "Vordach", V(39, 0.6, 13.5), CFrame.new(0, 13.4, 36.8) * CFrame.Angles(rad(9), 0, 0), F.dach, M.Slate)
for _, x in { -17, -6, 6, 17 } do
	quader(veranda, "Pfosten", x - 0.5, x + 0.5, 1, 12.4, 40.5, 41.5, F.fassade, M.Wood)
end
for _, s in { -1, 1 } do
	quader(veranda, "Geländer", s * 11.5 - 5, s * 11.5 + 5, 4, 4.4, 40.8, 41.2, F.fassade, M.Wood)
	quader(veranda, "Geländer", s * 17 - 0.2, s * 17 + 0.2, 4, 4.4, 30.5, 40.5, F.fassade, M.Wood)
	for x = 7.5, 15.5, 1.6 do
		quader(veranda, "Stab", s * x - 0.15, s * x + 0.15, 1, 4, 40.85, 41.15, F.fassade, M.Wood)
	end
end
do
	local add, m, basis = moebel(veranda, "Laterne", 0, 12.6, 37)
	saeule(add, "Kette", 0.12, 1.6, 0, -0.8, 0, F.metall, M.Metal, { fest = false })
	local g = add("Glas", 0.9, 1.2, 0.9, 0, -2.2, 0, F.flamme, M.Neon, { fest = false, schatten = false })
	add("Deckel", 1.3, 0.25, 1.3, 0, -1.55, 0, F.metall, M.Metal, { fest = false })
	licht(g, F.flamme, 26, 1.5, "Flackerlicht", true)
	drehpunkt(m, basis, "Schwingt", { Winkel = 7, Tempo = 1.5 })
end

---------------------------------------------------------------- Möbel-Vorlagen
local function stuhl(e, x, y, z, dreh, umgekippt)
	local cf = CFrame.new(x, y, z) * CFrame.Angles(0, rad(dreh), 0)
	if umgekippt then
		cf = cf * CFrame.new(0, 1.05, 0) * CFrame.Angles(rad(90), 0, 0)
	end
	local m = Instance.new("Model")
	m.Name = "Stuhl"
	m.Parent = e
	local function a(sx, sy, sz, px, py, pz)
		teil(m, "Teil", V(sx, sy, sz), cf * CFrame.new(px, py, pz), F.holz, M.Wood)
	end
	a(2, 0.3, 2, 0, 2, 0)
	a(2, 3, 0.3, 0, 3.6, -0.85)
	for _, sx in { -0.8, 0.8 } do
		for _, sz in { -0.8, 0.8 } do
			a(0.3, 1.9, 0.3, sx, 0.95, sz)
		end
	end
end

local function tisch(e, name, x, y, z, w, h, t, dreh, farbe)
	local add, m = moebel(e, name, x, y, z, dreh)
	add("Platte", w, 0.35, t, 0, h, 0, farbe or F.holz, M.Wood)
	for _, sx in { -1, 1 } do
		for _, sz in { -1, 1 } do
			add("Bein", 0.4, h - 0.17, 0.4, sx * (w / 2 - 0.4), (h - 0.17) / 2, sz * (t / 2 - 0.4), farbe or F.holz, M.Wood)
		end
	end
	return add, m
end

-- Rückwand liegt bei lokal z = 0, Vorderseite zeigt nach +Z.
local function regal(e, x, y, z, dreh, w, h, luecken)
	local add = moebel(e, "Bücherregal", x, y, z, dreh)
	add("Rückwand", w, h, 0.2, 0, h / 2, 0.1, F.dunkel, M.Wood)
	add("Seite", 0.3, h, 1.6, -w / 2 + 0.15, h / 2, 1, F.dunkel, M.Wood)
	add("Seite", 0.3, h, 1.6, w / 2 - 0.15, h / 2, 1, F.dunkel, M.Wood)
	local faecher = math.floor(h / 2.2)
	for i = 0, faecher do
		local hy = 0.15 + i * (h - 0.3) / faecher
		add("Brett", w - 0.6, 0.3, 1.6, 0, hy, 1, F.dunkel, M.Wood)
		if i < faecher then
			local px = -w / 2 + 0.4
			while px < w / 2 - 1.6 do
				local bw = zufall(0.7, 1.5)
				if zufall(0, 1) > (luecken or 0.25) then
					local bh = zufall(1.2, 1.65)
					local farben = { rgb(90, 30, 28), rgb(36, 52, 44), rgb(40, 40, 66), rgb(96, 74, 44), rgb(54, 42, 38) }
					add("Bücher", bw - 0.06, bh, 1, px + bw / 2, hy + 0.15 + bh / 2, 0.8, farben[math.floor(zufall(1, 5.99))], M.Fabric, { fest = false })
				end
				px = px + bw
			end
		end
	end
end

-- Bild an der Wand; dreh wie beim Regal, Rückseite bei lokal z = 0.
local function gemaelde(e, x, y, z, dreh, w, h, schief)
	local add = moebel(e, "Gemälde", x, y, z, dreh)
	local r = { 0, 0, schief or 0 }
	local o = { fest = false, dreh = r }
	add("Rahmen", w, h, 0.2, 0, 0, 0.1, F.gold, M.Wood, o)
	add("Leinwand", w - 0.5, h - 0.5, 0.1, 0, 0, 0.2, rgb(34, 30, 26), M.Fabric, o)
	add("Kopf", 0.04, 1.1, 1.1, 0, h * 0.12, 0.27, rgb(150, 138, 118), M.SmoothPlastic, { fest = false, form = Enum.PartType.Cylinder, dreh = { 0, 90, 0 } })
	add("Gewand", w * 0.5, h * 0.35, 0.05, 0, -h * 0.2, 0.27, F.schwarz, M.SmoothPlastic, { fest = false })
	for _, s in { -0.22, 0.22 } do
		add("Auge", 0.15, 0.15, 0.04, s, h * 0.15, 0.3, F.schwarz, M.SmoothPlastic, { fest = false })
	end
end

local function schrank(e, x, y, z, dreh, w, h, farbe)
	local add = moebel(e, "Schrank", x, y, z, dreh)
	farbe = farbe or F.dunkel
	add("Korpus", w, h, 2.4, 0, h / 2, 1.2, farbe, M.Wood)
	add("Gesims", w + 0.5, 0.4, 2.8, 0, h + 0.2, 1.3, farbe, M.Wood)
	for _, s in { -1, 1 } do
		add("Tür", w / 2 - 0.2, h - 0.8, 0.12, s * w / 4, h / 2, 2.45, F.holz, M.Wood, { fest = false })
		add("Griff", 0.15, 0.8, 0.15, s * 0.4, h / 2, 2.6, F.gold, M.Metal, { fest = false })
	end
end

local function teppich(e, x, y, z, w, t, farbe)
	quader(e, "Teppichrand", x - w / 2, x + w / 2, y, y + 0.06, z - t / 2, z + t / 2, F.gold, M.Fabric, { fest = false })
	quader(e, "Teppich", x - w / 2 + 0.5, x + w / 2 - 0.5, y + 0.03, y + 0.1, z - t / 2 + 0.5, z + t / 2 - 0.5, farbe or F.stoff, M.Fabric, { fest = false })
end

local function deckenlampe(e, x, decke, z, reichweite, staerke)
	local add = moebel(e, "Deckenlampe", x, decke, z)
	saeule(add, "Kabel", 0.12, 1.8, 0, -0.9, 0, F.schwarz, M.Metal, { fest = false })
	saeule(add, "Schirm", 1.8, 0.4, 0, -1.8, 0, F.metall, M.Metal, { fest = false })
	local b = add("Birne", 0.6, 0.6, 0.6, 0, -2.2, 0, rgb(255, 214, 150), M.Neon, { fest = false, schatten = false, form = Enum.PartType.Ball })
	licht(b, rgb(255, 200, 135), reichweite or 26, staerke or 0.8, "Flackerlicht", true)
end

local function puppe(e, x, y, z, dreh, g)
	g = g or 1
	local add = moebel(e, "Puppe", x, y, z, dreh)
	local o = { fest = false }
	add("Kleid", 0.8 * g, 0.9 * g, 0.6 * g, 0, 0.45 * g, 0, rgb(120, 90, 96), M.Fabric, o)
	add("Kopf", 0.7 * g, 0.7 * g, 0.7 * g, 0, 1.2 * g, 0, rgb(200, 188, 172), M.SmoothPlastic, { fest = false, form = Enum.PartType.Ball })
	for _, s in { -1, 1 } do
		add("Auge", 0.12 * g, 0.12 * g, 0.08 * g, s * 0.15 * g, 1.25 * g, 0.33 * g, F.schwarz, M.SmoothPlastic, o)
		add("Bein", 0.2 * g, 0.2 * g, 0.6 * g, s * 0.2 * g, 0.12 * g, 0.5 * g, rgb(200, 188, 172), M.SmoothPlastic, o)
	end
end

---------------------------------------------------------------- Räume
local raeume = ordner("Räume", map)

do -- Eingangshalle
	local r = ordner("Eingangshalle", raeume)
	teppich(r, 3, EG, 18, 7, 20)
	local add, m, basis = moebel(r, "Kronleuchter", 2, 15, 18)
	saeule(add, "Kette", 0.2, 3, 0, -1.5, 0, F.metall, M.Metal, { fest = false })
	saeule(add, "Ring", 5, 0.25, 0, -3.1, 0, F.gold, M.Metal, { fest = false })
	for i = 0, 5 do
		local w = i * math.pi / 3
		saeule(add, "Kerze", 0.25, 0.7, math.cos(w) * 2.2, -2.65, math.sin(w) * 2.2, F.weiss, M.SmoothPlastic, { fest = false })
		add("Flamme", 0.16, 0.3, 0.16, math.cos(w) * 2.2, -2.15, math.sin(w) * 2.2, F.flamme, M.Neon, { fest = false, schatten = false })
	end
	local kern = add("Lichtquelle", 0.3, 0.3, 0.3, 0, -3.5, 0, F.gold, M.Metal, { fest = false, schatten = false })
	licht(kern, F.flamme, 30, 1.2, "Kerzenlicht", true)
	drehpunkt(m, basis, "Schwingt", { Winkel = 4, Tempo = 0.9 })

	local uhr = moebel(r, "Standuhr", 11.5, EG, 6, -90)
	uhr("Korpus", 2.4, 8, 1.6, 0, 4, 0.8, F.dunkel, M.Wood)
	uhr("Kopf", 3, 2.6, 2, 0, 9, 1, F.dunkel, M.Wood)
	uhr("Zifferblatt", 0.1, 2, 2, 0, 9, 2.02, F.weiss, M.SmoothPlastic, { form = Enum.PartType.Cylinder, dreh = { 0, 90, 0 }, fest = false })
	uhr("Zeiger", 0.12, 0.9, 0.05, 0, 9.35, 2.1, F.schwarz, M.Metal, { fest = false })
	uhr("Zeiger", 0.12, 0.6, 0.05, 0.15, 9.2, 2.1, F.schwarz, M.Metal, { fest = false, dreh = { 0, 0, -30 } })
	uhr("Pendel", 1.4, 5, 0.05, 0, 4, 1.62, F.gold, M.Metal, { fest = false })

	tisch(r, "Konsole", 10, EG, 26, 4, 3, 1.8, 90)
	kerze(r, 10, EG + 3.17, 27, 1)
	gemaelde(r, 11.5, EG + 7.5, 26, -90, 3, 4, 6)
	gemaelde(r, 11.5, EG + 7, 0, -90, 4, 5)
	gemaelde(r, 11.5, EG + 7, -7, -90, 3, 4, -9)
	gemaelde(r, -11.5, EG + 7.5, 26, 90, 3, 4)
	deckenlampe(r, 4, 15, -20, 22, 0.6)
end

do -- Wohnzimmer
	local r = ordner("Wohnzimmer", raeume)
	teppich(r, -26, EG, 15, 14, 12, rgb(52, 46, 62))
	local k = moebel(r, "Kamin", -39.5, EG, 15, 90)
	k("Mauer", 3, 9, 2, -3.5, 4.5, 1, F.stein, M.Brick)
	k("Mauer", 3, 9, 2, 3.5, 4.5, 1, F.stein, M.Brick)
	k("Mauer", 4, 4, 2, 0, 7, 1, F.stein, M.Brick)
	k("Sims", 11, 0.5, 2.8, 0, 9.25, 1.4, F.dunkel, M.Wood)
	k("Rückwand", 4, 5, 0.3, 0, 2.5, 0.15, F.schwarz, M.Brick)
	k("Scheit", 3, 0.6, 0.6, 0, 0.4, 1, F.dunkel, M.Wood)
	local glut = k("Glut", 2.4, 0.3, 0.9, 0, 0.8, 1, rgb(255, 90, 30), M.Neon, { fest = false, schatten = false })
	licht(glut, rgb(255, 110, 45), 26, 1.8, "Kerzenlicht", true)
	gemaelde(r, -39.5, EG + 12, 15, 90, 5, 3.4, 3)

	local s = moebel(r, "Sofa", -20.5, EG, 15, -90)
	s("Sitz", 8, 1.6, 3.2, 0, 1.2, 0, F.stoff, M.Fabric)
	s("Lehne", 8, 3.4, 1, 0, 2.6, -1.9, F.stoff, M.Fabric)
	for _, v in { -1, 1 } do
		s("Armlehne", 1, 2.6, 3.4, v * 4.3, 1.7, -0.1, F.stoff, M.Fabric)
	end
	tisch(r, "Couchtisch", -26.5, EG, 15, 5, 1.7, 3, 90)
	kerze(r, -26.5, EG + 1.87, 16, 0.9)

	local w, m, basis = moebel(r, "Schaukelstuhl", -33, EG + 0.35, 7, 140)
	w("Sitz", 2.4, 0.3, 2.4, 0, 2, 0, F.holz, M.Wood)
	w("Lehne", 2.4, 4, 0.3, 0, 4, -1.2, F.holz, M.Wood, { dreh = { -10, 0, 0 } })
	for _, v in { -1, 1 } do
		w("Kufe", 0.3, 0.3, 4.4, v, 0, 0, F.holz, M.Wood)
		w("Bein", 0.3, 1.9, 0.3, v, 1, 0.9, F.holz, M.Wood)
		w("Bein", 0.3, 1.9, 0.3, v, 1, -0.9, F.holz, M.Wood)
		w("Armlehne", 0.3, 0.25, 2.2, v * 1.2, 3.3, 0, F.holz, M.Wood)
	end
	drehpunkt(m, basis, "Schwingt", { Winkel = 6, Tempo = 1.8 })

	local tv = moebel(r, "Alter Fernseher", -16, EG, 3, -35)
	tv("Tisch", 4, 2, 2.4, 0, 1, 0, F.dunkel, M.Wood)
	tv("Gehäuse", 3.6, 3, 2.2, 0, 3.5, 0, F.holz, M.Wood)
	local bild = tv("Bildschirm", 2.4, 2.2, 0.1, -0.4, 3.5, 1.12, rgb(130, 150, 165), M.Neon, { schatten = false })
	licht(bild, rgb(150, 180, 210), 14, 1, "Flackerlicht")
	regal(r, -34, EG, 0.5, 0, 6, 9)
end

do -- Esszimmer
	local r = ordner("Esszimmer", raeume)
	tisch(r, "Esstisch", -27, EG, -15, 14, 3.2, 5)
	for i = 0, 3 do
		stuhl(r, -32 + i * 3.4, EG, -19, 0)
		if i ~= 2 then
			stuhl(r, -32 + i * 3.4, EG, -11, 180)
		end
	end
	stuhl(r, -35, EG, -5.5, 40, true)
	for i = 0, 3 do
		for _, z in { -16.6, -13.4 } do
			local add = moebel(r, "Gedeck", -32 + i * 3.4, EG + 3.38, z)
			saeule(add, "Teller", 1.3, 0.1, 0, 0.05, 0, F.weiss, M.Marble, { fest = false })
		end
	end
	kerze(r, -30.5, EG + 3.38, -15, 1.2, 18)
	kerze(r, -23.5, EG + 3.38, -15, 0.7, 18)
	schrank(r, -39.5, EG, -25, 90, 6, 9)
	gemaelde(r, -36, EG + 7.5, -0.5, 180, 4, 5, 5)
	deckenlampe(r, -27, 15, -15, 24, 0.5)
end

do -- Bibliothek
	local r = ordner("Bibliothek", raeume)
	for i = 0, 3 do
		regal(r, 16.5 + i * 6.4, EG, 0.5, 0, 6, 12)
	end
	regal(r, 39.5, EG, 25, -90, 8, 12)
	regal(r, 24, EG, 12, 0, 8, 9, 0.5)
	regal(r, 24, EG, 12, 180, 8, 9, 0.4)
	teppich(r, 29, EG, 21, 12, 9, rgb(40, 56, 46))
	tisch(r, "Schreibtisch", 30, EG, 22, 7, 3.1, 3.4, 0, F.dunkel)
	stuhl(r, 30, EG, 25.4, 180)
	kerze(r, 32.4, EG + 3.27, 22, 0.9, 18)
	local s = moebel(r, "Schädel", 28, EG + 3.27, 22, 170)
	s("Schädel", 0.9, 0.9, 0.9, 0, 0.65, 0, F.weiss, M.Limestone, { form = Enum.PartType.Ball, fest = false })
	s("Kiefer", 0.5, 0.35, 0.5, 0, 0.18, 0.2, F.weiss, M.Limestone, { fest = false })
	for _, v in { -0.18, 0.18 } do
		s("Auge", 0.2, 0.22, 0.1, v, 0.68, 0.42, F.schwarz, M.SmoothPlastic, { fest = false })
	end
	for _ = 1, 9 do
		local add = moebel(r, "Buch", zufall(17, 36), EG, zufall(15, 19), zufall(0, 360))
		add("Buch", 1.1, 0.3, 1.5, 0, 0.15, 0, rgb(70, 34, 30), M.Fabric, { fest = false })
	end
	deckenlampe(r, 24, 15, 20, 24, 0.5)
end

do -- Küche
	local r = ordner("Küche", raeume)
	quader(r, "Fliesen", 12.5, 30.5, EG, EG + 0.05, -29.5, -0.5, rgb(104, 104, 96), M.CeramicTiles, { fest = false })
	local z = moebel(r, "Küchenzeile", 21, EG, -29.5)
	z("Unterschrank", 16, 3, 2.6, 0, 1.5, 1.3, rgb(82, 86, 78), M.Wood)
	z("Arbeitsplatte", 16.2, 0.3, 2.9, 0, 3.15, 1.45, F.stein, M.Marble)
	for i = -3, 3 do
		z("Front", 2, 2.4, 0.1, i * 2.2, 1.5, 2.65, F.putz, M.Wood, { fest = false })
	end
	z("Spüle", 2.6, 0.1, 1.8, 0, 3.34, 1.4, F.metall, M.DiamondPlate, { fest = false })
	z("Hängeschrank", 3.6, 3, 1.5, -6.2, 8, 0.75, rgb(82, 86, 78), M.Wood)
	local h = moebel(r, "Herd", 13, EG, -24, 90)
	h("Korpus", 3.4, 3.3, 2.8, 0, 1.65, 1.2, F.metall, M.Metal)
	h("Ofentür", 2.6, 1.8, 0.1, 0, 1.3, 2.65, F.schwarz, M.Glass, { fest = false })
	saeule(h, "Topf", 1.6, 1.2, 0.7, 3.9, 1.2, F.metall, M.CorrodedMetal)
	local k = moebel(r, "Kühlschrank", 13, EG, -5, 90)
	k("Korpus", 3.2, 7, 2.4, 0, 3.5, 1.2, F.weiss, M.CorrodedMetal)
	k("Tür", 3.2, 6.8, 0.3, -2.2, 3.5, 3.6, F.weiss, M.CorrodedMetal, { dreh = { 0, -70, 0 } })
	local innen = k("Innenlicht", 2.6, 6, 0.05, 0, 3.5, 2.42, rgb(150, 175, 170), M.Neon, { schatten = false, fest = false })
	licht(innen, rgb(170, 210, 200), 12, 0.8, "Flackerlicht")
	tisch(r, "Hacktisch", 22, EG, -15, 6, 3.2, 3.6)
	local b = moebel(r, "Messer", 22, EG + 3.37, -15, 25)
	b("Klinge", 1.5, 0.06, 0.4, 0.4, 0.05, 0, rgb(150, 150, 155), M.Metal, { fest = false })
	b("Griff", 0.9, 0.14, 0.25, -0.8, 0.08, 0, F.dunkel, M.Wood, { fest = false })
	-- Warnung neben der Kellertür
	local w = quader(r, "Warnung", 30.42, 30.5, EG + 4, EG + 9, -17, -8, F.tapeteU, M.Fabric, { durch = 1, fest = false, schatten = false })
	schrift(w, Enum.NormalId.Left, "GEH NICHT\nIN DEN KELLER", rgb(130, 12, 12))
	deckenlampe(r, 22, 15, -14, 26, 0.7)
	deckenlampe(r, 35.5, 15, -10, 22, 0.35)
end

do -- Elternschlafzimmer
	local r = ordner("Schlafzimmer", raeume)
	teppich(r, -31, OG, 18, 14, 12)
	local b = moebel(r, "Himmelbett", -39.5, OG, 20, 90)
	b("Gestell", 8, 1.4, 10, 0, 1, 5.2, F.dunkel, M.Wood)
	b("Matratze", 7.4, 1, 9.4, 0, 2.2, 5.2, F.weiss, M.Fabric)
	b("Decke", 7.7, 0.4, 6, 0, 2.7, 6.8, F.stoff, M.Fabric)
	b("Kopfteil", 8, 6, 0.4, 0, 3, 0.2, F.dunkel, M.Wood)
	b("Kissen", 2.8, 0.6, 1.6, -1.8, 3, 1.6, F.weiss, M.Fabric)
	b("Kissen", 2.8, 0.6, 1.6, 1.8, 3, 1.6, F.weiss, M.Fabric)
	b("Himmel", 8.4, 0.3, 10.4, 0, 10, 5.2, F.stoff, M.Fabric)
	for _, x in { -3.8, 3.8 } do
		for _, z in { 0.4, 10 } do
			b("Pfosten", 0.5, 10, 0.5, x, 5, z, F.dunkel, M.Wood)
		end
		b("Vorhang", 0.1, 9, 2.4, x, 5.4, 1.9, F.stoff, M.Fabric, { fest = false })
	end
	tisch(r, "Nachttisch", -38, OG, 27.4, 2.4, 2.8, 2.4)
	kerze(r, -38, OG + 2.97, 27.4, 0.8, 18)
	schrank(r, -20, OG, -7.5, 0, 7, 10)
	local f = moebel(r, "Frisiertisch", -33, OG, -7.5)
	f("Tisch", 5, 3, 2, 0, 1.5, 1, F.holz, M.Wood)
	f("Spiegelrahmen", 4, 5, 0.3, 0, 5.6, 0.3, F.gold, M.Wood)
	f("Spiegel", 3.4, 4.4, 0.05, 0, 5.6, 0.48, rgb(120, 130, 140), M.Glass, { fest = false }).Reflectance = 0.4
	gemaelde(r, -12.5, OG + 7, 7, -90, 4, 5, -7)
	deckenlampe(r, -25, 30, 12, 26, 0.5)
end

do -- Badezimmer
	local r = ordner("Badezimmer", raeume)
	quader(r, "Fliesen", -39.5, -12.5, OG, OG + 0.05, -29.5, -8.5, rgb(120, 124, 120), M.CeramicTiles, { fest = false })
	local w = moebel(r, "Badewanne", -35.5, OG, -19, 0)
	w("Boden", 4, 0.5, 8, 0, 0.6, 0, F.weiss, M.Marble)
	for _, s in { -1, 1 } do
		w("Rand", 0.4, 2.6, 8, s * 2, 1.7, 0, F.weiss, M.Marble)
		w("Rand", 4.4, 2.6, 0.4, 0, 1.7, s * 4, F.weiss, M.Marble)
	end
	w("Wasser", 3.6, 0.1, 7.6, 0, 2.3, 0, rgb(28, 34, 26), M.Glass, { durch = 0.15, fest = false })
	saeule(w, "Stange", 0.15, 10, 2.4, 5, 4.2, F.metall, M.Metal, { fest = false })
	w("Duschvorhang", 0.1, 7, 4, 2.5, 5.5, 2.2, F.weiss, M.Fabric, { durch = 0.15, fest = false })
	local b = moebel(r, "Waschbecken", -20, OG, -8.5, 180)
	b("Säule", 1, 2.8, 1, 0, 1.4, 1.2, F.weiss, M.Marble)
	b("Becken", 3.4, 0.8, 2.4, 0, 3, 1.2, F.weiss, M.Marble)
	b("Spiegel", 3.4, 4, 0.1, 0, 7, 0.05, rgb(120, 130, 140), M.Glass, { fest = false }).Reflectance = 0.4
	local t = b("Nachricht", 3.4, 2, 0.05, 0, 7, 0.15, F.weiss, M.SmoothPlastic, { durch = 1, fest = false, schatten = false })
	schrift(t, Enum.NormalId.Back, "HINTER DIR", rgb(120, 10, 10), 60)
	local k = moebel(r, "Toilette", -27, OG, -8.5, 180)
	k("Kasten", 2.2, 2.4, 1, 0, 3.2, 0.5, F.weiss, M.Marble)
	k("Schüssel", 1.8, 1.8, 2.6, 0, 0.9, 1.6, F.weiss, M.Marble)
	k("Deckel", 2, 0.2, 2.4, 0, 1.9, 1.9, F.weiss, M.Marble)
	deckenlampe(r, -25, 30, -18, 24, 0.7)
end

do -- Kinderzimmer
	local r = ordner("Kinderzimmer", raeume)
	teppich(r, 26, OG, 14, 11, 9, rgb(58, 66, 86))
	local b = moebel(r, "Kinderbett", 36, OG, 29.5, 180)
	b("Gestell", 4.6, 1.2, 8, 0, 0.9, 4, F.weiss, M.Wood)
	b("Matratze", 4.2, 0.7, 7.6, 0, 1.8, 4, rgb(120, 118, 124), M.Fabric)
	b("Kissen", 2.6, 0.5, 1.4, 0, 2.4, 1.2, F.weiss, M.Fabric)
	b("Kopfteil", 4.6, 4, 0.3, 0, 2, 0.15, F.weiss, M.Wood)
	puppe(r, 36, OG + 2.15, 25.5, 200, 1.1)
	local h = moebel(r, "Puppenhaus", 38, OG, 5, -90)
	h("Haus", 4, 3, 2, 0, 2.5, 0, F.fassade, M.WoodPlanks)
	h("Tischchen", 4.6, 1, 2.6, 0, 0.5, 0, F.holz, M.Wood)
	for _, s in { -1, 1 } do
		h("Dach", 2.4, 1.6, 2.2, s * 1.1, 4.8, 0, F.stoff, M.Slate, { klasse = "WedgePart", dreh = { 0, -s * 90, 0 } })
		local f = h("Fenster", 0.6, 0.8, 0.05, s * 1.1, 2.6, 1.02, F.flamme, M.Neon, { fest = false, schatten = false })
		if s == 1 then
			licht(f, F.flamme, 9, 0.8, "Kerzenlicht")
		end
	end
	local g = moebel(r, "Schaukelpferd", 24, OG + 0.2, 13, 130)
	g("Körper", 1.4, 1.4, 3, 0, 2.4, 0, F.holz, M.Wood)
	g("Hals", 0.9, 2, 0.9, 0, 3.7, 1.3, F.holz, M.Wood, { dreh = { 25, 0, 0 } })
	g("Kopf", 0.9, 0.9, 1.7, 0, 4.7, 2, F.holz, M.Wood)
	for _, s in { -0.5, 0.5 } do
		g("Kufe", 0.25, 0.25, 4.6, s, 0, 0, F.stoff, M.Wood)
		g("Bein", 0.3, 2, 0.3, s, 1, 1.1, F.holz, M.Wood)
		g("Bein", 0.3, 2, 0.3, s, 1, -1.1, F.holz, M.Wood)
	end
	for i, c in { "K", "O", "M", "M" } do
		local w = moebel(r, "Würfel", 17 + i * 1.6, OG, 3, zufall(-15, 15))
		local p = w("Würfel", 1.3, 1.3, 1.3, 0, 0.65, 0, F.putz, M.Wood)
		schrift(p, Enum.NormalId.Back, c, F.stoff, 60)
	end
	schrank(r, 29, OG, 0.5, 0, 5, 8, rgb(92, 92, 98))
	local ball = moebel(r, "Ball", 18, OG, 25)
	ball("Ball", 1.6, 1.6, 1.6, 0, 0.8, 0, F.stoff, M.SmoothPlastic, { form = Enum.PartType.Ball })
	deckenlampe(r, 26, 30, 15, 24, 0.45)
end

do -- Puppenzimmer
	local r = ordner("Puppenzimmer", raeume)
	for w = 0, 1 do
		local add = moebel(r, "Puppenregal", 18.5 + w * 14, OG, -0.5, 180)
		for i = 0, 3 do
			add("Brett", 11, 0.3, 1.8, 0, 1 + i * 2.6, 0.9, F.dunkel, M.Wood)
			for j = 0, 4 do
				if zufall(0, 1) > 0.2 then
					puppe(r, 18.5 + w * 14 - 4.4 + j * 2.2, OG + 1.15 + i * 2.6, -1.4, 180 + zufall(-25, 25), zufall(0.8, 1.15))
				end
			end
		end
		add("Seite", 0.3, 10.5, 1.8, -5.6, 5.25, 0.9, F.dunkel, M.Wood)
		add("Seite", 0.3, 10.5, 1.8, 5.6, 5.25, 0.9, F.dunkel, M.Wood)
	end
	tisch(r, "Nähtisch", 27, OG, -26, 6, 3, 3, 0, F.dunkel)
	stuhl(r, 27, OG, -22.5, 180)
	puppe(r, 25.5, OG + 3.17, -26, 10, 1.2)
	kerze(r, 29, OG + 3.17, -26, 0.9, 18)
	-- Teekreis: fünf Puppen schauen auf eine leere Mitte
	for i = 0, 4 do
		local w = i * 72
		puppe(r, 26 + math.sin(rad(w)) * 3.2, OG, -13 + math.cos(rad(w)) * 3.2, w + 180, 1.3)
	end
	kerze(r, 26, OG, -13, 0.6, 14)
	for _, p in { { 37, -26, -40 }, { 37.5, -20, -75 } } do
		local add = moebel(r, "Schneiderpuppe", p[1], OG, p[2], p[3])
		saeule(add, "Ständer", 0.3, 3, 0, 1.5, 0, F.metall, M.Metal)
		saeule(add, "Fuß", 2, 0.2, 0, 0.1, 0, F.metall, M.Metal)
		add("Torso", 1.8, 2.8, 1.1, 0, 4.2, 0, F.putz, M.Fabric)
		saeule(add, "Hals", 0.6, 0.6, 0, 5.8, 0, F.dunkel, M.Wood)
	end
end

do -- Oberer Flur mit Erscheinung
	local r = ordner("Oberer Flur", raeume)
	teppich(r, 4.5, OG, 2, 5, 42)
	gemaelde(r, 11.5, OG + 7, 4, -90, 4, 5, 4)
	gemaelde(r, 11.5, OG + 7, -5, -90, 3, 4)
	gemaelde(r, -11.5, OG + 7, 2, 90, 3, 4, 12)
	deckenlampe(r, 4.5, 30, -10, 24, 0.5)
	tisch(r, "Konsole", -8, OG, -28, 4, 3, 1.8)
	kerze(r, -8, OG + 3.17, -28, 0.8)
	local add, m, basis = moebel(r, "Erscheinung", 4.5, OG, 26.5, 180)
	local o = { fest = false }
	add("Gewand", 2, 5, 1.1, 0, 2.5, 0, F.schwarz, M.Fabric, o)
	add("Schultern", 2.8, 1, 1.1, 0, 5, 0, F.schwarz, M.Fabric, o)
	add("Kopf", 1.4, 1.6, 1.4, 0, 6.3, 0.1, rgb(150, 146, 140), M.SmoothPlastic, { fest = false, form = Enum.PartType.Ball })
	add("Haar", 1.6, 2.8, 0.7, 0, 5.8, -0.5, F.schwarz, M.Fabric, o)
	for _, s in { -1, 1 } do
		add("Auge", 0.18, 0.18, 0.12, s * 0.28, 6.4, 0.74, rgb(255, 40, 30), M.Neon, { fest = false, schatten = false })
		add("Arm", 0.5, 3.8, 0.5, s * 1.5, 3.4, 0.1, F.schwarz, M.Fabric, o)
		add("Hand", 0.35, 1, 0.35, s * 1.5, 1.1, 0.1, rgb(150, 146, 140), M.SmoothPlastic, o)
	end
	drehpunkt(m, basis, "Erscheinung", {})
end

do -- Keller
	local r = ordner("Kellerräume", raeume)
	-- Vorraum mit Zellen
	for x = 13, 30 do
		if x < 20 or x > 23 then
			quader(r, "Gitterstab", x - 0.12, x + 0.12, KG, 0, -10.12, -9.88, F.metall, M.CorrodedMetal)
		end
	end
	local gt = moebel(r, "Zellentür", 20, KG, -10, 70) -- steht offen
	for i = 0, 3 do
		gt("Gitterstab", 0.24, 9, 0.24, i, 4.5, 0, F.metall, M.CorrodedMetal)
	end
	gt("Querstab", 3.2, 0.3, 0.3, 1.5, 4.5, 0, F.metall, M.CorrodedMetal)
	local s = moebel(r, "Pritsche", 28, KG, -4)
	s("Liege", 3, 0.4, 7, 0, 1.6, 0, F.dunkel, M.WoodPlanks)
	for _, v in { -3, 3 } do
		s("Bock", 3, 1.4, 0.4, 0, 0.7, v, F.dunkel, M.Wood)
	end
	for _, p in { { 15, -27 }, { 18, -28 }, { 16.5, -24 } } do
		local add = moebel(r, "Fass", p[1], KG, p[2])
		saeule(add, "Fass", 2.6, 3.6, 0, 1.8, 0, F.holz, M.WoodPlanks)
		saeule(add, "Reifen", 2.75, 0.25, 0, 0.8, 0, F.metall, M.CorrodedMetal)
		saeule(add, "Reifen", 2.75, 0.25, 0, 2.8, 0, F.metall, M.CorrodedMetal)
	end
	local k = moebel(r, "Kisten", 27, KG, -20, 8)
	k("Kiste", 3.4, 3.4, 3.4, 0, 1.7, 0, F.diele, M.WoodPlanks)
	k("Kiste", 2.6, 2.6, 2.6, 0.2, 4.7, 0.1, F.diele, M.WoodPlanks, { dreh = { 0, 20, 0 } })
	deckenlampe(r, 22, 0, -18, 26, 0.6)

	-- Ritualraum
	local e = moebel(r, "Ritualkreis", 0, KG, -15)
	local n = 24
	for i = 0, n - 1 do
		local w = i * 360 / n
		e("Kreis", 1.75, 0.06, 0.3, math.sin(rad(w)) * 6.5, 0.05, math.cos(rad(w)) * 6.5, rgb(140, 20, 18), M.Neon, { fest = false, schatten = false, dreh = { 0, w, 0 } })
	end
	for i = 0, 4 do -- Stern: jede Linie überspringt eine Spitze
		local w1, w2 = rad(i * 72), rad((i + 2) * 72)
		local a = V(math.sin(w1) * 6.4, KG + 0.05, -15 + math.cos(w1) * 6.4)
		local b = V(math.sin(w2) * 6.4, KG + 0.05, -15 + math.cos(w2) * 6.4)
		teil(r, "Stern", V(0.25, 0.04 + i * 0.006, (b - a).Magnitude), CFrame.lookAt((a + b) / 2, b), rgb(140, 20, 18), M.Neon, { fest = false, schatten = false })
		kerze(r, math.sin(w1) * 7.4, KG, -15 + math.cos(w1) * 7.4, 0.9, 13)
	end
	local al = moebel(r, "Altar", -9.5, KG, -15, 90)
	al("Sockel", 6, 3, 2.4, 0, 1.5, 0, F.stein, M.Slate)
	al("Platte", 7, 0.5, 3.2, 0, 3.25, 0, F.beton, M.Slate)
	al("Buch", 1.6, 0.3, 1.2, 0, 3.65, 0, F.stoff, M.Fabric, { fest = false })
	kerze(r, -9.5, KG + 3.5, -12.5, 1.1)
	kerze(r, -9.5, KG + 3.5, -17.5, 0.7)
	local rot = quader(r, "Rotes Licht", -0.2, 0.2, -1, -0.8, -15.2, -14.8, F.stoff, M.Neon, { fest = false, schatten = false })
	licht(rot, rgb(255, 40, 30), 24, 0.9, "Kerzenlicht", true)
	for _, p in { { -8.2, -3 }, { 7, -27.5 } } do
		local add = moebel(r, "Sarg", p[1] + 0.5, KG, p[2], 90)
		add("Sarg", 3, 2, 7, 0, 1, 0, F.dunkel, M.Wood)
		add("Deckel", 3.2, 0.4, 7.2, 0.7, 2.2, 0, F.holz, M.Wood, { dreh = { 0, 8, 0 } })
	end
end

---------------------------------------------------------------- Außenbereich
local garten = ordner("Garten", map)
platteMitLoch(garten, "Wiese", -300, 300, -4, 0, -300, 300, -40.5, 40.5, -30.5, 30.5, F.gras, M.Grass)
quader(garten, "Weg", -4, 4, 0, 0.08, 43.5, 100, F.erde, M.Pebble)

do -- Zaun mit Tor
	local z = ordner("Zaun", garten)
	local function strecke(ax, az, bx, bz)
		local a, b = V(ax, 0, az), V(bx, 0, bz)
		local l = (b - a).Magnitude
		local cf = CFrame.lookAt(a, b)
		for _, y in { 1.2, 6 } do
			teil(z, "Querstrebe", V(0.25, 0.25, l), cf * CFrame.new(0, y, -l / 2), F.metall, M.CorrodedMetal)
		end
		for i = 0, math.floor(l / 2.5) do
			teil(z, "Zaunstab", V(0.22, 7.4, 0.22), cf * CFrame.new(0, 3.7, -i * 2.5), F.metall, M.CorrodedMetal, { fest = false })
		end
	end
	strecke(-75, -65, 75, -65)
	strecke(-75, -65, -75, 100)
	strecke(75, -65, 75, 100)
	strecke(-75, 100, -6, 100)
	strecke(6, 100, 75, 100)
	for _, s in { -1, 1 } do
		quader(z, "Torpfeiler", s * 7 - 1.2, s * 7 + 1.2, 0, 10, 98.8, 101.2, F.stein, M.Cobblestone)
		quader(z, "Pfeilerkopf", s * 7 - 1.6, s * 7 + 1.6, 10, 10.8, 98.4, 101.6, F.beton, M.Concrete)
	end
	-- Unsichtbare Grenze, damit niemand über den Zaun springt
	for _, g in { { -76, 76, -66, -65.2 }, { -76, 76, 100.2, 101 }, { -76, -75.2, -66, 101 }, { 75.2, 76, -66, 101 } } do
		quader(z, "Grenze", g[1], g[2], 0, 60, g[3], g[4], F.schwarz, M.SmoothPlastic, { durch = 1, schatten = false })
	end
	local schild = quader(z, "Schild", 9.5, 15.5, 3, 6.5, 99.2, 99.5, F.holz, M.WoodPlanks)
	schrift(schild, Enum.NormalId.Front, "BETRETEN\nVERBOTEN", F.weiss)
end

local function ast(e, basis, laenge, dicke, tiefe)
	teil(e, "Ast", V(dicke, laenge, dicke), basis * CFrame.new(0, laenge / 2, 0), rgb(46, 38, 34), M.Wood, { fest = tiefe == 3 })
	if tiefe == 0 then
		return
	end
	for i = 1, (if tiefe == 3 then 4 else 2) do
		ast(e, basis * CFrame.new(0, laenge * zufall(0.75, 0.97), 0)
			* CFrame.Angles(0, rad(i * (if tiefe == 3 then 90 else 180) + zufall(-30, 30)), 0)
			* CFrame.Angles(rad(zufall(28, 58)), 0, 0), laenge * zufall(0.5, 0.68), dicke * 0.55, tiefe - 1)
	end
end
local function baum(e, x, z, h, tiefe)
	local m = Instance.new("Model")
	m.Name = "Toter Baum"
	m.Parent = e
	ast(m, CFrame.new(x, -0.3, z) * CFrame.Angles(rad(zufall(-5, 5)), rad(zufall(0, 360)), rad(zufall(-5, 5))), h, h * 0.11, tiefe or 3)
end
local wald = ordner("Bäume", garten)
for _, b in { { -56, 60, 16 }, { 52, 74, 15 }, { 60, 20, 17 }, { -62, -20, 15 }, { 30, -50, 14 }, { -30, -52, 17 }, { -26, 84, 13 }, { 26, 90, 14 }, { 62, -46, 15 } } do
	baum(wald, b[1], b[2], b[3])
end
for i = 1, 26 do -- Kulisse hinter dem Zaun
	local w = i / 26 * math.pi * 2
	local d = zufall(118, 150)
	baum(wald, math.cos(w) * d, 17 + math.sin(w) * d, zufall(18, 26), 2)
end

do -- Friedhof
	local f = ordner("Friedhof", garten)
	local spruch = { "RUHE SANFT", "1666", "SIE SIEHT DICH", "† 1893", "NICHT TOT", "DEIN NAME", "MUTTER", "† 1901", "LAUF" }
	local n = 0
	for reihe = 0, 2 do
		for s = 0, 2 do
			n += 1
			local add = moebel(f, "Grab", 38 + s * 9, 0, 48 + reihe * 10, zufall(-10, 10))
			local k = { zufall(-7, 7), 0, zufall(-6, 6) }
			local st = add("Grabstein", 3.2, 4.4, 0.8, 0, 2, 0, F.stein, M.Slate, { dreh = k })
			schrift(st, Enum.NormalId.Back, spruch[n], F.schwarz)
			add("Sockel", 4, 0.6, 1.6, 0, 0.3, 0, F.beton, M.Concrete)
			add("Erde", 3.4, 0.5, 6, 0, 0.15, 4, F.erde, M.Ground)
			if n % 3 == 1 then
				kerze(f, 40 + s * 9, 0, 50 + reihe * 10, 0.6, 12)
			end
		end
	end
	local add = moebel(f, "Kreuz", 66, 0, 58, -70)
	add("Balken", 0.9, 9, 0.9, 0, 4.5, 0, F.stein, M.Slate)
	add("Balken", 4.6, 0.9, 0.9, 0, 6.6, 0, F.stein, M.Slate)
	add("Sockel", 3, 1, 3, 0, 0.5, 0, F.beton, M.Slate)
end

do -- Laternen, Brunnen, Schaukel, Schuppen, Kürbisse
	for _, p in { { -7, 58 }, { 7, 76 }, { -7, 92 } } do
		local add = moebel(garten, "Wegelaterne", p[1], 0, p[2])
		saeule(add, "Mast", 0.5, 10, 0, 5, 0, F.metall, M.Metal)
		add("Dach", 1.8, 0.3, 1.8, 0, 11.7, 0, F.metall, M.Metal)
		local g = add("Glas", 1.2, 1.5, 1.2, 0, 10.8, 0, rgb(255, 196, 120), M.Neon, { schatten = false })
		licht(g, rgb(255, 186, 110), 30, 1.3, "Flackerlicht")
	end

	local b = moebel(garten, "Brunnen", -52, 0, 32)
	for i = 0, 11 do
		local w = i * 30
		b("Stein", 2, 3, 1, math.sin(rad(w)) * 3.4, 1.5, math.cos(rad(w)) * 3.4, F.stein, M.Cobblestone, { dreh = { 0, w, 0 } })
	end
	saeule(b, "Wasser", 6, 0.3, 0, 0.6, 0, F.schwarz, M.Glass)
	for _, s in { -1, 1 } do
		b("Pfosten", 0.5, 8, 0.5, s * 3.4, 4, 0, F.dunkel, M.Wood)
		b("Dach", 9, 0.3, 3.8, 0, 8.7, s * 1.5, F.dach, M.WoodPlanks, { dreh = { s * 35, 0, 0 } })
	end

	local g = moebel(garten, "Schaukelgestell", -50, 0, 72, 20)
	g("Balken", 9, 0.6, 0.6, 0, 11, 0, F.dunkel, M.Wood)
	for _, x in { -4.2, 4.2 } do
		for _, s in { -1, 1 } do
			g("Bein", 0.5, 11.6, 0.5, x, 5.5, s * 1.7, F.dunkel, M.Wood, { dreh = { -s * 17, 0, 0 } })
		end
	end
	local s, m, basis = moebel(garten, "Schaukel", -50, 11, 72, 20)
	s("Sitz", 2.8, 0.25, 1.2, 0, -8.6, 0, F.holz, M.Wood)
	for _, x in { -1.2, 1.2 } do
		s("Seil", 0.12, 8.6, 0.12, x, -4.3, 0, F.putz, M.Fabric, { fest = false })
	end
	drehpunkt(m, basis, "Schwingt", { Winkel = 16, Tempo = 1.7 })

	local h = ordner("Schuppen", garten)
	local wa = { { 0, 0.5, rgb(66, 52, 42), M.WoodPlanks } }
	quader(h, "Boden", -66, -50, 0, 0.3, -52, -40, F.diele, M.WoodPlanks)
	wand(h, "x", -40, -66, -50, 0.3, 10, wa, { tu(-58, -95, 5.4, 8) })
	wand(h, "x", -52, -66, -50, 0.3, 10, wa)
	wand(h, "z", -66, -51.75, -40.25, 0.3, 10, wa)
	wand(h, "z", -50, -51.75, -40.25, 0.3, 10, wa)
	teil(h, "Dach", V(18, 0.5, 14.6), CFrame.new(-58, 10.9, -46) * CFrame.Angles(rad(-6), 0, 0), F.dach, M.CorrodedMetal)
	tisch(h, "Werkbank", -58, 0.3, -50, 8, 3, 2.4)
	kerze(h, -60, 3.5, -50, 0.7, 16)
	for i = 0, 3 do
		local w = moebel(h, "Werkzeug", -65.6, 4, -49 + i * 2, 90)
		w("Stiel", 0.25, 4, 0.25, 0, 1.4, 0.2, F.holz, M.Wood, { fest = false })
		w("Blatt", 1.2, 0.9, 0.12, 0.3, 3.4, 0.25, F.metall, M.CorrodedMetal, { fest = false })
	end

	for _, p in { { -7, 1, 39, 1.8 }, { 7.6, 1, 38.6, 2.2 }, { -9.5, 1, 38, 1.3 }, { 6.5, 0, 45, 1.6 } } do
		local add = moebel(garten, "Kürbis", p[1], p[2], p[3], zufall(-20, 20))
		local d = p[4]
		add("Kürbis", d, d, d, 0, d * 0.46, 0, rgb(168, 84, 26), M.SmoothPlastic, { form = Enum.PartType.Ball })
		add("Stiel", d * 0.12, d * 0.3, d * 0.12, 0, d, 0, rgb(60, 70, 36), M.Wood, { fest = false })
		for _, v in { -1, 1 } do
			add("Auge", d * 0.18, d * 0.18, 0.1, v * d * 0.19, d * 0.58, d * 0.44, F.flamme, M.Neon, { fest = false, schatten = false, dreh = { 0, 0, 45 } })
		end
		local mund = add("Mund", d * 0.5, d * 0.1, 0.1, 0, d * 0.32, d * 0.47, F.flamme, M.Neon, { fest = false, schatten = false })
		licht(mund, F.flamme, 9, 0.9, "Kerzenlicht")
	end
end

local spawnpunkt = teil(garten, "Startpunkt", V(8, 0.2, 6), CFrame.new(0, 0.12, 90), F.erde, M.Pebble, { klasse = "SpawnLocation", durch = 1, fest = false, schatten = false })
spawnpunkt.Neutral = true
spawnpunkt.Duration = 0

---------------------------------------------------------------- Monster
do
	-- Das Gesicht zeigt nach -Z (Blickrichtung von CFrame.lookAt). Startet im Ritualraum.
	local m = Instance.new("Model")
	m.Name = "Monster"
	m.Parent = map
	local fuss = CFrame.new(0, KG, -15)
	local w = teil(m, "Wurzel", V(1, 1, 1), fuss, F.schwarz, M.SmoothPlastic, { durch = 1, fest = false, schatten = false })
	w.CanQuery = false
	m.PrimaryPart = w
	local figur = Instance.new("Model")
	figur.Name = "Figur"
	figur.Parent = m
	local haut, knochen = rgb(58, 50, 50), rgb(176, 166, 146)

	-- Jedes Glied ist ein eigenes Modell mit Drehpunkt im Gelenk.
	local function glied(name, gx, gy, gz)
		local g = Instance.new("Model")
		g.Name = name
		g.Parent = figur
		local gelenk = fuss * CFrame.new(gx, gy, gz)
		local d = teil(g, "Drehpunkt", V(0.2, 0.2, 0.2), gelenk, haut, M.SmoothPlastic, { durch = 1, fest = false, schatten = false })
		d.CanQuery = false
		g.PrimaryPart = d
		return function(n, sx, sy, sz, px, py, pz, farbe, material, dreh, form)
			local a = dreh or { 0, 0, 0 }
			local t = teil(g, n, V(sx, sy, sz), gelenk * CFrame.new(px, py, pz) * CFrame.Angles(rad(a[1]), rad(a[2]), rad(a[3])),
				farbe or haut, material or M.Slate, { fest = false, form = form })
			t.CanQuery = false
			return t
		end
	end

	local rumpf = glied("Rumpf", 0, 0, 0)
	rumpf("Becken", 1.3, 0.8, 0.9, 0, 3.4, 0)
	rumpf("Bauch", 0.8, 1.2, 0.6, 0, 4.2, 0.05)
	rumpf("Brust", 1.8, 1.5, 1, 0, 5.4, -0.05, nil, nil, { -10, 0, 0 })
	for i = 0, 3 do
		rumpf("Rippe", 1.5 - i * 0.15, 0.12, 0.1, 0, 5.8 - i * 0.32, -0.62 + i * 0.05, knochen)
	end
	rumpf("Hals", 0.45, 0.8, 0.45, 0, 6.3, -0.2, nil, nil, { -20, 0, 0 })

	local kopf = glied("Kopf", 0, 6.5, -0.3)
	kopf("Schädel", 1.3, 1.5, 1.3, 0, 0.7, 0, knochen, M.Limestone, nil, Enum.PartType.Ball)
	kopf("Schädel", 0.95, 1.15, 0.8, 0, 0.55, -0.2, knochen, M.Limestone)
	kopf("Maul", 0.6, 0.55, 0.06, 0, 0.3, -0.6, F.schwarz, M.SmoothPlastic)
	for i = -2, 2 do
		kopf("Zahn", 0.07, 0.2, 0.06, i * 0.12, 0.48, -0.63, F.weiss, M.SmoothPlastic)
		kopf("Zahn", 0.07, 0.16, 0.06, i * 0.12, 0.12, -0.63, F.weiss, M.SmoothPlastic)
	end
	for _, v in { -1, 1 } do
		kopf("Augenhöhle", 0.32, 0.34, 0.06, v * 0.24, 0.85, -0.61, F.schwarz, M.SmoothPlastic)
		local auge = kopf("Auge", 0.12, 0.12, 0.08, v * 0.24, 0.85, -0.64, rgb(255, 40, 25), M.Neon)
		auge.CastShadow = false
		if v == 1 then
			licht(auge, rgb(255, 45, 30), 9, 0.7)
		end
		kopf("Horn", 0.22, 0.9, 0.22, v * 0.6, 1.5, 0.1, F.schwarz, M.Slate, { 0, 0, -v * 35 })
		kopf("Horn", 0.14, 0.7, 0.14, v * 0.82, 2.1, 0.1, F.schwarz, M.Slate, { 0, 0, v * 8 })
	end

	for n, v in { L = -1, R = 1 } do
		local arm = glied("Arm" .. n, v * 1.1, 5.9, -0.1)
		arm("Oberarm", 0.4, 2, 0.4, 0, -0.9, 0)
		arm("Unterarm", 0.32, 2, 0.32, 0, -2.6, -0.2, nil, nil, { 12, 0, 0 })
		for i = -1, 1 do
			arm("Kralle", 0.1, 0.9, 0.1, i * 0.15, -3.95, -0.45, knochen, M.Limestone, { 14, 0, i * 9 })
		end
		local bein = glied("Bein" .. n, v * 0.42, 3.2, 0)
		bein("Oberschenkel", 0.5, 1.7, 0.5, 0, -0.8, 0)
		bein("Unterschenkel", 0.36, 1.6, 0.36, 0, -2.3, 0)
		bein("Fuß", 0.5, 0.2, 1.1, 0, -3.08, -0.25)
	end

	local e = Instance.new("RemoteEvent")
	e.Name = "Erwischt"
	e.Parent = m
end

---------------------------------------------------------------- Schlüsselsuche
do
	local suche = ordner("Schlüsselsuche", map)
	local arten = {
		{ "Keller", "Roter Schlüssel", rgb(200, 50, 40), {
			{ -8.5, KG + 3.5, -13.2 }, { 28, KG + 1.8, -5 }, { 15, KG + 3.6, -27 }, { 7, KG + 2.5, -27.2 },
		} },
		{ "Erdgeschoss", "Goldener Schlüssel", rgb(225, 170, 55), {
			{ -27, EG + 3.38, -15 }, { 29.5, EG + 3.28, 23 }, { 20, EG + 3.38, -16 }, { -26.5, EG + 1.88, 13.8 }, { 15.5, EG + 3.3, -28 },
		} },
		{ "Obergeschoss", "Blauer Schlüssel", rgb(90, 150, 225), {
			{ 27.2, OG + 3.18, -25.3 }, { 27.3, OG, -13 }, { -33, OG + 3, -6 }, { 36, OG + 2.15, 22.8 }, { -27, OG + 2, -10.4 },
		} },
	}

	-- Gartentor: zwei Flügel, Drehpunkt an den Pfeilern, drei Schlösser in Schlüsselfarben
	local tor = ordner("Gartentor", suche)
	for n, v in { L = -1, R = 1 } do
		local m = Instance.new("Model")
		m.Name = "Flügel" .. n
		m.Parent = tor
		local angel = teil(m, "Drehpunkt", V(0.2, 0.2, 0.2), CFrame.new(v * 5.75, 0, 100), F.metall, M.Metal, { durch = 1, fest = false, schatten = false })
		m.PrimaryPart = angel
		for i = 0, 5 do
			local x = v * (0.4 + i * 1.04)
			quader(m, "Stab", x - 0.12, x + 0.12, 0.4, 8.6 - i * 0.2, 99.88, 100.12, F.metall, M.CorrodedMetal)
		end
		for _, y in { 1, 7 } do
			quader(m, "Querstab", v * 3 - 2.75, v * 3 + 2.75, y, y + 0.3, 99.8, 100.2, F.metall, M.CorrodedMetal)
		end
		if v == -1 then
			for i, a in arten do
				quader(m, "Schloss", -0.4, 0.4, 2.4 + i, 3.1 + i, 99.5, 99.85, a[3], M.Metal, { fest = false })
			end
		end
	end
	quader(tor, "Torschloss", -0.2, 0.2, 4, 4.4, 99.3, 99.7, F.metall, M.Metal, { durch = 1, fest = false, schatten = false })

	local verstecke, schluessel = ordner("Verstecke", suche), ordner("Schlüssel", suche)
	for _, a in arten do
		local f = ordner(a[1], verstecke)
		for _, o in a[4] do
			local p = teil(f, "Versteck", V(0.2, 0.2, 0.2), CFrame.new(o[1], o[2] + 0.12, o[3]) * CFrame.Angles(0, rad(zufall(0, 360)), 0),
				a[3], M.SmoothPlastic, { durch = 1, fest = false, schatten = false })
			p.CanQuery = false
		end
		-- Der Schlüssel liegt flach, Drehpunkt in der Mitte.
		local m = Instance.new("Model")
		m.Name = a[1]
		m:SetAttribute("Anzeige", a[2])
		m.Parent = schluessel
		local basis = CFrame.new(a[4][1][1], a[4][1][2] + 0.12, a[4][1][3])
		local function stueck(n, sx, sy, sz, x, z, form)
			local p = teil(m, n, V(sx, sy, sz), basis * CFrame.new(x, 0, z) * (if form then CFrame.Angles(0, 0, rad(90)) else CFrame.new()),
				a[3], M.Metal, { fest = false, form = form })
			p.CanQuery = false
			return p
		end
		local schaft = stueck("Schaft", 0.9, 0.12, 0.14, 0, 0)
		stueck("Griff", 0.14, 0.56, 0.56, -0.62, 0, Enum.PartType.Cylinder)
		stueck("Bart", 0.12, 0.12, 0.32, 0.38, 0.2)
		stueck("Bart", 0.12, 0.12, 0.24, 0.16, 0.17)
		m.PrimaryPart = schaft
		licht(schaft, a[3], 7, 1.2)
	end

	local e = Instance.new("RemoteEvent")
	e.Name = "Hinweis"
	e.Parent = suche
end

---------------------------------------------------------------- Licht und Stimmung
local L = game:GetService("Lighting")
L.ClockTime = 0.3
L.GeographicLatitude = 35
L.Brightness = 1.6
L.Ambient = rgb(20, 20, 28)
L.OutdoorAmbient = rgb(56, 64, 90)
L.ColorShift_Top = rgb(120, 145, 200)
L.EnvironmentDiffuseScale = 0.25
L.EnvironmentSpecularScale = 0.4
L.GlobalShadows = true
-- Je nach Studio-Version für Skripte gesperrt, dann bleibt die Einstellung des Projekts.
pcall(function()
	L.LightingStyle = Enum.LightingStyle.Realistic
end)
for _, e in L:GetChildren() do
	if e:IsA("Atmosphere") or e:IsA("Sky") or e:IsA("PostEffect") then
		e.Parent = nil
	end
end
local function effekt(klasse, werte)
	local e = Instance.new(klasse)
	for k, v in werte do
		e[k] = v
	end
	e.Parent = L
end
effekt("Atmosphere", { Density = 0.42, Offset = 0, Color = rgb(70, 78, 98), Decay = rgb(24, 26, 38), Glare = 0, Haze = 2.2 })
effekt("Sky", { StarCount = 1200, MoonAngularSize = 16, CelestialBodiesShown = true })
effekt("ColorCorrectionEffect", { Saturation = -0.22, Contrast = 0.12, TintColor = rgb(226, 232, 255) })
effekt("BloomEffect", { Intensity = 0.7, Size = 26, Threshold = 1.3 })

---------------------------------------------------------------- Skripte
local function skript(klasse, name, eltern, quelle)
	local alt = eltern:FindFirstChild(name)
	if alt then
		alt.Parent = nil
	end
	local s = Instance.new(klasse)
	s.Name = name
	s.Source = quelle
	s.Parent = eltern
end
local sp = game:GetService("StarterPlayer")
sp.CameraMode = Enum.CameraMode.LockFirstPerson
sp.CharacterWalkSpeed = 13
local sps = sp:WaitForChild("StarterPlayerScripts")

skript("Script", "Tueren", game:GetService("ServerScriptService"), [==[
--!strict
-- Öffnet und schließt alle Türen mit dem Tag "HorrorTuer".
-- Läuft auf dem Server, damit alle Spieler denselben Türzustand sehen.
local CollectionService = game:GetService("CollectionService")
local TweenService = game:GetService("TweenService")

local INFO = TweenInfo.new(0.9, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

local function einrichten(inst: Instance)
	if not inst:IsA("Model") then
		return
	end
	local tuer: Model = inst
	local blatt = tuer:FindFirstChild("Blatt")
	if not blatt or not blatt:IsA("BasePart") then
		return
	end

	local zu = tuer:GetPivot()
	local winkel = (tuer:GetAttribute("Winkel") :: number?) or 95
	local offen = false
	local bewegt = false

	-- Der Wert läuft von 0 (zu) bis 1 (offen), das Modell folgt ihm.
	local fortschritt = Instance.new("NumberValue")
	fortschritt.Name = "Fortschritt"
	fortschritt.Parent = tuer
	fortschritt.Changed:Connect(function(wert: number)
		tuer:PivotTo(zu * CFrame.Angles(0, math.rad(winkel * wert), 0))
	end)

	local prompt = Instance.new("ProximityPrompt")
	prompt.ObjectText = "Tür"
	prompt.ActionText = "Öffnen"
	prompt.HoldDuration = 0.2
	prompt.MaxActivationDistance = 9
	prompt.RequiresLineOfSight = false
	prompt.Parent = blatt

	local function umschalten()
		if bewegt then
			return
		end
		bewegt = true
		offen = not offen
		tuer:SetAttribute("Offen", offen)
		-- Während der Bewegung durchlässig, damit niemand eingeklemmt wird.
		blatt.CanCollide = false
		local tween = TweenService:Create(fortschritt, INFO, { Value = if offen then 1 else 0 })
		tween:Play()
		tween.Completed:Wait()
		blatt.CanCollide = true
		prompt.ActionText = if offen then "Schließen" else "Öffnen"
		bewegt = false
	end
	prompt.Triggered:Connect(umschalten)
	-- Das Monster-Skript setzt dieses Attribut, wenn es vor der Tür steht.
	tuer:GetAttributeChangedSignal("MonsterOeffnet"):Connect(function()
		if not offen then
			umschalten()
		end
	end)
end

for _, inst in CollectionService:GetTagged("HorrorTuer") do
	einrichten(inst)
end
CollectionService:GetInstanceAddedSignal("HorrorTuer"):Connect(einrichten)
]==])

skript("LocalScript", "Taschenlampe", sps, [==[
--!strict
-- Taschenlampe: Taste F, L1 am Controller oder der Knopf auf dem Handy.
local ContextActionService = game:GetService("ContextActionService")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local AKTION = "Taschenlampe"

local halter = Instance.new("Part")
halter.Name = "Taschenlampe"
halter.Size = Vector3.new(0.2, 0.2, 0.2)
halter.Transparency = 1
halter.Anchored = true
halter.CanCollide = false
halter.CanQuery = false
halter.CanTouch = false

local licht = Instance.new("SpotLight")
licht.Face = Enum.NormalId.Front
licht.Angle = 55
licht.Range = 55
licht.Brightness = 3
licht.Color = Color3.fromRGB(255, 240, 210)
licht.Shadows = true
licht.Parent = halter
halter.Parent = Workspace

local ziel = CFrame.identity
RunService:BindToRenderStep(AKTION, Enum.RenderPriority.Camera.Value + 1, function(dt: number)
	local kamera = Workspace.CurrentCamera
	if not kamera then
		return
	end
	-- Leichtes Nachziehen, damit sich das Licht wie in der Hand anfühlt.
	ziel = ziel:Lerp(kamera.CFrame.Rotation, 1 - math.exp(-14 * dt))
	halter.CFrame = ziel + kamera.CFrame.Position
end)

ContextActionService:BindAction(AKTION, function(_, zustand: Enum.UserInputState)
	if zustand == Enum.UserInputState.Begin then
		licht.Enabled = not licht.Enabled
	end
	return Enum.ContextActionResult.Sink
end, true, Enum.KeyCode.F, Enum.KeyCode.ButtonL1)
ContextActionService:SetTitle(AKTION, "Licht")
]==])

skript("LocalScript", "Atmosphaere", sps, [==[
--!strict
-- Flackernde Lichter, schwingende Gegenstände und die Erscheinung im Flur.
-- Nur Optik, deshalb komplett auf dem Client.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local spieler = Players.LocalPlayer

type Flackern = { licht: Light, teil: BasePart?, staerke: number, farbe: Color3, versatz: number, ausBis: number }
type Schwingen = { modell: Model, ruhe: CFrame, winkel: number, tempo: number, versatz: number }

local kerzen: { Flackern } = {}
local lampen: { Flackern } = {}
local schwinger: { Schwingen } = {}

local function lichtDaten(inst: Instance): Flackern?
	if not inst:IsA("Light") then
		return nil
	end
	local eltern = inst.Parent
	local teil = if eltern and eltern:IsA("BasePart") then eltern else nil
	return {
		licht = inst,
		teil = teil,
		staerke = inst.Brightness,
		farbe = if teil then teil.Color else Color3.new(),
		versatz = math.random() * 100,
		ausBis = 0,
	}
end

-- Erfasst vorhandene Instanzen und solche, die erst später geladen werden.
local function beobachte(tag: string, neu: (Instance) -> ())
	CollectionService:GetInstanceAddedSignal(tag):Connect(neu)
	for _, inst in CollectionService:GetTagged(tag) do
		neu(inst)
	end
end

beobachte("Kerzenlicht", function(inst)
	local daten = lichtDaten(inst)
	if daten then
		table.insert(kerzen, daten)
	end
end)
beobachte("Flackerlicht", function(inst)
	local daten = lichtDaten(inst)
	if daten then
		table.insert(lampen, daten)
	end
end)
beobachte("Schwingt", function(inst)
	if inst:IsA("Model") then
		table.insert(schwinger, {
			modell = inst,
			ruhe = inst:GetPivot(),
			winkel = math.rad((inst:GetAttribute("Winkel") :: number?) or 3),
			tempo = (inst:GetAttribute("Tempo") :: number?) or 1,
			versatz = math.random() * 6,
		})
	end
end)

RunService.Heartbeat:Connect(function()
	local t = os.clock()
	for _, k in kerzen do
		k.licht.Brightness = k.staerke * (0.8 + 0.4 * math.noise(t * 3, k.versatz))
	end
	local haus = workspace:FindFirstChild("HorrorHaus")
	local monster = haus and haus:FindFirstChild("Monster")
	local wurzel = monster and monster:FindFirstChild("Wurzel")
	for _, l in lampen do
		-- In der Nähe des Monsters spielen die Lampen verrückt.
		local nah = l.teil and wurzel and wurzel:IsA("BasePart") and (l.teil.Position - wurzel.Position).Magnitude < 24
		if t > l.ausBis and math.random() < (if nah then 0.12 else 0.006) then
			l.ausBis = t + 0.05 + math.random() * 0.35
		end
		local an = t > l.ausBis
		if l.licht.Enabled ~= an then
			l.licht.Enabled = an
			if l.teil then
				l.teil.Color = if an then l.farbe else Color3.fromRGB(40, 36, 30)
			end
		end
	end
	for _, s in schwinger do
		s.modell:PivotTo(s.ruhe * CFrame.Angles(s.winkel * math.sin(t * s.tempo + s.versatz), 0, 0))
	end
end)

-- Die Erscheinung verschwindet, sobald man ihr zu nahe kommt.
local function erscheinung(modell: Model)
	local sichtbarkeit: { [BasePart]: number } = {}
	for _, teil in modell:GetDescendants() do
		if teil:IsA("BasePart") then
			sichtbarkeit[teil] = teil.Transparency
		end
	end
	local ort = modell:GetPivot().Position
	while modell.Parent do
		local figur = spieler.Character
		if figur and (figur:GetPivot().Position - ort).Magnitude < 20 then
			for teil in sichtbarkeit do
				teil.Transparency = 1
			end
			task.wait(60)
			-- Erst zurückkommen, wenn niemand direkt davorsteht.
			while spieler.Character and (spieler.Character:GetPivot().Position - ort).Magnitude < 45 do
				task.wait(1)
			end
			for teil, wert in sichtbarkeit do
				teil.Transparency = wert
			end
		end
		task.wait(0.1)
	end
end
beobachte("Erscheinung", function(inst)
	if inst:IsA("Model") then
		task.spawn(erscheinung, inst)
	end
end)
]==])

skript("Script", "Monster", game:GetService("ServerScriptService"), [==[
--!strict
-- Monster: streift durchs Haus, sieht und hört Spieler, jagt sie und öffnet dabei Türen.
-- Es verlässt das Haus nie, der Garten ist sicher. Alles Wichtige entscheidet der Server.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

---------------- Hier einstellen ----------------
local TEMPO_STREIFE = 7
local TEMPO_JE_SCHLUESSEL = 1 -- Streife wird mit jedem gefundenen Schlüssel schneller
local TEMPO_JAGD = 12.5 -- Spieler laufen 13
local SICHTWEITE = 45
local HOERWEITE = 14
local FANGWEITE = 4.5
local VERGISST_NACH = 5 -- Sekunden ohne Sichtkontakt
local SCHONZEIT = 20 -- Sekunden Ruhe nach dem Spielstart
local PAUSE_NACH_FANG = 10
local PAUSE_AN_TUER = 0.7

-- Wegpunkte: Name = { x, Fußboden, z }
local PUNKTE: { [string]: { number } } = {
	-- Erdgeschoss
	e1 = { 3, 1, 24 }, e2 = { 3, 1, 18 }, e3 = { 4.5, 1, 4 }, e4 = { 4.5, 1, -15 }, e5 = { 4, 1, -22 },
	w0 = { -9, 1, 18 }, w1 = { -15, 1, 18 }, w2 = { -15, 1, 24 }, w3 = { -27, 1, 25 }, w4 = { -15, 1, 8.2 }, w5 = { -24, 1, 6 },
	d1 = { -24, 1, -5 }, d2 = { -16, 1, -7 }, d3 = { -16, 1, -22 }, d4 = { -9, 1, -22 },
	b0 = { 9, 1, 18 }, b1 = { 16, 1, 18 }, b2 = { 24, 1, 17 }, b3 = { 15.5, 1, 7 }, b4 = { 24, 1, 6.5 }, b5 = { 34, 1, 8 }, b6 = { 35, 1, 17 },
	k0 = { 9, 1, -15 }, k1 = { 16, 1, -15 }, k2 = { 17, 1, -22 }, k3 = { 27.5, 1, -22 }, k4 = { 27.5, 1, -9 },
	-- Keller
	c0 = { 28, 1, -3.5 }, c1 = { 35.7, 1, -3.5 }, c2 = { 35.7, -13, -26.5 }, c3 = { 35.7, -13, -28.2 }, c4 = { 28, -13, -27.5 },
	c5 = { 22, -13, -22 }, c6 = { 19, -13, -15 }, r0 = { 9, -13, -15 }, r1 = { 0, -13, -15 }, r2 = { 0, -13, -25 }, r3 = { 1, -13, -5 },
	-- Obergeschoss
	t0 = { -7.2, 1, 9.5 }, t1 = { -7.2, 16, -14.5 }, t2 = { -7.2, 16, -21 },
	o1 = { 4.5, 16, -21 }, o2 = { 4.5, 16, -15 }, o3 = { 4.5, 16, 4 }, o4 = { 4.5, 16, 18 }, o5 = { -9, 16, 18 },
	s1 = { -16, 16, 18 }, s2 = { -24, 16, 11 }, s3 = { -26, 16, -2 }, s4 = { -24, 16, 26 },
	x1 = { -16, 16, -22 }, x2 = { -26, 16, -16 },
	i0 = { 9, 16, 18 }, i1 = { 16, 16, 18 }, i2 = { 18, 16, 7 }, i3 = { 32, 16, 7 }, i4 = { 31, 16, 20 },
	p0 = { 9, 16, -15 }, p1 = { 16, 16, -15 }, p2 = { 20, 16, -19 }, p3 = { 33, 16, -18.5 }, p4 = { 33, 16, -6 }, p5 = { 19, 16, -6 },
}
local KANTEN = {
	"e1 e2", "e2 e3", "e3 e4", "e4 e5", "e2 w0", "w0 w1", "w1 w2", "w2 w3", "w1 w4", "w4 w5", "w5 d1", "d1 d2", "d2 d3", "d3 d4", "d4 e5",
	"e2 b0", "b0 b1", "b1 b2", "b1 b3", "b3 b4", "b4 b5", "b5 b6", "b6 b2", "e4 k0", "k0 k1", "k1 k2", "k2 k3", "k3 k4",
	"k4 c0", "c0 c1", "c1 c2", "c2 c3", "c3 c4", "c4 c5", "c5 c6", "c6 r0", "r0 r1", "r1 r2", "r1 r3",
	"e2 t0", "t0 t1", "t1 t2", "t2 o1", "o1 o2", "o2 o3", "o3 o4", "o4 o5", "o5 s1", "s1 s2", "s2 s3", "s1 s4",
	"t2 x1", "x1 x2", "o4 i0", "i0 i1", "i1 i2", "i2 i3", "i3 i4", "i1 i4", "o2 p0", "p0 p1", "p1 p2", "p2 p3", "p3 p4", "p4 p5", "p5 p1",
}
-------------------------------------------------

type Kante = { a: string, b: string }
local orte: { [string]: Vector3 } = {}
local namen: { string } = {}
local nachbarn: { [string]: { string } } = {}
local kanten: { Kante } = {}
for name, p in PUNKTE do
	orte[name] = Vector3.new(p[1], p[2], p[3])
	nachbarn[name] = {}
	table.insert(namen, name)
end
for _, text in KANTEN do
	local teile = string.split(text, " ")
	local a, b = teile[1], teile[2]
	table.insert(kanten, { a = a, b = b })
	table.insert(nachbarn[a], b)
	table.insert(nachbarn[b], a)
end

local map = Workspace:WaitForChild("HorrorHaus")
local monster = map:WaitForChild("Monster") :: Model
local wurzel = monster:WaitForChild("Wurzel") :: BasePart
local erwischt = monster:WaitForChild("Erwischt") :: RemoteEvent
local suche = map:WaitForChild("Schlüsselsuche")

local strahl = RaycastParams.new()
strahl.FilterType = Enum.RaycastFilterType.Exclude
strahl.RespectCanCollide = true

local function frei(von: Vector3, nach: Vector3, hoehe: number): boolean
	local h = Vector3.new(0, hoehe, 0)
	return Workspace:Raycast(von + h, nach - von, strahl) == nil
end

-- Alle Orte sind Fußpunkte. Kürzester Weg über die Wegpunkte:
local function strecke(start: string): ({ [string]: number }, { [string]: string })
	local dist: { [string]: number } = { [start] = 0 }
	local vorher: { [string]: string } = {}
	local fertig: { [string]: boolean } = {}
	while true do
		local bester: string? = nil
		for name, d in dist do
			if not fertig[name] and (bester == nil or d < dist[bester]) then
				bester = name
			end
		end
		if bester == nil then
			return dist, vorher
		end
		fertig[bester] = true
		for _, n in nachbarn[bester] do
			local d = dist[bester] + (orte[n] - orte[bester]).Magnitude
			if dist[n] == nil or d < dist[n] then
				dist[n] = d
				vorher[n] = bester
			end
		end
	end
end

-- Nächste Stelle im Wegenetz, möglichst ohne Wand dazwischen.
local function imNetz(ort: Vector3): (Kante, Vector3)
	local liste: { { kante: Kante, punkt: Vector3, d: number } } = {}
	for _, k in kanten do
		local a, b = orte[k.a], orte[k.b]
		local ab = b - a
		local t = math.clamp((ort - a):Dot(ab) / ab:Dot(ab), 0, 1)
		local punkt = a + ab * t
		local v = ort - punkt
		table.insert(liste, { kante = k, punkt = punkt, d = Vector3.new(v.X, v.Y * 4, v.Z).Magnitude })
	end
	table.sort(liste, function(x, y)
		return x.d < y.d
	end)
	for i = 1, 5 do
		if liste[i].d < 0.5 or frei(ort, liste[i].punkt, 2.5) then
			return liste[i].kante, liste[i].punkt
		end
	end
	return liste[1].kante, liste[1].punkt
end

local function wegNach(von: Vector3, nach: Vector3): { Vector3 }
	local kv, pv = imNetz(von)
	local kn, pn = imNetz(nach)
	if kv == kn then
		return { pv, pn }
	end
	local besterWeg: { Vector3 } = { pv }
	local besteLaenge = math.huge
	for _, start in { kv.a, kv.b } do
		local dist, vorher = strecke(start)
		for _, ende in { kn.a, kn.b } do
			local l = (orte[start] - pv).Magnitude + (dist[ende] or math.huge) + (pn - orte[ende]).Magnitude
			if l < besteLaenge then
				besteLaenge = l
				local weg = { pn }
				local n: string? = ende
				while n do
					table.insert(weg, 1, orte[n])
					n = vorher[n]
				end
				table.insert(weg, 1, pv)
				besterWeg = weg
			end
		end
	end
	return besterWeg
end

---------------- Spieler ----------------
type Ziel = { spieler: Player, mensch: Humanoid, rumpf: BasePart, fuss: Vector3 }

local function imHaus(p: Vector3): boolean
	return math.abs(p.X) < 40 and math.abs(p.Z) < 30 and p.Y > -14 and p.Y < 30
end

local function zieleImHaus(): { Ziel }
	local liste: { Ziel } = {}
	local ignorieren: { Instance } = { monster }
	for _, spieler in Players:GetPlayers() do
		local figur = spieler.Character
		if figur then
			table.insert(ignorieren, figur)
			local mensch = figur:FindFirstChildOfClass("Humanoid")
			local rumpf = figur:FindFirstChild("HumanoidRootPart")
			if mensch and mensch.Health > 0 and rumpf and rumpf:IsA("BasePart") and imHaus(rumpf.Position) then
				local fuss = rumpf.Position - Vector3.new(0, mensch.HipHeight + rumpf.Size.Y / 2, 0)
				table.insert(liste, { spieler = spieler, mensch = mensch, rumpf = rumpf, fuss = fuss })
			end
		end
	end
	strahl.FilterDescendantsInstances = ignorieren
	return liste
end

---------------- Türen ----------------
type Tuer = { modell: Model, mitte: Vector3 }
local tueren: { Tuer } = {}
for _, inst in CollectionService:GetTagged("HorrorTuer") do
	local blatt = inst:FindFirstChild("Blatt")
	if inst:IsA("Model") and blatt and blatt:IsA("BasePart") then
		table.insert(tueren, { modell = inst, mitte = blatt.Position })
	end
end

-- Öffnet eine geschlossene Tür direkt vor dem Monster.
local function tuerImWeg(ort: Vector3, richtung: Vector3): boolean
	for _, t in tueren do
		local v = t.mitte - ort
		if math.abs(v.Y - 4) < 4 and not t.modell:GetAttribute("Offen") then
			local flach = Vector3.new(v.X, 0, v.Z)
			if flach.Magnitude < 3.5 and flach:Dot(richtung) > 0 then
				t.modell:SetAttribute("MonsterOeffnet", os.clock())
				return true
			end
		end
	end
	return false
end

---------------- Verhalten ----------------
local HOEHLE = orte.r1
local ort = HOEHLE
local blick = Vector3.new(1, 0, 0)
local zustand = ""
local weg: { Vector3 } = {}
local ziel: Player? = nil
local direkt = false -- läuft gerade abseits des Wegenetzes geradeaus
local zuletztGesehen = 0
local letzterOrt = HOEHLE -- wo das Ziel zuletzt bemerkt wurde
local ruheBis = os.clock() + SCHONZEIT
local tuerBis = 0
local naechstesDenken = 0

local function setze(neu: string)
	if zustand ~= neu then
		zustand = neu
		monster:SetAttribute("Zustand", neu)
	end
end
setze("Ruht")

local function gehe(schritt: number)
	while schritt > 0 and weg[1] do
		local v = weg[1] - ort
		local laenge = v.Magnitude
		local flach = Vector3.new(v.X, 0, v.Z)
		if flach.Magnitude > 0.05 then
			blick = flach.Unit
			if tuerImWeg(ort, blick) then
				tuerBis = os.clock() + PAUSE_AN_TUER
				return
			end
		end
		if laenge <= schritt then
			ort = weg[1]
			table.remove(weg, 1)
			schritt -= laenge
		else
			ort += v.Unit * schritt
			schritt = 0
		end
	end
end

local function fange(z: Ziel)
	setze("Fang")
	weg = {}
	ziel = nil
	ruheBis = os.clock() + 1.6
	z.rumpf.Anchored = true
	erwischt:FireClient(z.spieler)
	task.delay(1.4, function()
		z.mensch.Health = 0
	end)
end

local function denken(jetzt: number)
	local ziele = zieleImHaus()

	-- Bestes sichtbares Ziel suchen
	local gesehen: Ziel? = nil
	local nah = SICHTWEITE
	for _, z in ziele do
		local v = z.fuss - ort
		local d = v.Magnitude
		if d < nah and frei(ort, z.fuss, 3) then
			local flach = Vector3.new(v.X, 0, v.Z)
			local vorne = flach.Magnitude < 0.1 or blick:Dot(flach.Unit) > 0.35
			if vorne or d < 9 or ziel == z.spieler then
				gesehen = z
				nah = d
			end
		end
	end

	if gesehen then
		if nah < FANGWEITE then
			fange(gesehen)
			return
		end
		ziel = gesehen.spieler
		zuletztGesehen = jetzt
		letzterOrt = gesehen.fuss
		direkt = false
		setze("Jagd")
		-- Freie Bahn auf gleicher Ebene: direkt hin. Sonst über das Wegenetz.
		if math.abs(gesehen.fuss.Y - ort.Y) < 1.5 and frei(ort, gesehen.fuss, 1.2) then
			weg = { Vector3.new(gesehen.fuss.X, ort.Y, gesehen.fuss.Z) }
		else
			weg = wegNach(ort, gesehen.fuss)
			-- Steht der Spieler abseits der Wege (Ecke, Möbelstück) und bringt das Netz
			-- das Monster nicht näher heran, geht es trotzdem direkt auf ihn zu.
			local function flach(v: Vector3): number
				return Vector3.new(v.X, 0, v.Z).Magnitude
			end
			local rest = flach(gesehen.fuss - ort)
			if math.abs(gesehen.fuss.Y - ort.Y) < 8 and rest <= flach(gesehen.fuss - weg[#weg]) + 1 then
				weg = { Vector3.new(gesehen.fuss.X, ort.Y, gesehen.fuss.Z) }
				direkt = true
				if rest < 2.5 then
					fange(gesehen)
				end
			end
		end
		return
	end

	if zustand == "Jagd" then
		-- Nur kurz verdeckt, etwa durch eine Stuhllehne: Richtung halten.
		if direkt and jetzt - zuletztGesehen < 1.5 then
			for _, z in ziele do
				local v = z.fuss - ort
				if z.spieler == ziel and math.abs(v.Y) < 8 and Vector3.new(v.X, 0, v.Z).Magnitude < 2.5 then
					fange(z) -- steht direkt über dem Monster, etwa auf einem Tisch
					return
				end
			end
			return
		end
		-- Kurz weiß es noch, wohin das Ziel gelaufen ist, danach sucht es am letzten Ort.
		local nochDa = false
		for _, z in ziele do
			if z.spieler == ziel then
				nochDa = true
				if jetzt - zuletztGesehen < 1.5 then
					letzterOrt = z.fuss
				end
			end
		end
		if not nochDa or jetzt - zuletztGesehen > VERGISST_NACH then
			ziel = nil
			setze("Suche")
		end
		weg = wegNach(ort, letzterOrt)
		return
	end

	-- Schritte in der Nähe hören, auch durch Wände
	for _, z in ziele do
		if z.mensch.MoveDirection.Magnitude > 0.1 and math.abs(z.fuss.Y - ort.Y) < 6 and (z.fuss - ort).Magnitude < HOERWEITE then
			setze("Suche")
			weg = wegNach(ort, z.fuss)
			return
		end
	end

	if #weg == 0 then
		if zustand == "Suche" then
			setze("Streife")
			ruheBis = jetzt + 1.5 -- kurz umsehen
			return
		end
		setze("Streife")
		local nach = orte[namen[math.random(#namen)]]
		-- Manchmal zieht es das Monster in die Nähe eines Spielers.
		if #ziele > 0 and math.random() < 0.4 then
			local _, punkt = imNetz(ziele[math.random(#ziele)].fuss)
			nach = punkt
		end
		weg = wegNach(ort, nach)
	end
end

RunService.Heartbeat:Connect(function(dt: number)
	local jetzt = os.clock()
	if map:GetAttribute("Gewonnen") then
		-- Runde vorbei: zurück in den Keller, nächste Runde beginnt mit Schonzeit.
		ort = HOEHLE
		weg = {}
		ziel = nil
		setze("Ruht")
		ruheBis = jetzt + SCHONZEIT
	end
	if jetzt >= ruheBis then
		if zustand == "Fang" then
			ort = HOEHLE
			setze("Ruht")
			ruheBis = jetzt + PAUSE_NACH_FANG
		else
			if jetzt >= naechstesDenken then
				naechstesDenken = jetzt + 0.2
				denken(jetzt)
			end
			if zustand ~= "Fang" and jetzt >= tuerBis then
				local gefunden = (suche:GetAttribute("Gefunden") :: number?) or 0
				local streife = TEMPO_STREIFE + TEMPO_JE_SCHLUESSEL * gefunden
				gehe((if zustand == "Jagd" then TEMPO_JAGD else streife) * math.min(dt, 0.1))
			end
		end
	end
	local neu = CFrame.lookAt(ort, ort + blick)
	if wurzel.CFrame ~= neu then
		wurzel.CFrame = neu
	end
end)
]==])

skript("LocalScript", "MonsterAnzeige", sps, [==[
--!strict
-- Zeigt das Monster flüssig an, spielt Schritte und den Schreckmoment ab.
-- Der Server bewegt nur den unsichtbaren Teil "Wurzel", die Figur folgt ihm hier.
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local spieler = Players.LocalPlayer
local monster = Workspace:WaitForChild("HorrorHaus"):WaitForChild("Monster") :: Model
local wurzel = monster:WaitForChild("Wurzel") :: BasePart
local figur = monster:WaitForChild("Figur") :: Model
local erwischt = monster:WaitForChild("Erwischt") :: RemoteEvent

-- Drehpunkt jedes Körperteils relativ zum Fußpunkt
local GLIEDER = { "Rumpf", "Kopf", "ArmL", "ArmR", "BeinL", "BeinR" }
local SCHWUNG: { [string]: number } = { ArmL = 1, ArmR = -1, BeinL = -1, BeinR = 1 }
local modelle: { [string]: Model } = {}
local versatz: { [string]: CFrame } = {}
for _, name in GLIEDER do
	modelle[name] = figur:WaitForChild(name) :: Model
end
local ruhe = modelle.Rumpf:GetPivot()
for name, m in modelle do
	versatz[name] = ruhe:ToObjectSpace(m:GetPivot())
end

local function stelle(teile: { [string]: Model }, basis: CFrame, phase: number, weite: number, armeHoch: number)
	local t = os.clock()
	for name, m in teile do
		local winkel = (SCHWUNG[name] or 0) * math.sin(phase) * weite
		if name == "ArmL" or name == "ArmR" then
			winkel = winkel * (1 - armeHoch * 0.7) + armeHoch * 1.35
		end
		local neigung = if name == "Kopf" then 0.18 * math.sin(t * 1.3) + 0.1 * math.noise(t * 6) else 0
		m:PivotTo(basis * versatz[name] * CFrame.Angles(winkel, 0, neigung))
	end
end

local schritt = Instance.new("Sound")
schritt.Name = "Schritt"
schritt.SoundId = "rbxasset://sounds/action_footsteps_plastic.mp3" -- in Roblox enthalten
schritt.PlaybackSpeed = 0.55
schritt.Volume = 1.6
schritt.RollOffMode = Enum.RollOffMode.InverseTapered
schritt.RollOffMinDistance = 8
schritt.RollOffMaxDistance = 65
schritt.TimePosition = 0
schritt.Parent = wurzel

local naehe = Instance.new("ColorCorrectionEffect")
naehe.Name = "MonsterNaehe"
naehe.Parent = Lighting

local basis = wurzel.CFrame
local phase = 0
local arme = 0
local letzterSchritt = 0

RunService.RenderStepped:Connect(function(dt: number)
	local soll = wurzel.CFrame
	local vorher = basis.Position
	if (soll.Position - vorher).Magnitude > 15 then
		basis = soll -- nach einem Fang zurück in die Höhle gesprungen
	else
		basis = basis:Lerp(soll, 1 - math.exp(-10 * dt))
	end
	local weglaenge = math.min((basis.Position - vorher).Magnitude, 2)
	phase += weglaenge * 0.75
	local jagd = monster:GetAttribute("Zustand") == "Jagd"
	arme += ((if jagd then 1 else 0) - arme) * math.min(1, dt * 5)
	local laeuft = math.min(1, weglaenge / math.max(dt, 0.001) / 5)
	stelle(modelle, basis, phase, 0.65 * laeuft, arme)

	local nummer = math.floor(phase / math.pi)
	if nummer ~= letzterSchritt then
		letzterSchritt = nummer
		schritt:Play()
		task.delay(0.35, function()
			if math.floor(phase / math.pi) == nummer then
				schritt:Stop()
			end
		end)
	end

	-- Rötliches Pulsieren, wenn man gejagt wird und das Monster nah ist
	local kamera = Workspace.CurrentCamera
	local staerke = 0
	if kamera and jagd then
		staerke = math.clamp(1 - (kamera.CFrame.Position - basis.Position).Magnitude / 45, 0, 1)
	end
	local puls = staerke * (0.7 + 0.3 * math.sin(os.clock() * 8))
	naehe.TintColor = Color3.new(1, 1 - 0.45 * puls, 1 - 0.45 * puls)
	naehe.Contrast = 0.2 * puls
end)

erwischt.OnClientEvent:Connect(function()
	local kamera = Workspace.CurrentCamera
	if not kamera then
		return
	end
	local kopie = figur:Clone()
	local teile: { [string]: Model } = {}
	for _, name in GLIEDER do
		teile[name] = kopie:FindFirstChild(name) :: Model
	end
	local licht = Instance.new("PointLight")
	licht.Color = Color3.fromRGB(255, 120, 100)
	licht.Range = 8
	licht.Brightness = 1.5
	local halter = Instance.new("Part")
	halter.Size = Vector3.new(0.2, 0.2, 0.2)
	halter.Transparency = 1
	halter.Anchored = true
	halter.CanCollide = false
	halter.CanQuery = false
	licht.Parent = halter
	halter.Parent = kopie
	kopie.Parent = Workspace

	local gui = Instance.new("ScreenGui")
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 100
	local schwarz = Instance.new("Frame")
	schwarz.Size = UDim2.fromScale(1, 1)
	schwarz.BackgroundColor3 = Color3.new(0, 0, 0)
	schwarz.BackgroundTransparency = 1
	schwarz.BorderSizePixel = 0
	schwarz.Parent = gui
	gui.Parent = spieler:WaitForChild("PlayerGui")

	local blick = kamera.CFrame
	local _, gier = blick:ToOrientation()
	blick = CFrame.new(blick.Position) * CFrame.Angles(0, gier, 0)
	kamera.CameraType = Enum.CameraType.Scriptable
	local kopfhoehe = versatz.Kopf.Position.Y + 0.8
	local start = os.clock()
	local verbindung = RunService.RenderStepped:Connect(function()
		local t = os.clock() - start
		local abstand = 1.9 + 3.5 * math.max(0, 1 - t / 0.25)
		local wackeln = CFrame.Angles(math.random() * 0.04 - 0.02, math.random() * 0.04 - 0.02, math.random() * 0.06 - 0.03)
		kamera.CameraType = Enum.CameraType.Scriptable
		kamera.CFrame = blick * wackeln
		halter.CFrame = blick * CFrame.new(0, 0.5, -0.3)
		stelle(teile, blick * CFrame.new(0, -kopfhoehe, -abstand) * CFrame.Angles(0, math.pi, 0), 0, 0, 1)
		schwarz.BackgroundTransparency = 1 - math.clamp((t - 1.1) / 0.25, 0, 1)
	end)

	-- Warten, bis der Spieler neu erscheint, höchstens 12 Sekunden
	local alte = spieler.Character
	while os.clock() - start < 12 and (spieler.Character == alte or spieler.Character == nil) do
		task.wait(0.1)
	end
	verbindung:Disconnect()
	kopie:Destroy()
	gui:Destroy()
	local jetzige = Workspace.CurrentCamera
	if jetzige then
		jetzige.CameraType = Enum.CameraType.Custom
		local neue = spieler.Character
		local mensch = neue and neue:WaitForChild("Humanoid", 5)
		if mensch and mensch:IsA("Humanoid") then
			jetzige.CameraSubject = mensch
		end
	end
end)
]==])

skript("Script", "Schluesselsuche", game:GetService("ServerScriptService"), [==[
--!strict
-- Schlüsselsuche: drei Schlüssel im Haus finden, dann das Gartentor aufschließen.
-- Die Schlüssel zählen für alle Spieler gemeinsam und bleiben nach einem Fang erhalten.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

---------------- Hier einstellen ----------------
local NEUE_RUNDE_NACH = 12 -- Sekunden nach dem Sieg
-------------------------------------------------

type Schluessel = { modell: Model, orte: { CFrame }, prompt: ProximityPrompt }

local map = Workspace:WaitForChild("HorrorHaus")
local suche = map:WaitForChild("Schlüsselsuche")
local hinweis = suche:WaitForChild("Hinweis") :: RemoteEvent
local tor = suche:WaitForChild("Gartentor")
local fluegelL = tor:WaitForChild("FlügelL") :: Model
local fluegelR = tor:WaitForChild("FlügelR") :: Model
local torPunkt = tor:WaitForChild("Torschloss") :: BasePart

local zuL, zuR = fluegelL:GetPivot(), fluegelR:GetPivot()
local schluessel: { Schluessel } = {}
local gefunden = 0
local gewonnen = false
local rundenstart = os.clock()

-- Prüft auf dem Server, dass der Spieler lebt und wirklich in der Nähe ist.
local function darf(spieler: Player, ort: Vector3): boolean
	local figur = spieler.Character
	local mensch = figur and figur:FindFirstChildOfClass("Humanoid")
	return figur ~= nil and mensch ~= nil and mensch.Health > 0 and (figur:GetPivot().Position - ort).Magnitude < 14
end

local function neuerPrompt(eltern: Instance, objekt: string, aktion: string, dauer: number, weite: number): ProximityPrompt
	local p = Instance.new("ProximityPrompt")
	p.ObjectText = objekt
	p.ActionText = aktion
	p.HoldDuration = dauer
	p.MaxActivationDistance = weite
	p.RequiresLineOfSight = false
	p.Parent = eltern
	return p
end

local torPrompt = neuerPrompt(torPunkt, "Gartentor", "Aufschließen", 1.5, 10)

local function torWinkel(grad: number, sofort: boolean)
	local wert = Instance.new("NumberValue")
	local function stelle(w: number)
		fluegelL:PivotTo(zuL * CFrame.Angles(0, math.rad(-w), 0)) -- nach außen
		fluegelR:PivotTo(zuR * CFrame.Angles(0, math.rad(w), 0))
	end
	if sofort then
		stelle(grad)
		return
	end
	wert.Changed:Connect(stelle)
	local tween = TweenService:Create(wert, TweenInfo.new(2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Value = grad })
	tween:Play()
end

local function schloesser(sichtbar: boolean)
	for _, teil in fluegelL:GetChildren() do
		if teil:IsA("BasePart") and teil.Name == "Schloss" then
			teil.Transparency = if sichtbar then 0 else 1
		end
	end
end

local function neueRunde()
	gefunden = 0
	gewonnen = false
	rundenstart = os.clock()
	for _, s in schluessel do
		s.modell:PivotTo(s.orte[math.random(#s.orte)])
		s.modell.Parent = suche
		s.prompt.Enabled = true
		suche:SetAttribute(s.modell.Name, false)
	end
	torWinkel(0, true)
	schloesser(true)
	torPrompt.Enabled = true
	suche:SetAttribute("Gefunden", 0)
	map:SetAttribute("Gewonnen", false)
end

for _, inst in (suche:WaitForChild("Schlüssel")):GetChildren() do
	if inst:IsA("Model") and inst.PrimaryPart then
		local orte: { CFrame } = {}
		for _, ort in (suche:WaitForChild("Verstecke"):WaitForChild(inst.Name)):GetChildren() do
			if ort:IsA("BasePart") then
				table.insert(orte, ort.CFrame)
			end
		end
		local s = { modell = inst, orte = orte, prompt = neuerPrompt(inst.PrimaryPart, inst:GetAttribute("Anzeige") :: string, "Nehmen", 0.4, 7) }
		table.insert(schluessel, s)
		s.prompt.Triggered:Connect(function(spieler: Player)
			if gewonnen or not s.prompt.Enabled or not darf(spieler, inst:GetPivot().Position) then
				return
			end
			s.prompt.Enabled = false
			inst.Parent = nil
			gefunden += 1
			suche:SetAttribute(inst.Name, true)
			suche:SetAttribute("Gefunden", gefunden)
			local text = `{spieler.DisplayName} hat den Schlüssel gefunden: {inst:GetAttribute("Anzeige")}`
			if gefunden == #schluessel then
				text = "Alle Schlüssel gefunden! Lauf zum Gartentor!"
			end
			hinweis:FireAllClients(text)
		end)
	end
end

torPrompt.Triggered:Connect(function(spieler: Player)
	if gewonnen or not darf(spieler, torPunkt.Position) then
		return
	end
	if gefunden < #schluessel then
		hinweis:FireClient(spieler, `Das Tor hat {#schluessel} Schlösser. Es fehlen noch {#schluessel - gefunden} Schlüssel.`)
		return
	end
	gewonnen = true
	torPrompt.Enabled = false
	schloesser(false)
	torWinkel(100, false)
	suche:SetAttribute("Zeit", math.floor(os.clock() - rundenstart))
	map:SetAttribute("Gewonnen", true)
	task.wait(NEUE_RUNDE_NACH)
	neueRunde()
	for _, s in Players:GetPlayers() do
		task.spawn(function()
			s:LoadCharacter()
		end)
	end
end)

neueRunde()
]==])

skript("LocalScript", "SchluesselAnzeige", sps, [==[
--!strict
-- Anzeige der Schlüsselsuche: gefundene Schlüssel, Hinweise und Siegbildschirm.
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local map = Workspace:WaitForChild("HorrorHaus")
local suche = map:WaitForChild("Schlüsselsuche")
local hinweis = suche:WaitForChild("Hinweis") :: RemoteEvent

local SCHLUESSEL = {
	{ name = "Keller", farbe = Color3.fromRGB(215, 60, 50) },
	{ name = "Erdgeschoss", farbe = Color3.fromRGB(235, 185, 70) },
	{ name = "Obergeschoss", farbe = Color3.fromRGB(110, 170, 235) },
}

local gui = Instance.new("ScreenGui")
gui.Name = "Schluesselsuche"
gui.ResetOnSpawn = false
gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

local function text(eltern: Instance, groesse: UDim2, ort: UDim2, maxPx: number): TextLabel
	local t = Instance.new("TextLabel")
	t.AnchorPoint = Vector2.new(0.5, 0)
	t.Size = groesse
	t.Position = ort
	t.BackgroundTransparency = 1
	t.TextColor3 = Color3.fromRGB(235, 228, 212)
	t.TextStrokeTransparency = 0.4
	t.FontFace = Font.fromEnum(Enum.Font.GothamMedium)
	t.TextScaled = true
	t.Text = ""
	local grenze = Instance.new("UITextSizeConstraint")
	grenze.MaxTextSize = maxPx
	grenze.Parent = t
	t.Parent = eltern
	return t
end

-- Drei Felder oben in der Mitte, je Schlüssel eines
local felder: { [string]: Frame } = {}
for i, s in SCHLUESSEL do
	local f = Instance.new("Frame")
	f.AnchorPoint = Vector2.new(0.5, 0)
	f.Position = UDim2.new(0.5, (i - 2) * 40, 0, 8)
	f.Size = UDim2.fromOffset(28, 28)
	f.BackgroundColor3 = s.farbe
	local rund = Instance.new("UICorner")
	rund.CornerRadius = UDim.new(0.5, 0)
	rund.Parent = f
	local rand = Instance.new("UIStroke")
	rand.Color = s.farbe
	rand.Thickness = 2
	rand.Parent = f
	f.Parent = gui
	felder[s.name] = f
end
local aufgabe = text(gui, UDim2.new(0.8, 0, 0, 22), UDim2.new(0.5, 0, 0, 42), 18)
local meldung = text(gui, UDim2.new(0.8, 0, 0, 34), UDim2.new(0.5, 0, 0.7, 0), 26)

local function aktualisiere()
	for name, f in felder do
		f.BackgroundTransparency = if suche:GetAttribute(name) then 0 else 0.85
	end
	local n = (suche:GetAttribute("Gefunden") :: number?) or 0
	aufgabe.Text = if n >= #SCHLUESSEL then "Schließ das Gartentor auf!" else `Schlüssel im Haus: {n} von {#SCHLUESSEL}`
end
suche.AttributeChanged:Connect(aktualisiere)
aktualisiere()

local nummer = 0
local function zeige(inhalt: string, dauer: number)
	nummer += 1
	local meine = nummer
	meldung.Text = inhalt
	meldung.TextTransparency = 0
	meldung.TextStrokeTransparency = 0.4
	task.delay(dauer, function()
		if meine == nummer then
			TweenService:Create(meldung, TweenInfo.new(0.8), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
		end
	end)
end
hinweis.OnClientEvent:Connect(function(inhalt: string)
	zeige(inhalt, 4)
end)
zeige("Das Tor hinter dir ist verschlossen. Finde drei Schlüssel im Haus.", 8)

-- Siegbildschirm
local sieg = Instance.new("Frame")
sieg.Size = UDim2.fromScale(1, 1)
sieg.BackgroundColor3 = Color3.new(0, 0, 0)
sieg.BackgroundTransparency = 1
sieg.BorderSizePixel = 0
sieg.Visible = false
local siegGui = Instance.new("ScreenGui")
siegGui.Name = "Sieg"
siegGui.IgnoreGuiInset = true
siegGui.ResetOnSpawn = false
siegGui.DisplayOrder = 50
sieg.Parent = siegGui
siegGui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
local titel = text(sieg, UDim2.new(0.9, 0, 0.16, 0), UDim2.fromScale(0.5, 0.34), 90)
titel.FontFace = Font.fromEnum(Enum.Font.Creepster)
titel.Text = "ENTKOMMEN"
local zeit = text(sieg, UDim2.new(0.8, 0, 0.06, 0), UDim2.fromScale(0.5, 0.54), 28)

local function siegAnzeige()
	local an = map:GetAttribute("Gewonnen") == true
	if an then
		local s = (suche:GetAttribute("Zeit") :: number?) or 0
		zeit.Text = string.format("Zeit: %d:%02d. Gleich beginnt eine neue Runde.", s // 60, s % 60)
		sieg.Visible = true
		task.wait(1.5) -- erst schwingt das Tor auf
		if map:GetAttribute("Gewonnen") == true then
			TweenService:Create(sieg, TweenInfo.new(1.5), { BackgroundTransparency = 0.15 }):Play()
		end
	elseif sieg.Visible then
		sieg.Visible = false
		sieg.BackgroundTransparency = 1
		zeige("Neue Runde: Die Schlüssel sind neu versteckt.", 6)
	end
end
map:GetAttributeChangedSignal("Gewonnen"):Connect(siegAnzeige)
if map:GetAttribute("Gewonnen") == true then
	siegAnzeige()
end
]==])

ChangeHistoryService:SetWaypoint("HorrorHaus gebaut")
local anzahl = 0
for _, d in map:GetDescendants() do
	if d:IsA("BasePart") then
		anzahl += 1
	end
end
print("HorrorHaus fertig:", anzahl, "Teile. Mit F5 testen.")
