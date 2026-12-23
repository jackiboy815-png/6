-- Reine Spielregeln ohne Roblox-Aufrufe. Dadurch lassen sich die Berechnungen einzeln prüfen.
local Rules = {}

function Rules.clamp(v, lo, hi)
	if v < lo then
		return lo
	end
	if v > hi then
		return hi
	end
	return v
end

-- Echte Zahl: keine NaN, keine Unendlichkeit.
function Rules.isNumber(v)
	return type(v) == "number" and v == v and v > -math.huge and v < math.huge
end

function Rules.isInt(v, lo, hi)
	return Rules.isNumber(v) and v == math.floor(v) and v >= lo and v <= hi
end

-- Rastert einen Wert auf ein Gitter (z.B. 8 Studs).
function Rules.snap(v, grid)
	return math.floor(v / grid + 0.5) * grid
end

function Rules.damage(base, multiplier)
	return base * multiplier
end

-- Wählt einen Eintrag nach Gewicht. roll ist eine Zahl in [0, 1).
function Rules.pickWeighted(entries, roll)
	local total = 0
	for _, e in ipairs(entries) do
		total = total + e.Weight
	end
	local r = roll * total
	for _, e in ipairs(entries) do
		if r < e.Weight then
			return e
		end
		r = r - e.Weight
	end
	return entries[#entries]
end

-- Zieht `rolls` Mal aus der Beutetabelle. random liefert Zahlen in [0, 1).
function Rules.rollLoot(entries, rolls, random)
	local items = {}
	for _ = 1, rolls do
		local e = Rules.pickWeighted(entries, random())
		items[#items + 1] = { Kind = e.Kind, Id = e.Id, Amount = e.Amount }
	end
	return items
end

-- Erster freier Slot. Ist alles voll, wird der gewählte Slot getauscht.
function Rules.pickSlot(slots, maxSlots, selected)
	for i = 1, maxSlots do
		if slots[i] == nil then
			return i
		end
	end
	return selected
end

-- Nachladen aus der Reserve. Gibt neues Magazin, neue Reserve und die genommene Menge zurück.
function Rules.reload(mag, magSize, reserve)
	local need = magSize - mag
	if need <= 0 or reserve <= 0 then
		return mag, reserve, 0
	end
	local take = math.min(need, reserve)
	return mag + take, reserve - take, take
end

-- Das Schild nimmt den Schaden zuerst. Gibt neues Schild und Rest-Schaden zurück.
function Rules.absorb(shield, amount)
	if amount <= 0 then
		return shield, 0
	end
	local absorbed = math.min(shield, amount)
	return shield - absorbed, amount - absorbed
end

-- Heilung bis zur Obergrenze. Heilt nie nach unten.
function Rules.heal(current, amount, cap)
	local target = math.min(current + amount, cap)
	if target < current then
		return current
	end
	return target
end

-- Stapel mit Obergrenze: nimmt auf, was passt. Gibt neuen Stand und den Rest zurück.
function Rules.stack(count, amount, max)
	local room = math.max(0, max - count)
	local taken = math.min(room, amount)
	return count + taken, amount - taken
end

-- Liegt der Punkt (x, z) im Kreis um (cx, cz)?
function Rules.insideCircle(x, z, cx, cz, radius)
	local dx, dz = x - cx, z - cz
	return dx * dx + dz * dz <= radius * radius
end

-- Zeitplan des Nebelrings. t = Sekunden seit Kampfbeginn.
-- Rückgabe: Radius, Schaden pro Sekunde, Phase (0 = noch keine Verengung),
-- Sekunden bis zur nächsten Änderung (0 = keine mehr) und ob er sich gerade zusammenzieht.
function Rules.zoneAt(t, startRadius, phases, shrinkSeconds)
	local radius = startRadius
	local acc = 0
	for i, p in ipairs(phases) do
		local shrinkStart = acc + p.Wait
		if t < shrinkStart then
			local dps = 0
			if i > 1 then
				dps = phases[i - 1].Dps
			end
			return { Radius = radius, Dps = dps, Phase = i - 1, NextIn = shrinkStart - t, Shrinking = false }
		end
		local shrinkEnd = shrinkStart + shrinkSeconds
		if t < shrinkEnd then
			local f = (t - shrinkStart) / shrinkSeconds
			return {
				Radius = radius + (p.Radius - radius) * f,
				Dps = p.Dps,
				Phase = i,
				NextIn = shrinkEnd - t,
				Shrinking = true,
			}
		end
		radius = p.Radius
		acc = shrinkEnd
	end
	local last = phases[#phases]
	return { Radius = radius, Dps = last.Dps, Phase = #phases, NextIn = 0, Shrinking = false }
end

return Rules
