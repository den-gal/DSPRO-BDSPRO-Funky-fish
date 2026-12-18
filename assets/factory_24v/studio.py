"""Lights, backdrop and viewpoints for the preview images of the factory model.

Nothing here goes into the glTF file: build.py and assemble.py call setup()
only after the export. The viewpoints stand where the reference photos of
our factory were taken, so that an image and a photo can be put side by
side. There is no room and no desk (the owner wants the model alone): the
factory stands on a seamless neutral floor under the light of the lab of
the photos, reduced to soft office ceiling panels, a cool window from the
back (photo 4) and a sky-like world that fills the reflections. All of it
is procedural; no image file is loaded.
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

# Calibrated against photo 1 (mean sRGB of lit areas): grey tray about (174, 178, 173), top of a red
# fischertechnik box about (200, 60, 60). Khronos PBR Neutral keeps base colours as they are up to about
# 0.8 and rolls highlights off to white without the hue shift of AgX (red to orange) or the hard clip
# of Standard (red highlights to pink).
VIEW_TRANSFORM = "Khronos PBR Neutral"
EXPOSURE = -0.6

# The panels are warm white (about 3500 K), but the phone balanced the photos: the grey tray reads neutral in
# photos 1 and 5. So only a trace of warmth is left, against the cooler daylight from the windows (photo 4).
PANEL_RGB = (1.0, 0.96, 0.9)
DAYLIGHT_RGB = (0.88, 0.94, 1.0)

STUDIO_COLLECTION = "studio"


def _collection() -> bpy.types.Collection:
    found = bpy.data.collections.get(STUDIO_COLLECTION)
    if found is None:
        found = bpy.data.collections.new(STUDIO_COLLECTION)
        bpy.context.scene.collection.children.link(found)
    return found


def _area_light(
    name: str,
    location: tuple[float, float, float],
    aim: tuple[float, float, float],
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
    made.rotation_euler = (Vector(aim) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    # The panel shapes are what the photos show in the glossy red plastic and on the aluminium rails;
    # seen directly they would hang in the air of a room that is not there.
    made.visible_camera = False
    made.visible_glossy = True
    return made


def _world() -> bpy.types.World:
    """Brighter above than at the horizon, dark below: what a lit office gives the reflections."""
    world = bpy.data.worlds.new("studio_world")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    direction = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(direction.outputs["Generated"], split.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    elements = ramp.color_ramp.elements
    elements[0].position, elements[0].color = 0.0, (0.02, 0.02, 0.02, 1.0)
    elements[1].position, elements[1].color = 1.0, (0.2, 0.195, 0.185, 1.0)
    # Generated is the view direction, so Z below 0 (the floor side) clamps to the dark end.
    horizon = elements.new(0.03)
    horizon.color = (0.11, 0.11, 0.108, 1.0)
    links.new(split.outputs["Z"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = 1.0
    return world


def _floor() -> None:
    """Seamless floor; its colour sits between desk and tray so that neither stands out against it."""
    made = bpy.data.materials.new("studio_floor")
    made.use_nodes = True
    shader = made.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0.30, 0.29, 0.275, 1.0)
    shader.inputs["Roughness"].default_value = 0.6
    mesh = bpy.data.meshes.new("studio_floor")
    half = 25.0
    mesh.from_pydata([(-half, -half, -0.0005), (half, -half, -0.0005), (half, half, -0.0005), (-half, half, -0.0005)], [], [(0, 1, 2, 3)])
    mesh.materials.append(made)
    floor = bpy.data.objects.new("studio_floor", mesh)
    _collection().objects.link(floor)


def _lights() -> None:
    centre = (-0.1, 0.0, 0.1)
    # Ceiling panels 625 mm square, 2 m above the desk, one nearly over the factory and two to the sides
    # as in a lab grid; together they give the soft top light and the soft shadows of photo 1.
    for name, location, energy in (
        ("studio_panel_over", (-0.3, -0.4, 2.0), 36.0),
        ("studio_panel_left", (-1.9, 0.2, 2.0), 24.0),
        ("studio_panel_right", (1.5, -0.6, 2.0), 24.0),
        ("studio_panel_back", (0.2, 1.4, 2.0), 20.0),
    ):
        _area_light(name, location, (location[0], location[1], 0.0), (0.62, 0.62), energy, PANEL_RGB)
    # The row of windows at the back: a wide, low, cool source that rims the back edges of the stations.
    _area_light("studio_window", (0.0, 3.0, 1.0), centre, (4.0, 1.2), 60.0, DAYLIGHT_RGB)


def setup(samples: int = 48, width: int = 1600, height: int = 1200) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    # Adaptive sampling stops early on the floor and the flat tray; the noise threshold is what the
    # denoiser cleans without smearing the grid holes of the plates.
    scene.cycles.use_adaptive_sampling = True
    # 0.1 is coarse for a still, but the denoiser hides the rest and it halves the time of a 48-sample view.
    scene.cycles.adaptive_threshold = 0.1
    scene.cycles.adaptive_min_samples = 8
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_light_tree = True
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
    scene.world = _world()
    _floor()
    _lights()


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
