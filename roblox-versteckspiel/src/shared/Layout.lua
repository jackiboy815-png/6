-- Grundriss des Hauses. Jedes Zeichen ist eine Kachel (12 x 12 Studs), oben ist Norden.
--   #  Wand                      .  Boden
--   D  Türöffnung                 X  Haustür (Ausgang, zu Beginn verschlossen)
--   C  Schrank (Versteck)         E  Knopfauge (Sammelobjekt, Lillys Puppe)
--   S  Spawn der Spieler          L  Lillys Startpunkt (Kinderzimmer)
--   B  Bett                       T  Tisch
--   K  Küchenzeile                l  Deckenlampe
local Layout = {}

Layout.Rows = {
	"##########################",
	"#KK....#.C....#.C........#",
	"#..l...#...l..#....l..B..#",
	"#...T..D..T...D.....L....#",
	"#......#....E.#...E......#",
	"#......#......#..........#",
	"###D#######D#######D######",
	"#...........l............#",
	"#........................#",
	"###D#######D#######D######",
	"#C.....#....C.#.........C#",
	"#....E.#..E...#..........#",
	"#..l...#.l....#...l......#",
	"#......#......#..S.......#",
	"#......#......#..........#",
	"###################X######",
}

return Layout
