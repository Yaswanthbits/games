class_name Data
extends RefCounted
## Species stats, pack formations, spear tiers and per-hunt level settings.
## Hunts cycle goat (1-5) -> sabertooth (6-10) -> mammoth (11-15), then repeat harder.

const ORDER := ["goat", "tiger", "mammoth"]

## weak-point modes: "flicker" = always open early on, then pulses open/shut in later cycles and
## on pack leaders; "special" = open only during the species' special move.
const SPECIES := {
	"goat": {
		"name": "Giant Goat", "plural": "Giant Goats", "hp": 800.0, "speed": 1.7, "knock": 2.2,
		"every": 9.0, "special": "charge", "special_time": 1.3, "special_speed": 3.0,
		"weak": {
			"heart": {"dmg": 420.0, "mode": "flicker"},
			"skull": {"dmg": 300.0, "mode": "flicker"},
			"spine": {"dmg": 260.0, "mode": "flicker"},
		},
		"fur": {"len": 0.05, "density": 2.6, "droop": 0.35, "sheen": 0.25},
		"biome": "meadow", "cry": "goat", "spacing": 3.6,
	},
	"tiger": {
		"name": "Sabertooth", "plural": "Sabertooths", "hp": 1000.0, "speed": 1.9, "knock": 1.8, "weak_size": 1.15,
		"every": 8.0, "special": "roar", "special_time": 1.6, "special_speed": 0.0,
		"weak": {
			"throat": {"dmg": 650.0, "mode": "special"},
			"heart": {"dmg": 450.0, "mode": "flicker"},
			"spine": {"dmg": 320.0, "mode": "flicker"},
		},
		"fur": {"len": 0.022, "density": 3.2, "droop": 0.1, "sheen": 0.3},
		"biome": "steppe", "cry": "tiger", "spacing": 3.8,
	},
	"mammoth": {
		"name": "Woolly Mammoth", "plural": "Woolly Mammoths", "hp": 2400.0, "speed": 1.4, "knock": 0.8, "weak_size": 0.72, "body_pct": 0.032,
		"every": 9.5, "special": "rear", "special_time": 2.4, "special_speed": 0.0,
		"weak": {
			"belly": {"dmg": 1000.0, "mode": "special"},
			"heart": {"dmg": 600.0, "mode": "flicker"},
			"eye_r": {"dmg": 520.0, "mode": "flicker"},
			"eye_l": {"dmg": 520.0, "mode": "flicker"},
		},
		"fur": {"len": 0.16, "density": 2.2, "droop": 0.9, "sheen": 0.2},
		"biome": "tundra", "cry": "mammoth", "spacing": 6.5,
	},
}

## A = adult, Y = young, L = pack leader. One string per hunt within a species block.
const FORM := {
	"goat": ["A", "AY", "YA", "YAY", "YYL"],
	"tiger": ["A", "YA", "AY", "YAY", "YYL"],
	"mammoth": ["A", "YA", "A", "YA", "YL"],
}
const ROLE := {"A": {"s": 1.0, "hp": 1.0}, "Y": {"s": 0.74, "hp": 0.45}, "L": {"s": 1.16, "hp": 0.95}}

const TIERS := [
	{"name": "Stone", "mult": 1.0, "tip": "TipStone"},
	{"name": "Flint", "mult": 1.2, "tip": "TipFlint"},
	{"name": "Bone-barb", "mult": 1.4, "tip": "TipBone"},
	{"name": "Obsidian", "mult": 1.6, "tip": "TipObsidian"},
]

const BODY_PCT := 0.05    # body hit: share of the species' base hp
const LEG_PCT := 0.03     # leg hit, plus a hobble
const HOBBLE_SLOW := 0.3  # speed lost per hobble stack (max 2)
const HOBBLE_TIME := 5.0
const STUN_TIME := 0.85
const CAMP_Z := -5.0      # the palisade line; a beast that reaches it breaks the hunt
const SPAWN_Z := -57.0
const SPEAR_SPEED := 30.0
const GRAVITY := 16.0


static func avg_vital(species: String) -> float:
	var tot := 0.0
	var n := 0
	for w in SPECIES[species]["weak"].values():
		if w["mode"] != "special":
			tot += w["dmg"]
			n += 1
	return tot / maxi(n, 1)


## Everything a hunt needs: who comes, how tough, how fast, how many spears, wind.
static func level_config(hunt: int) -> Dictionary:
	var i := hunt - 1
	var species: String = ORDER[(i / 5) % 3]
	var k := i % 5
	var c := i / 15
	var sp: Dictionary = SPECIES[species]
	var form: String = FORM[species][k]
	var n := form.length()
	var leader := form.contains("L")
	var animals := []
	var total_hp := 0.0
	var lead_hp := 0.0
	for ch in form:
		var role: Dictionary = ROLE[ch]
		var hp: float = sp["hp"] * role["hp"] * (1.0 + 0.05 * k) * (1.0 + 0.3 * c)
		animals.append({"role": ch, "hp": hp, "scale": role["s"]})
		total_hp += hp
		if ch == "L":
			lead_hp = hp
	var avg := avg_vital(species)
	var crits := total_hp / avg
	if leader:
		crits = lead_hp / avg + (crits - lead_hp / avg) * 0.5 + 1.0
	var spears: int = maxi(8, roundi(4.0 + 3.4 * crits) - mini(2, c) + (2 if n == 1 else 0))
	var speed: float = sp["speed"] * (1.0 + 0.04 * k + 0.08 * c) * (0.8 if n == 1 else 1.0) * (0.66 if leader else 1.0)
	var rng := RandomNumberGenerator.new()
	rng.seed = hunt * 7919
	var wind := 0.0
	if hunt >= 6:
		wind = rng.randf_range(0.6, 1.4 + 0.35 * c) * (1.0 if rng.randf() < 0.5 else -1.0)
	return {
		"hunt": hunt, "species": species, "k": k, "cycle": c, "form": form, "count": n,
		"leader": leader, "animals": animals, "speed": speed, "spears": spears,
		"wp_scale": maxf(0.6, (1.25 if n == 1 else 1.0) * (1.0 - 0.03 * k - 0.08 * c)),
		"wind": wind, "specials": n > 1, "flicker": c >= 1, "biome": sp["biome"], "seed": hunt,
	}


static func describe(cfg: Dictionary) -> String:
	var sp: Dictionary = SPECIES[cfg["species"]]
	var who: String = sp["name"] if cfg["count"] == 1 else "%d %s" % [cfg["count"], sp["plural"]]
	if cfg["leader"]:
		who += " with their pack leader"
	return who
