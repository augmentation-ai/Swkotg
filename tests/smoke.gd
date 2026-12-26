extends SceneTree

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	var city = load("res://sdk/quay.tscn").instantiate()
	root.add_child(city)
	await process_frame
	var record: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(city.CITY)).charter
	var registration: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tests/fixtures/registration.json"))
	var valid: bool = JSON.stringify(record).sha256_text() == registration.city_digest
	var old: float = city.orbit
	var drag := InputEventScreenDrag.new()
	drag.relative = Vector2(40,0)
	city._unhandled_input(drag)
	print("QUAY ", city.calls, " ", city.triangles, " digest=", valid, " drag=", city.orbit != old)
	quit(0 if valid and city.orbit != old and not city.spinning else 1)
