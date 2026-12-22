"""Lights, backdrop and viewpoints for the preview images of the factory model.

Nothing here goes into the glTF file: build.py and assemble.py call setup()
only after the export. The viewpoints stand where the reference photos of
our factory were taken, so that an image and a photo can be put side by
side. There is no room and no desk (the owner wants the model alone): the
factory stands on a seamless neutral floor under the light of the lab of
the photos, reduced to office ceiling panels and a room of plain walls that
fills the reflections. All of it is procedural; no image file is loaded.
"""

import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

# name: (eye, target, focal length in mm on a 36 mm sensor). Metres, in the world of the finished model:
# X to the sorting line, Y to the back (multi-processing station), Z up from the underside of the tray.
# The photo views are the photogrammetry solution for the five phone photos (2026-12-18, with the base
# 37 mm under the factory origin); the images are 4:3 like the photos. "hero" is not a photo: a three-quarter
# view from the front right that shows every station, for documents.
VIEWS: dict[str, tuple[tuple[float, float, float], tuple[float, float, float], float]] = {
    # Photo 1: from the front, standing.
    "front": ((-0.106, -0.442, 0.671), (-0.131, 0.174, -0.117), 16.0),
    # Photo 2: from the left, behind the PLC.
    "plc_side": ((-1.105, -0.013, 0.543), (-0.220, 0.006, 0.077), 35.3),
    # Photo 3: from the front, at the height of the delivery station. Fitted on the outline only, about
    # 30 mm off at the back.
    "delivery": ((0.088, -0.833, 0.568), (0.059, 0.060, 0.119), 32.4),
    # Photo 4: between warehouse and gripper, looking to the back. Fitted on 4 points only.
    "close": ((-0.198, -0.303, 0.282), (0.170, 0.578, -0.015), 13.7),
    # Photo 5: from the right, over the sorting line.
    "right_side": ((0.909, -0.011, 0.567), (0.028, -0.005, 0.094), 31.5),
    "hero": ((0.78, -1.08, 0.78), (-0.09, 0.0, 0.07), 30.0),
    "top": ((-0.1, -0.02, 2.0), (-0.1, 0.0, 0.0), 50.0),
}

# Optional lens settings per view, keyed like VIEWS: "fstop" (full-frame equivalent) and "focus_m" (distance
# from the eye; default: the distance to the target). A view not listed gets the f-number of the phone camera
# its focal length belongs to (PHONE_FSTOP or ULTRA_WIDE_FSTOP), focused on its target.
VIEW_EXTRAS: dict[str, dict[str, float]] = {
    "top": {"fstop": 16.0},
}

# Depth of field of a phone, as full-frame equivalent f-numbers: the main camera (f/1.7, sensor about 4 times
# smaller than full frame) is about f/7; the ultra-wide (f/2.2 on a sensor about 7 times smaller) about
# f/16, which keeps a close view sharp from front to back as in photo 4. Below ULTRA_WIDE_MM of equivalent
# focal length a photo is taken to come from the ultra-wide.
PHONE_FSTOP = 7.0
ULTRA_WIDE_FSTOP = 16.0
ULTRA_WIDE_MM = 22.0

# The light is fitted on photos 1, 2 and 3 together with the colours of kit.PALETTE (docs/factory_model/look.md), so
# a render needs no tone curve and no exposure of its own: "Standard" is plain sRGB, and the tone of the phone is
# close to it (fitted gamma 0.93, no gain in the error). Khronos PBR Neutral pulls the darkest channel of dark
# colours down further, which made the red purer and the black deeper than in the photos.
VIEW_TRANSFORM = "Standard"
EXPOSURE = 0.0

# The panels are warm white (about 3500 K), but the phone balanced the photos: the grey tray reads neutral in
# photos 1 and 5. So only a trace of warmth is left.
PANEL_RGB = (1.0, 0.96, 0.9)

# Radiance of the room by direction: the white ceiling, the walls, and the desk below the horizon. A wall fades into
# its neighbours, and all of them into the ceiling between these two sines of the height above the horizon.
# The photos say that most of the light comes from the side walls and little from the back of the room.
ROOM = {"ceiling": 0.72, "right": 1.17, "left": 0.86, "front": 0.45, "back": 0.17, "floor": 0.13}
CEILING_FROM = (0.35, 0.75)

# What the camera sees behind the model: about the brightness of the lit floor around it, so that floor and
# backdrop meet without a line. The floor turns into the backdrop between these distances from the model's
# origin (m): the floor under the tray (at most 0.8 m out) keeps its contact shadows.
BACKDROP_RGB = (0.265, 0.265, 0.26)
FADE_M = (1.2, 2.6)

# Render-only surface finish of the model's materials (setup() runs after the glTF export, so none of it
# reaches the files). The CAD bricks have sharp edges that catch no light; a real moulded edge is rounded
# by a few tenths of a millimetre and shows a thin highlight. The large faces of moulded plastic are not
# perfectly even either; the variation is kept below what would read as dirt.
EDGE_RADIUS_M = 0.00035
EDGE_SAMPLES = 4
SURFACE_ROUGHNESS_SPREAD = 0.05
SURFACE_BUMP = 0.015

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


def _room_image() -> bpy.types.Image:
    """The light of ROOM by direction, as the equirectangular picture that Blender takes for a world."""
    height, width = 128, 256
    up = np.sin(((np.arange(height) + 0.5) / height - 0.5) * math.pi)[:, None]
    turn = ((np.arange(width) + 0.5) / width - 0.5) * 2.0 * math.pi
    right, back = -np.cos(turn)[None], np.sin(turn)[None]
    # The squares of the two add up to one all around, so a corner of the room is neither a line nor a bright spot.
    walls = sum(ROOM[name] * np.maximum(side, 0.0) ** 2 for name, side in (("right", right), ("left", -right), ("back", back), ("front", -back)))
    ceiling = np.clip((up - CEILING_FROM[0]) / (CEILING_FROM[1] - CEILING_FROM[0]), 0.0, 1.0)
    ceiling = ceiling * ceiling * (3.0 - 2.0 * ceiling)
    grey = np.where(up > 0.0, walls * (1.0 - ceiling) + ROOM["ceiling"] * ceiling, ROOM["floor"])
    pixels = np.ones((height, width, 4), np.float32)
    pixels[..., :3] = grey[..., None]
    image = bpy.data.images.new("studio_room", width, height, float_buffer=True, is_data=True)
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    return image


def _world() -> bpy.types.World:
    """Light of the office for the factory, a plain backdrop for the camera.

    Light and reflections come from the room of ROOM. Rays from the camera see one neutral grey instead, close
    to the far floor, so the backdrop has no horizon line.
    """
    world = bpy.data.worlds.new("studio_world")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    room = nodes.new("ShaderNodeTexEnvironment")
    room.image = _room_image()
    path = nodes.new("ShaderNodeLightPath")
    backdrop = nodes.new("ShaderNodeMix")
    backdrop.data_type = "RGBA"
    # The mix node has float, vector and colour sockets of the same names; index 6/7/2 are the colour ones.
    colour_a, colour_b, colour_result = backdrop.inputs[6], backdrop.inputs[7], backdrop.outputs[2]
    colour_b.default_value = (*BACKDROP_RGB, 1.0)
    links.new(path.outputs["Is Camera Ray"], backdrop.inputs["Factor"])
    links.new(room.outputs["Color"], colour_a)
    links.new(colour_result, nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = 1.0
    return world


def _floor() -> None:
    """Seamless neutral floor, a shade darker than the grey tray so that the tray edge stays visible.

    Seen from the camera it fades into the backdrop colour from FADE_M on: a lit plane alone ends in a
    horizon line (dark far floor, bright grazing reflection) that no photo of a model on a cyclorama has.
    Light and shadows near the factory are those of the plain floor.
    """
    made = bpy.data.materials.new("studio_floor")
    made.use_nodes = True
    nodes, links = made.node_tree.nodes, made.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0.22, 0.22, 0.215, 1.0)
    shader.inputs["Roughness"].default_value = 0.9
    shader.inputs["Specular IOR Level"].default_value = 0.2
    backdrop = nodes.new("ShaderNodeEmission")
    backdrop.inputs["Color"].default_value = (*BACKDROP_RGB, 1.0)
    position = nodes.new("ShaderNodeNewGeometry")
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "LENGTH"
    links.new(position.outputs["Position"], distance.inputs[0])
    fade = nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHSTEP"
    fade.inputs["From Min"].default_value = FADE_M[0]
    fade.inputs["From Max"].default_value = FADE_M[1]
    links.new(distance.outputs["Value"], fade.inputs["Value"])
    path = nodes.new("ShaderNodeLightPath")
    camera_only = nodes.new("ShaderNodeMath")
    camera_only.operation = "MULTIPLY"
    links.new(fade.outputs["Result"], camera_only.inputs[0])
    links.new(path.outputs["Is Camera Ray"], camera_only.inputs[1])
    mix = nodes.new("ShaderNodeMixShader")
    links.new(camera_only.outputs["Value"], mix.inputs["Fac"])
    links.new(shader.outputs["BSDF"], mix.inputs[1])
    links.new(backdrop.outputs["Emission"], mix.inputs[2])
    links.new(mix.outputs["Shader"], nodes["Material Output"].inputs["Surface"])
    mesh = bpy.data.meshes.new("studio_floor")
    half = 25.0
    mesh.from_pydata([(-half, -half, -0.0005), (half, -half, -0.0005), (half, half, -0.0005), (-half, half, -0.0005)], [], [(0, 1, 2, 3)])
    mesh.materials.append(made)
    floor = bpy.data.objects.new("studio_floor", mesh)
    _collection().objects.link(floor)


def _lights() -> None:
    # Ceiling panels 625 mm square, 2 m above the desk, one nearly over the factory and the others around it
    # as in a lab grid: the soft shadows of photo 1 and the square highlights on the red plastic. Their power is
    # part of the fit. The windows of photo 4 are left out: photos 1, 2 and 3 show no light from them.
    for name, location, energy in (
        ("studio_panel_over", (-0.3, -0.4, 2.0), 12.5),
        ("studio_panel_left", (-1.9, 0.2, 2.0), 11.0),
        ("studio_panel_right", (1.5, -0.6, 2.0), 14.0),
        ("studio_panel_back", (0.2, 1.4, 2.0), 27.0),
    ):
        _area_light(name, location, (location[0], location[1], 0.0), (0.62, 0.62), energy, PANEL_RGB)


def _finish_surfaces() -> None:
    """Rounded edges for every material of the model, faint unevenness for the plastics."""
    studio = {slot.material for item in _collection().all_objects for slot in item.material_slots if slot.material}
    for made in bpy.data.materials:
        if made in studio or not made.use_nodes or made.users == 0:
            continue
        nodes, links = made.node_tree.nodes, made.node_tree.links
        shader = next((node for node in nodes if node.type == "BSDF_PRINCIPLED"), None)
        if shader is None or shader.inputs["Normal"].is_linked or shader.inputs["Emission Strength"].default_value > 0.0:
            continue
        bevel = nodes.new("ShaderNodeBevel")
        bevel.samples = EDGE_SAMPLES
        bevel.inputs["Radius"].default_value = EDGE_RADIUS_M
        normal = bevel.outputs["Normal"]
        if shader.inputs["Metallic"].default_value < 0.5 and not shader.inputs["Roughness"].is_linked:
            # World position: the CAD objects carry their own scales, so object space would give every
            # brick a different grain. About 3 mm blotches, as on injection-moulded faces.
            position = nodes.new("ShaderNodeNewGeometry")
            blotch = nodes.new("ShaderNodeTexNoise")
            blotch.inputs["Scale"].default_value = 300.0
            blotch.inputs["Detail"].default_value = 2.0
            links.new(position.outputs["Position"], blotch.inputs["Vector"])
            spread = nodes.new("ShaderNodeMapRange")
            base = shader.inputs["Roughness"].default_value
            spread.inputs["To Min"].default_value = max(0.0, base - SURFACE_ROUGHNESS_SPREAD)
            spread.inputs["To Max"].default_value = base + SURFACE_ROUGHNESS_SPREAD
            links.new(blotch.outputs["Fac"], spread.inputs["Value"])
            links.new(spread.outputs["Result"], shader.inputs["Roughness"])
            bump = nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = SURFACE_BUMP
            bump.inputs["Distance"].default_value = 0.0002
            links.new(blotch.outputs["Fac"], bump.inputs["Height"])
            links.new(bevel.outputs["Normal"], bump.inputs["Normal"])
            normal = bump.outputs["Normal"]
        links.new(normal, shader.inputs["Normal"])


def setup(samples: int = 48, width: int = 1600, height: int = 1200) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    # Adaptive sampling stops early on the floor and the flat tray. A threshold of 0.1 is coarse for a still,
    # but the denoiser cleans it without smearing the grid holes of the plates (checked against 0.04 on the
    # front view) and it halves the time of a 48-sample view.
    scene.cycles.use_adaptive_sampling = True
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
    _finish_surfaces()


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
    camera.data.dof.aperture_fstop = extras.get("fstop", ULTRA_WIDE_FSTOP if lens_mm < ULTRA_WIDE_MM else PHONE_FSTOP)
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


def turntable(directory: Path, frames: int = 48, radius: float = 1.4, height: float = 0.85, lens_mm: float = 30.0) -> None:
    """Orbit of the whole factory as directory/frame_0001.png and on, starting from the front (photo 1 side).

    radius and height in metres, from the middle of the model and from the floor (Z = 0). setup() must have run.
    To make a video of the frames:
        nix shell nixpkgs#ffmpeg -c ffmpeg -framerate 24 -i DIRECTORY/frame_%04d.png
            -c:v libx264 -pix_fmt yuv420p -crf 18 turntable.mp4   (one command line)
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
