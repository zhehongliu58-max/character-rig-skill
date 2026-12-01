extends RefCounted


static func run(stage: Node) -> void:
	await stage.get_tree().create_timer(0.22).timeout
	var idle: Dictionary = stage.snapshot()
	if not await _check(stage, "idle-right", idle, idle.x, 0, "idle", 1):
		return

	Input.action_press("move_right")
	await stage.get_tree().create_timer(0.48).timeout
	var right: Dictionary = stage.snapshot()
	if not await _check(stage, "walk-right", right, idle.x, 25, "walk", 1):
		return

	Input.action_release("move_right")
	Input.action_press("move_left")
	await stage.get_tree().create_timer(0.43).timeout
	var left: Dictionary = stage.snapshot()
	if not await _check(stage, "walk-left", left, right.x, 25, "walk", -1):
		return
	if left.at <= right.at:
		_fail(stage, "Direction change restarted the walk track.")
		return

	Input.action_release("move_left")
	var released_x: float = stage.snapshot().x
	await stage.get_tree().create_timer(0.28).timeout
	var stopped: Dictionary = stage.snapshot()
	if not await _check(stage, "idle-left", stopped, released_x, 0, "idle", -1):
		return
	if absf(stopped.x - released_x) > 1:
		_fail(stage, "Released character kept moving.")
		return

	Input.action_press("move_right")
	await stage.get_tree().create_timer(0.32).timeout
	var reverse: Dictionary = stage.snapshot()
	if not await _check(stage, "return-right", reverse, stopped.x, 15, "walk", 1):
		return
	Input.action_release("move_right")
	print("FOREST_SCOUT_REPLAY_PASS")
	stage.get_tree().quit()


static func _check(stage: Node, checkpoint: String, state: Dictionary,
		previous_x: float, distance: float, clip: String, direction: int) -> bool:
	if state.clip != clip or state.facing != direction or state.at < 0.04:
		_fail(stage, "%s unexpected animation state %s" % [checkpoint, JSON.stringify(state)])
		return false
	if (state.x - previous_x) * direction < distance:
		_fail(stage, "%s displacement is too small: %s" % [checkpoint, JSON.stringify(state)])
		return false
	print("FOREST_SCOUT_CHECK ", checkpoint, " ", JSON.stringify(state))
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--evidence-dir=") and DisplayServer.get_name() != "headless":
			var folder := argument.trim_prefix("--evidence-dir=")
			await RenderingServer.frame_post_draw
			var picture := stage.get_viewport().get_texture().get_image()
			if picture.save_png(folder.path_join(checkpoint + ".png")) != OK:
				_fail(stage, "Could not save the rendered checkpoint.")
				return false
	return true


static func _fail(stage: Node, message: String) -> void:
	push_error("FOREST_SCOUT_REPLAY_FAIL " + message)
	stage.get_tree().quit(1)
