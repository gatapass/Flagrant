extends Node3D
## Projectile : simulé partout pour l'image, l'hôte seul décide des dégâts.
const D := preload("res://scripts/data.gd")
const L := preload("res://scripts/look.gd")
const FX := preload("res://scripts/fx.gd")
var pid := 0
var w := 5
var by := 0
var vel := Vector3.ZERO
var life := 0.0
var bounces := 0
var hole := -1.0
var trail := 0.0
var done := false
var vis: Node3D

func setup(id: int, wp: int, who: int, pos: Vector3, dir: Vector3) -> void:
	pid = id; w = wp; by = who
	position = pos
	vel = dir * D.W[w].speed
	if w == 7: vel.y += 3.0
	vis = Node3D.new()
	add_child(vis)
	var c := Color(D.W[w].col)
	match w:
		5:
			L.add(vis, L.ball(0.17), L.mat(c, 0.4, 0, 1.1))
			L.add(vis, L.ball(0.1), L.mat(Color("fff2d0"), 0.4, 0, 4.0), Vector3(0, 0, -0.1))
		7: 
			L.add(vis, L.ball(0.15), L.mat(c, 0.3, 0, 1.1))
			L.add(vis, L.tor(0.15, 0.19), L.mat(Color("2b2f45"), 0.5))
		8:
			L.add(vis, L.ball(0.16), L.mat(Color("050309"), 0.1))
			L.add(vis, L.tor(0.2, 0.25), L.mat(c, 0.3, 0, 1.1))
	var l := OmniLight3D.new()
	l.light_color = c
	l.light_energy = 1.6
	l.omni_range = 5.0
	add_child(l)

func _physics_process(dt: float) -> void:
	if done or Game.world == null or get_parent() != Game.world: return
	life += dt
	if hole >= 0.0:
		hole += dt
		vis.rotation += Vector3(3, 7, 2) * dt
		vis.scale = Vector3.ONE * (1.0 + 2.6 * minf(hole * 3.0, 1.0) + sin(hole * 20.0) * 0.15)
		Game.pull(global_position, by, dt)
		if hole > 1.7: explode()
		return
	if life > 6.0:
		explode()
		return
	if w == 7 and life > 2.0:
		explode()
		return
	vel.y -= D.W[w].grav * dt
	var a := global_position
	var b := a + vel * dt
	var q := PhysicsRayQueryParameters3D.create(a, b, 3)
	var me = Game.fighters.get(by)
	if me and is_instance_valid(me): q.exclude = [me.get_rid()]
	var h := get_world_3d().direct_space_state.intersect_ray(q)
	if h:
		var f = h.collider if h.collider is CharacterBody3D else null
		if f and Game.same_team(f.id, by) and f.id != by:
			global_position = b
			return
		if w == 7 and f == null and bounces < 5:
			bounces += 1
			global_position = h.position + h.normal * 0.08
			vel = vel.bounce(h.normal) * 0.72
			Sfx.at("jump", global_position, -4.0, 1.5)
			return
		global_position = h.position + h.normal * 0.12
		if w == 8 and hole < 0.0:
			hole = 0.0
			global_position += h.normal * 0.9
			Sfx.at("hole", global_position, 3.0)
			return
		explode()
		return
	global_position = b
	if vel.length() > 0.1 and absf(vel.normalized().y) < 0.98: vis.look_at(b + vel, Vector3.UP)
	if b.y < Game.world.kill_y: done = true; queue_free(); return
	trail += dt
	if trail > 0.045:
		trail = 0.0
		FX.sparks(get_parent(), a, Color(D.W[w].col), 2, 0.8, 0.09, 0.35)

func explode() -> void:
	if done: return
	done = true
	visible = false
	if multiplayer.is_server(): Game.server_boom(self)
	get_tree().create_timer(1.0).timeout.connect(queue_free)
