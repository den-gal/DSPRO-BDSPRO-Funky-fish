"""Room, lights, desk and viewpoints for the preview images of the factory model.

Nothing here goes into the glTF file: build.py and assemble.py call setup()
only after the export. The viewpoints stand where the reference photos of
our factory were taken, so that an image and a photo can be put side by
side. The room is the lab of the photos reduced to what lights the factory
and shows in its reflections: a ceiling of square office panels, light
walls, a row of windows with pleated blinds at the back (photo 4) and the
oak desks. All of it is procedural; no image file is loaded.
"""

import math
from pathlib import Path

import bpy
from mathutils import Vector

# name: (eye, target, focal length in mm on a 36 mm sensor). Metres, in the world of the finished model:
# X to the sorting line, Y to the back (multi-processing station), Z up from the underside of the tray.
# The photo views are camera fits to the phone photos (audit, 2026-12-18): phone wide lens from 0.4-0.9 m.
# Their Z assumes the lowest point of the model is 33.85 mm below the factory origin.
VIEWS: dict[str, tuple[tuple[float, float, float], tuple[float, float, float], float]] = {
    # Photo 1: from the front, standing.
    "front": ((-0.1177, -0.5485, 0.8177), (-0.1398, 0.0701, 0.0323), 20.18),
    # Photo 2: from the left, behind the PLC.
    "plc_side": ((-0.9071, 0.0365, 0.4100), (-0.0084, -0.0079, -0.0263), 24.0),
    # Photo 3: from the front, at the height of the delivery station.
    "delivery": ((0.0512, -0.6262, 0.5912), (0.0622, 0.1807, 0.0006), 24.0),
    # Photo 4: between warehouse and gripper, looking to the back.
    "close": ((-0.1526, -0.3308, 0.3119), (0.1210, 0.5770, -0.0061), 14.55),
    # Photo 5: from the right, over the sorting line.
    "right_side": ((0.8876, -0.0017, 0.5739), (0.0100, -0.0061, 0.0945), 30.79),
    "top": ((-0.1, -0.02, 2.0), (-0.1, 0.0, 0.0), 50.0),
}

# Optional lens settings per view, keyed like VIEWS: "fstop" (full-frame equivalent) and "focus_m" (distance
# from the eye; default: the distance to the target). A view not listed gets PHONE_FSTOP focused on its target.
VIEW_EXTRAS: dict[str, dict[str, float]] = {
    "top": {"fstop": 16.0},
}

# The photos are from a phone: f/1.7 on a sensor about 3.6 times smaller than full frame is f/6 at the
# equivalent focal length. That blurs the far end of a close view a little and leaves wide views sharp.
PHONE_FSTOP = 6.0

# Exposure and view transform were tuned so that ft_red (#c3141b) comes out as the deep red of the photos
# (AgX turns saturated red orange and Standard clips it pink-white in the highlights) and the desk lands on
# the brightness of photo 1.
VIEW_TRANSFORM = "Khronos PBR Neutral"
EXPOSURE = -1.5

# The room of the photos, in metres of the model's world (desk top at Z = 0). The windows are at +Y: photo 4
# looks to the back of the factory and sees them.
FLOOR_Z = -0.74
CEILING_Z = 2.0
ROOM_X = (-3.6, 3.6)
ROOM_Y = (-3.0, 3.4)
# Warm white of fluorescent office panels (about 3500 K) and the cool daylight of an overcast sky.
PANEL_RGB = (1.0, 0.86, 0.70)
DAYLIGHT_RGB = (0.78, 0.87, 1.0)

STUDIO_COLLECTION = "studio"


def _collection() -> bpy.types.Collection:
    found = bpy.data.collections.get(STUDIO_COLLECTION)
    if found is None:
        found = bpy.data.collections.new(STUDIO_COLLECTION)
        bpy.context.scene.collection.children.link(found)
    return found


def _box(name: str, low: tuple[float, float, float], high: tuple[float, float, float], material: bpy.types.Material) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    (x0, y0, z0), (x1, y1, z1) = low, high
    corners = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    mesh.from_pydata(corners, [], faces)
    mesh.materials.append(material)
    made = bpy.data.objects.new(name, mesh)
    _collection().objects.link(made)
    return made


def _plain(name: str, rgb: tuple[float, float, float], roughness: float) -> bpy.types.Material:
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = made.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*rgb, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    return made


def _oak() -> bpy.types.Material:
    """Light oak laminate of the desks (photo 1): fine grain along X, a few darker streaks, a slight sheen."""
    made = bpy.data.materials.new("studio_oak")
    made.use_nodes = True
    nodes, links = made.node_tree.nodes, made.node_tree.links
    shader = nodes["Principled BSDF"]
    coordinates = nodes.new("ShaderNodeTexCoord")
    # Squeezing X stretches every feature along X, which is the grain direction of the desks in photo 1.
    stretch = nodes.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (0.08, 1.0, 1.0)
    links.new(coordinates.outputs["Object"], stretch.inputs["Vector"])
    wobble = nodes.new("ShaderNodeTexNoise")
    wobble.inputs["Scale"].default_value = 3.0
    wobble.inputs["Detail"].default_value = 3.0
    links.new(stretch.outputs["Vector"], wobble.inputs["Vector"])
    warp = nodes.new("ShaderNodeVectorMath")
    warp.operation = "MULTIPLY_ADD"
    warp.inputs[1].default_value = (0.0, 0.025, 0.0)
    links.new(wobble.outputs["Color"], warp.inputs[0])
    links.new(stretch.outputs["Vector"], warp.inputs[2])
    # Grain lines about 2 mm apart, as on the laminate print.
    grain = nodes.new("ShaderNodeTexWave")
    grain.wave_type = "BANDS"
    grain.bands_direction = "Y"
    grain.inputs["Scale"].default_value = 70.0
    grain.inputs["Distortion"].default_value = 6.0
    grain.inputs["Detail"].default_value = 4.0
    grain.inputs["Detail Roughness"].default_value = 0.6
    links.new(warp.outputs["Vector"], grain.inputs["Vector"])
    streaks = nodes.new("ShaderNodeTexNoise")
    streaks.inputs["Scale"].default_value = 9.0
    streaks.inputs["Detail"].default_value = 6.0
    links.new(warp.outputs["Vector"], streaks.inputs["Vector"])
    mix = nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = 0.6
    links.new(grain.outputs["Fac"], mix.inputs[0])
    links.new(streaks.outputs["Fac"], mix.inputs[2])
    ramp = nodes.new("ShaderNodeValToRGB")
    # Albedo of the oak from photo 1 (desk reads #d6bea0 under the room light), darker grain a step browner.
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (0.38, 0.27, 0.17, 1.0)
    ramp.color_ramp.elements[1].position = 1.05
    ramp.color_ramp.elements[1].color = (0.56, 0.44, 0.31, 1.0)
    links.new(mix.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.42
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.0005
    links.new(grain.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return made


def _carpet() -> bpy.types.Material:
    """Dark grey needle-felt carpet of the lab floor (photos 1 and 2)."""
    made = bpy.data.materials.new("studio_carpet")
    made.use_nodes = True
    nodes, links = made.node_tree.nodes, made.node_tree.links
    shader = nodes["Principled BSDF"]
    fleck = nodes.new("ShaderNodeTexNoise")
    fleck.inputs["Scale"].default_value = 600.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.035, 0.037, 0.04, 1.0)
    ramp.color_ramp.elements[1].color = (0.11, 0.115, 0.12, 1.0)
    links.new(fleck.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.95
    return made


def _area_light(
    name: str,
    location: tuple[float, float, float],
    facing: tuple[float, float, float],
    size: tuple[float, float],
    energy_w: float,
    rgb: tuple[float, float, float],
) -> bpy.types.Object:
    data = bpy.data.lights.new(name, type="AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = size
    data.energy = energy_w
    data.color = rgb
    made = bpy.data.objects.new(name, data)
    _collection().objects.link(made)
    made.location = location
    made.rotation_euler = Vector(facing).to_track_quat("-Z", "Y").to_euler()
    # A panel is seen in the glossy red plastic and the aluminium rails, and through the window by the camera.
    made.visible_camera = True
    made.visible_glossy = True
    return made


def _room() -> None:
    walls = _plain("studio_wall", (0.62, 0.61, 0.58), 0.9)
    ceiling = _plain("studio_ceiling", (0.7, 0.7, 0.68), 0.9)
    frame = _plain("studio_window_frame", (0.09, 0.08, 0.06), 0.5)
    (x0, x1), (y0, y1), t = ROOM_X, ROOM_Y, 0.1
    _box("studio_floor", (x0, y0, FLOOR_Z - t), (x1, y1, FLOOR_Z), _carpet())
    _box("studio_ceiling", (x0, y0, CEILING_Z), (x1, y1, CEILING_Z + t), ceiling)
    _box("studio_wall_left", (x0 - t, y0, FLOOR_Z), (x0, y1, CEILING_Z), walls)
    _box("studio_wall_right", (x1, y0, FLOOR_Z), (x1 + t, y1, CEILING_Z), walls)
    _box("studio_wall_front", (x0, y0 - t, FLOOR_Z), (x1, y0, CEILING_Z), walls)

    # The back wall is a row of windows (photo 4): sill 0.95 m above the floor, frames of dark bronze. Each pane
    # is an area light in the wall plane: pleated blinds over the upper part, overcast sky below.
    sill_z, head_z, pane_w, mullion = FLOOR_Z + 0.95, CEILING_Z - 0.2, 1.3, 0.12
    pane_x = [-2.8 + index * (pane_w + mullion) for index in range(5)]
    _box("studio_wall_back_low", (x0, y1, FLOOR_Z), (x1, y1 + t, sill_z), walls)
    _box("studio_wall_back_high", (x0, y1, head_z), (x1, y1 + t, CEILING_Z), walls)
    _box("studio_wall_back_left", (x0, y1, sill_z), (pane_x[0] - mullion, y1 + t, head_z), walls)
    _box("studio_wall_back_right", (pane_x[-1] + pane_w + mullion, y1, sill_z), (x1, y1 + t, head_z), walls)
    for index, left in enumerate(pane_x):
        _box(f"studio_mullion_{index}", (left - mullion, y1 - 0.06, sill_z), (left, y1 + t, head_z), frame)
    _box("studio_mullion_last", (pane_x[-1] + pane_w, y1 - 0.06, sill_z), (pane_x[-1] + pane_w + mullion, y1 + t, head_z), frame)
    _box("studio_window_sill", (x0, y1 - 0.18, sill_z - 0.04), (x1, y1 + t, sill_z), frame)
    blind_z = sill_z + 0.45
    for index, left in enumerate(pane_x):
        centre_x = left + pane_w / 2.0
        _area_light(
            f"studio_sky_{index}", (centre_x, y1 + 0.02, (sill_z + blind_z) / 2.0), (0.0, -1.0, 0.0),
            (pane_w, blind_z - sill_z), 260.0, DAYLIGHT_RGB,
        )
        # The blinds glow with the daylight behind them, dimmer and less blue.
        _area_light(
            f"studio_blind_{index}", (centre_x, y1 + 0.01, (blind_z + head_z) / 2.0), (0.0, -1.0, 0.0),
            (pane_w, head_z - blind_z), 230.0, (0.86, 0.9, 0.97),
        )

    # Ceiling: 625 mm office panels on a grid of about 1.9 m, as in the lab. One sits roughly over the factory,
    # which gives the soft top light and the panel highlights on the red plastic in the photos.
    for ix, x in enumerate((-2.4, -0.5, 1.4, 3.0)):
        for iy, y in enumerate((-2.0, -0.2, 1.6)):
            _area_light(f"studio_panel_{ix}{iy}", (x, y, CEILING_Z - 0.005), (0.0, 0.0, -1.0), (0.6, 0.6), 75.0, PANEL_RGB)


def _desks() -> None:
    """The desks of photo 1: the factory stands near the front edge of one, another row stands behind it."""
    oak = _oak()
    legs = _plain("studio_desk_frame", (0.02, 0.02, 0.022), 0.5)
    for name, (xa, xb), (ya, yb) in (
        ("studio_desk", (-0.9, 0.7), (-0.47, 0.33)),
        ("studio_desk_back", (-0.9, 0.7), (0.35, 1.15)),
        ("studio_desk_right", (0.72, 2.32), (0.35, 1.15)),
        ("studio_desk_far", (-0.9, 0.7), (1.6, 2.4)),
        ("studio_desk_far_right", (0.72, 2.32), (1.6, 2.4)),
    ):
        _box(name, (xa, ya, -0.025), (xb, yb, -0.0005), oak)
        for leg_x in (xa + 0.05, xb - 0.09):
            _box(f"{name}_leg_{leg_x:.2f}", (leg_x, ya + 0.1, FLOOR_Z), (leg_x + 0.04, yb - 0.1, -0.025), legs)


def setup(samples: int = 48, width: int = 1600, height: int = 1200) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    # Adaptive sampling stops on the flat desk and walls early; the noise threshold is what the denoiser
    # cleans without smearing the grid holes of the plates.
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.04
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_light_tree = True
    # A closed room needs a few diffuse bounces for its soft fill; more add time and nothing visible.
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_indirect = 4.0
    scene.cycles.blur_glossy = 1.0
    scene.render.use_persistent_data = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.display_settings.display_device = "sRGB"
    scene.view_settings.view_transform = VIEW_TRANSFORM
    scene.view_settings.look = "None"
    scene.view_settings.exposure = EXPOSURE
    scene.view_settings.gamma = 1.0

    world = bpy.data.worlds.new("studio_world")
    world.use_nodes = True
    # The room is closed; the world only matters for a camera outside of it.
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.52, 0.55, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.2
    scene.world = world

    _room()
    _desks()


def _phone_camera(
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float,
) -> bpy.types.Object:
    scene = bpy.context.scene
    camera = scene.objects.get("preview")
    if camera is None:
        camera = bpy.data.objects.new("preview", bpy.data.cameras.new("preview"))
        _collection().objects.link(camera)
    extras = next(
        (VIEW_EXTRAS.get(name, {}) for name, view in VIEWS.items() if view == (tuple(eye), tuple(target), lens_mm)),
        {},
    )
    camera.data.lens = lens_mm
    camera.data.sensor_width = 36.0
    camera.data.clip_start = 0.01
    camera.data.clip_end = 50.0
    camera.location = Vector(eye)
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.dof.use_dof = True
    camera.data.dof.aperture_fstop = extras.get("fstop", PHONE_FSTOP)
    camera.data.dof.focus_distance = extras.get("focus_m", (Vector(target) - Vector(eye)).length)
    scene.camera = camera
    return camera


def render(
    path: Path,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float = 35.0,
) -> None:
    scene = bpy.context.scene
    _phone_camera(eye, target, lens_mm)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def _model_bounds() -> tuple[Vector, Vector]:
    studio = set(_collection().all_objects)
    low, high = Vector((math.inf,) * 3), Vector((-math.inf,) * 3)
    for item in bpy.context.scene.objects:
        if item.type != "MESH" or item in studio:
            continue
        for corner in item.bound_box:
            point = item.matrix_world @ Vector(corner)
            low = Vector(min(a, b) for a, b in zip(low, point))
            high = Vector(max(a, b) for a, b in zip(high, point))
    return low, high


def turntable(directory: Path, frames: int = 48, radius: float = 1.6, height: float = 0.9, lens_mm: float = 30.0) -> None:
    """Orbit of the whole factory as directory/frame_0001.png and on, starting from the front (photo 1 side).

    radius and height in metres, from the middle of the model and from the desk. setup() must have run.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    low, high = _model_bounds()
    centre = (low + high) / 2.0
    target = (centre.x, centre.y, low.z + 0.35 * (high.z - low.z))
    for frame in range(frames):
        angle = -math.pi / 2.0 + 2.0 * math.pi * frame / frames
        eye = (centre.x + radius * math.cos(angle), centre.y + radius * math.sin(angle), height)
        render(directory / f"frame_{frame + 1:04d}.png", eye, target, lens_mm)
