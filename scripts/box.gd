extends Node
## Demande à la box (UPnP) d'ouvrir le port de la partie, et de le refermer ensuite.
## Tout se passe dans un fil à part : une box peut mettre plusieurs secondes à répondre.
enum {RIEN, RECHERCHE, OUVERT, ECHEC, PARTAGE}
signal changed
var state := RIEN
var ip := ""
var why := ""
var _want := false
var _th: Thread
var _job := 0          # 1 : ouvrir, 2 : fermer
var _up: UPNP
var _mapped := false

func ask(on: bool) -> void:
	_want = on
	if on:
		_set_state(RECHERCHE)
	else:
		_set_state(RIEN)
	_next()

func _set_state(s: int) -> void:
	state = s
	changed.emit()

func _next() -> void:
	if _th != null: return
	if _want and state == RECHERCHE: _job = 1
	elif not _want and _mapped: _job = 2
	else: return
	_th = Thread.new()
	_th.start(_open if _job == 1 else _close)

func _process(_dt: float) -> void:
	if _th == null or _th.is_alive(): return
	var r = _th.wait_to_finish()
	_th = null
	if _job == 1:
		_mapped = r.ok
		ip = r.ip
		why = r.why
		if _want: _set_state(OUVERT if r.ok and not r.shared else (PARTAGE if r.ok else ECHEC))
	else:
		_mapped = false
	_next()

func _open() -> Dictionary:
	var o := {"ok": false, "ip": "", "why": "", "shared": false}
	_up = UPNP.new()
	var e := _up.discover(2500, 2, "InternetGatewayDevice")
	if e != UPNP.UPNP_RESULT_SUCCESS or _up.get_gateway() == null or not _up.get_gateway().is_valid_gateway():
		o.why = "ta box ne répond pas (UPnP coupé ?)"
		for i in _up.get_device_count():
			if _up.get_device(i).igd_status == UPNPDevice.IGD_STATUS_DISCONNECTED:
				o.why = "ta box répond, mais n'annonce pas d'adresse Internet à elle (sans doute une adresse partagée par ton opérateur)"
		return o
	o.ip = _up.query_external_address()
	var m := _up.add_port_mapping(Cfg.PORT, Cfg.PORT, "Flagrant", "UDP", 0)
	# certaines box refusent une durée illimitée, d'autres gardent une vieille règle
	if m != UPNP.UPNP_RESULT_SUCCESS:
		_up.delete_port_mapping(Cfg.PORT, "UDP")
		m = _up.add_port_mapping(Cfg.PORT, Cfg.PORT, "Flagrant", "UDP", 14400)
	o.ok = m == UPNP.UPNP_RESULT_SUCCESS
	if not o.ok: o.why = "ta box a refusé (code %d)" % m
	o.shared = not is_public(o.ip)
	return o

func _close() -> Dictionary:
	if _up: _up.delete_port_mapping(Cfg.PORT, "UDP")
	return {}

static func is_public(a: String) -> bool:
	var p := a.split(".")
	if p.size() != 4: return false
	var x := int(p[0])
	var y := int(p[1])
	return not (x == 0 or x == 10 or x == 127 or (x == 192 and y == 168) or (x == 172 and y >= 16 and y <= 31) or (x == 100 and y >= 64 and y <= 127))

## À la fermeture du jeu : on attend la box et on referme derrière soi
func _exit_tree() -> void:
	if _th != null:
		var r = _th.wait_to_finish()
		if _job == 1: _mapped = r.ok
		else: _mapped = false
		_th = null
	if _mapped: _close()
	_mapped = false

func manual(lan: String) -> String:
	return "Ouvre-le à la main sur ta box : port %d, en UDP, vers ce PC (%s)." % [Cfg.PORT, lan]

## Texte du menu Pause
func text(lan: String) -> String:
	match state:
		RECHERCHE: return "Ouverture du port sur ta box…"
		OUVERT: return "Port ouvert tout seul. Donne cette adresse à tes copains : %s" % ip
		PARTAGE: return "La box a dit oui, mais elle n'annonce pas d'adresse Internet publique : tes copains risquent de ne pas pouvoir te rejoindre."
		ECHEC: return "Le port ne s'est pas ouvert tout seul : %s. %s" % [why, manual(lan)]
	return "Ouverture automatique coupée. " + manual(lan)
## Texte court pendant la partie (sans l'adresse, au cas où l'écran est filmé)
func short() -> String:
	return ["", "Ouverture du port sur ta box…", "Port ouvert ! L'adresse à donner est dans le menu Pause.", "Port non ouvert : la marche à suivre est dans le menu Pause.", "Port ouvert, mais adresse Internet partagée : vois le menu Pause."][state]
