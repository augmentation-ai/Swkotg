extends Node3D
## Local design preview. No incoming network data or remote resource loading.
const CITY := "res://examples/starter-realm-city/realm-city.json"
const LIGHTS := [Color("5af2ec"), Color("ffae66"), Color("b9a2ff")]
var orbit := 0.57
var distance := 62.0
var spinning := true
var camera := Camera3D.new()
var calls := 0
var triangles := 0
var canopy: StandardMaterial3D

func piece(at: Vector3, size: Vector3, tint: Color, glow := false, dome := false) -> StandardMaterial3D:
	var mesh: PrimitiveMesh
	if dome:
		var drum := CylinderMesh.new()
		drum.radial_segments = 8
		drum.rings = 0
		drum.height = size.y
		drum.top_radius = size.x * 0.36
		drum.bottom_radius = size.x * 0.5
		mesh = drum
	else:
		var box := BoxMesh.new()
		box.size = size
		mesh = box
	var mat := StandardMaterial3D.new()
	mat.albedo_color = tint
	mat.roughness = 0.74
	if glow:
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mesh.material = mat
	var item := MeshInstance3D.new()
	item.mesh = mesh
	item.position = at
	item.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(item)
	calls += 1
	triangles += mesh.get_faces().size() / 3
	return mat

# Trusted preview-only art hook. A local editor may supply a rights-cleared texture.
# There is deliberately no asset path in the city submission format.
func mount_preview_banner(art: Texture2D) -> bool:
	if not canopy or not art or art.get_width() > 512 or art.get_height() > 512:
		return false
	canopy.albedo_texture = art
	return true

func build_quay() -> void:
	piece(Vector3(0,-1.7,0), Vector3(280,1,280), Color("102b47"))
	piece(Vector3(0,-0.6,0), Vector3(49,1.2,49), Color("344459"))
	for signum in [-1,1]:
		for i in [2,22]:
			piece(Vector3(i*signum,0.07,0), Vector3(0.13,0.08,48), LIGHTS[0], true)
			piece(Vector3(0,0.08,i*signum), Vector3(48,0.08,0.13), LIGHTS[0], true)
		piece(Vector3(1.7*signum,2,9), Vector3(0.35,4,0.35), Color("527791"))
		piece(Vector3(1.7*signum,2,9.22), Vector3(0.09,3.8,0.09), LIGHTS[1], true)
	canopy = piece(Vector3(0,4,9), Vector3(4.5,0.72,1.2), Color.WHITE)
	piece(Vector3(0,4.4,9), Vector3(5,0.12,1.6), LIGHTS[1], true)

func tower(b: Dictionary) -> void:
	var pos := Vector3(b.x*4,0,b.z*4)
	var high := int(b.levels)
	var color: Color = LIGHTS[int(b.tone)]
	piece(pos+Vector3.UP*0.25, Vector3(3.65,0.5,3.65), Color("516679"))
	piece(pos+Vector3.UP*(0.5+high*0.5), Vector3(2.94,high,2.94), Color("253c59"))
	piece(pos+Vector3.UP*(high+0.9), Vector3(2.55,0.8,2.55), color.darkened(0.23), false, b.tone == 2)
	for level in range(1,high+1,2):
		piece(pos+Vector3.UP*level, Vector3(3.02,0.21,3.02), color, true)

func _ready() -> void:
	var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CITY))
	var sky := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("101e39")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("9cb5e3")
	sky.environment = env
	add_child(sky)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38,-48,0)
	sun.light_color = Color("ffdbc3")
	sun.light_energy = 1.65
	add_child(sun)
	build_quay()
	for lot in m.buildings:
		tower(lot)
	add_child(camera)
	camera.fov = 46
	camera.current = true
	position_camera()
	var hud := CanvasLayer.new()
	add_child(hud)
	var title := Label.new()
	title.text = "  %s    /    DESIGN PREVIEW" % str(m.charter.city).to_upper()
	title.position = Vector2(26,22)
	title.add_theme_color_override("font_color", LIGHTS[0])
	title.add_theme_font_size_override("font_size", 23)
	hud.add_child(title)
	var hint := Label.new()
	hint.text = "Drag to orbit    /    Scroll to zoom    /    Space to pause"
	hint.position = Vector2(36,61)
	hint.add_theme_font_size_override("font_size", 16)
	hud.add_child(hint)

func position_camera() -> void:
	camera.position = distance * Vector3(sin(orbit)*0.82,0.58,cos(orbit)*0.82)
	camera.look_at(Vector3(0,3,0))

func _process(delta: float) -> void:
	if spinning:
		orbit += delta*0.09
		position_camera()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenDrag or (event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT):
		spinning = false
		orbit -= event.relative.x*0.009
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			distance = maxf(distance-3,32)
		if event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			distance = minf(distance+3,84)
	if event.is_action_pressed("ui_accept"):
		spinning = not spinning
	position_camera()
