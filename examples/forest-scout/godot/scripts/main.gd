extends Node2D

const Replay = preload("res://scripts/replay.gd")
const RESOURCE := "res://assets/forest-scout"
const EXTENSION := "res://bin/spine_godot_extension.gdextension"
const WALK_SPEED := 156.0
const ART_SCALE := 0.34
const GROUND := 490.0
const DRAW_ORIGIN := Vector2(-585.0, 44.0)

@onready var character: Node2D = $Character
@onready var facing: Node2D = $Character/Facing
@onready var label: Label = $HUD/State

var animation_state: Object
var active_clip := ""
var direction := 1


func _ready() -> void:
	if not _load_scout():
		if "--verify" in OS.get_cmdline_user_args():
			get_tree().quit(1)
		return
	_set_clip("idle")
	if "--verify" in OS.get_cmdline_user_args():
		Replay.run(self)


func _load_scout() -> bool:
	if not ClassDB.class_exists("SpineSprite") and FileAccess.file_exists(EXTENSION):
		GDExtensionManager.load_extension(EXTENSION)
	if not ClassDB.class_exists("SpineSprite"):
		return _show_failure("Install Spine 4.2 with setup-spine.ps1, then reopen Godot.")
	var skeleton_file := _spine_resource(RESOURCE + ".spine-json",
			"SpineSkeletonFileResource", "load_from_file")
	var atlas := _spine_resource(RESOURCE + ".atlas", "SpineAtlasResource", "load_from_atlas_file")
	if skeleton_file == null or atlas == null:
		return _show_failure("Could not import the supplied .spine-json and atlas.")
	var data := ClassDB.instantiate("SpineSkeletonDataResource") as Resource
	data.set("skeleton_file_res", skeleton_file)
	data.set("atlas_res", atlas)
	var sprite := ClassDB.instantiate("SpineSprite") as Node2D
	sprite.set("skeleton_data_res", data)
	sprite.position = DRAW_ORIGIN * ART_SCALE
	sprite.scale = Vector2.ONE * ART_SCALE
	facing.add_child(sprite)
	animation_state = sprite.call("get_animation_state") as Object
	if animation_state == null:
		return _show_failure("Spine could not create an animation state from this rig.")
	return true


func _spine_resource(path: String, type: String, loader: String) -> Resource:
	if ResourceLoader.exists(path):
		return ResourceLoader.load(path)
	# The first launch can precede the editor's extension-specific import pass.
	var resource := ClassDB.instantiate(type) as Resource
	var result: Variant = resource.call(loader, path)
	if result is int and result != OK:
		return null
	return resource


func _show_failure(message: String) -> bool:
	label.text = message
	push_error(message)
	return false


func _process(delta: float) -> void:
	if animation_state == null:
		return
	var motion := Input.get_axis("move_left", "move_right")
	if is_zero_approx(motion):
		_set_clip("idle")
	else:
		var next_direction := 1 if motion > 0 else -1
		if next_direction != direction:
			direction = next_direction
			facing.transform = Transform2D(Vector2(direction, 0), Vector2.DOWN, Vector2.ZERO)
			_show_state()
		character.position.x = clampf(character.position.x + motion * WALK_SPEED * delta, 88, 872)
		_set_clip("walk")
	queue_redraw()


func _set_clip(clip: String) -> void:
	if clip == active_clip:
		return
	var entry := animation_state.call("set_animation", clip, true, 0) as Object
	if entry == null:
		_show_failure("Missing Spine animation: " + clip)
		return
	active_clip = clip
	_show_state()


func _show_state() -> void:
	label.text = "%s  /  facing %s" % [active_clip, "right" if direction > 0 else "left"]


func snapshot() -> Dictionary:
	var entry := animation_state.call("get_current", 0) as Object
	var animation := entry.call("get_animation") as Object
	return {
		"clip": animation.call("get_name"),
		"at": entry.call("get_track_time"),
		"x": character.position.x,
		"facing": facing.transform.x.x,
	}


func _draw() -> void:
	draw_rect(Rect2(0, 0, 960, 600), Color("#e3ece8"))
	draw_rect(Rect2(0, GROUND, 960, 110), Color("#2e4948"))
	draw_line(Vector2(0, GROUND), Vector2(960, GROUND), Color("#829d93"), 2.0)
	for x in range(48, 961, 96):
		draw_line(Vector2(x, GROUND + 2), Vector2(x, GROUND + 11), Color("#77948a"), 1.5)
	draw_set_transform(Vector2(character.position.x, GROUND - 1), 0, Vector2(1.0, 0.125))
	draw_circle(Vector2.ZERO, 69.0, Color("#b8c9bf"))
	draw_set_transform(Vector2.ZERO)
