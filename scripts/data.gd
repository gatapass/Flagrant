extends RefCounted
## Tables : armes, modes, cartes, noms de bots

# type : ray (instantané), beam (continu), proj (projectile)
const W := {
	1: {"n": "Zappette", "type": "ray", "dmg": 18, "cd": 0.27, "rays": 1, "spread": 0.006, "range": 120.0, "ammo": -1, "max": -1, "col": "9dff6a", "kick": 0.6, "desc": "L'arme de départ, jamais à court"},
	2: {"n": "Moulinette", "type": "ray", "dmg": 9, "cd": 0.085, "rays": 1, "spread": 0.028, "range": 90.0, "ammo": 80, "max": 200, "col": "ffd84a", "kick": 0.25, "desc": "Rafales d'impulsions"},
	3: {"n": "Prisme", "type": "ray", "dmg": 10, "cd": 0.9, "rays": 9, "spread": 0.075, "range": 35.0, "ammo": 12, "max": 36, "col": "ff6ad5", "kick": 2.4, "desc": "Neuf lasers d'un coup, de près"},
	4: {"n": "Fil d'or", "type": "beam", "dmg": 6, "cd": 0.055, "rays": 1, "spread": 0.0, "range": 24.0, "ammo": 110, "max": 260, "col": "ffb52e", "kick": 0.0, "desc": "Rayon continu, garde-le sur la cible"},
	5: {"n": "Comète", "type": "proj", "dmg": 95, "cd": 0.85, "speed": 32.0, "grav": 0.0, "splash": 4.6, "ammo": 6, "max": 24, "col": "ff5a3c", "kick": 2.8, "desc": "Boule de plasma explosive"},
	6: {"n": "Aiguille", "type": "ray", "dmg": 75, "cd": 1.35, "rays": 1, "spread": 0.0, "range": 250.0, "ammo": 6, "max": 24, "col": "b18cff", "kick": 3.0, "desc": "Laser de précision, avec zoom"},
	7: {"n": "Rebondine", "type": "proj", "dmg": 80, "cd": 0.6, "speed": 23.0, "grav": 16.0, "splash": 4.0, "ammo": 8, "max": 30, "col": "4affc3", "kick": 1.4, "desc": "Billes qui rebondissent puis éclatent"},
	8: {"n": "Trou de poche", "type": "proj", "dmg": 70, "cd": 1.6, "speed": 20.0, "grav": 9.0, "splash": 5.0, "ammo": 2, "max": 6, "col": "7a5cff", "kick": 2.0, "desc": "Mini trou noir : il aspire, puis il claque"},
	9: {"n": "Éclair", "type": "ray", "dmg": 1000, "cd": 1.1, "rays": 1, "spread": 0.0, "range": 250.0, "ammo": -1, "max": -1, "col": "ffffff", "kick": 2.4, "desc": "Un tir, un mort"},
}
const RACK := {"w2": [2], "w3": [3], "w4": [4, 7], "w5": [5, 8], "w6": [6]}
const RACE := [1, 2, 3, 7, 4, 5, 6, 8, 9]

enum {FFA, TDM, CTF, DOM, HILL, LMS, RACE_M, BOMB}
const MODES := [
	{"n": "Chacun pour soi", "d": "Tout le monde contre tout le monde. Le premier au score gagne.", "team": false, "lim": [10, 20, 30, 50], "u": "éliminations"},
	{"n": "Match par équipe", "d": "Orange contre Turquoise. Chaque élimination compte pour l'équipe.", "team": true, "lim": [20, 40, 60, 100], "u": "éliminations"},
	{"n": "Capture de drapeau", "d": "Vole le drapeau adverse et ramène-le au tien, qui doit être chez toi.", "team": true, "lim": [2, 3, 5, 8], "u": "captures"},
	{"n": "Domination", "d": "Trois zones à tenir : l'équipe marque tant qu'elle les garde.", "team": true, "lim": [60, 100, 150, 250], "u": "points"},
	{"n": "Colline baladeuse", "d": "Une seule zone à tenir, mais elle déménage toutes les 40 secondes.", "team": true, "lim": [40, 80, 120, 200], "u": "points"},
	{"n": "Dernier debout", "d": "Un nombre de vies limité. Le dernier en jeu gagne.", "team": false, "lim": [3, 5, 8, 12], "u": "vies"},
	{"n": "Course à l'arme", "d": "Une élimination, une nouvelle arme. Le premier à toutes les finir gagne.", "team": false, "lim": [1, 2, 2, 3], "u": "éliminations par arme"},
	{"n": "Bombe", "d": "Pose la bombe chez l'ennemi, ou empêche-la d'exploser. Une seule vie par manche.", "team": true, "lim": [3, 5, 7, 9], "u": "manches"},
]
const MAPS := ["quai", "bocal", "marche", "relais", "usine", "frigo", "plume", "toits", "skate"]
const SKILLS := ["Tranquille", "Normal", "Costaud", "Sans pitié"]
const BOTS := ["Biscotte", "Turbo", "Mamie Laser", "Pixel", "Gaufrette", "Zigzag", "Nougat", "Capitaine", "Moutarde", "Pépite", "Ficelle", "Tornade", "Cornichon", "Praline", "Zébulon", "Réglisse"]
const FFA_COL := ["ff8a2b", "19c8c0", "ff4f8b", "9be038", "a77bff", "ffd23f", "4aa3ff", "ff5a4a", "3ddc97", "e8e8ff", "c98a4b", "ff9ee0"]

static var _cache := {}
static func map(k: String) -> Dictionary:
	if not _cache.has(k):
		_cache[k] = JSON.parse_string(FileAccess.get_file_as_string("res://maps/%s.json" % k))
	return _cache[k]
static func v3(a) -> Vector3: return Vector3(a[0], a[1], a[2])
