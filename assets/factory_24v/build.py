"""Build a model of our factory (Training Factory 4.0 24V with PLC, Art. 560840).

This is a Blender script, not a module of the project:

    blender -b -P assets/factory_24v/build.py -- [--renders DIRECTORY]

It writes factory_models/factory_24v/factory_24v.glb. The top nodes carry
the station names of the kickoff slides: HBW, VGR, DPS, MPO, SLD, SSC, ENV.
What is not a station is named after its role: BASE, PLC, IOT_GATEWAY, TXT,
ADAPTER_BOARDS.

No CAD of the 24 V factory is public, so the model has two kinds of parts:

- The stations come from fischertechnik's CAD of the 9 V factory, in the
  glTF file that IMT Atlantique made from it. The mechanics are the same in
  both factories as far as our photos show. SSC is the camera station that
  from_cad.py cut out of that file, with its pan and tilt joints.
- What only the 24 V factory has is drawn here as plain boxes, from the
  photos in docs/camera/reference_photos and the documents of the factory.
  Every such node carries a "source" property that says so. Positions of
  these parts are good to a few centimetres, not better.

The stations are fischertechnik's CAD, which is not ours to pass on:
factory_models/ is ignored by git, and the result stays out of the
repository. All lengths in this file are millimetres; the model is metres.
"""

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
# from_cad.py is a Blender script next door, not a package; its helpers find the joints of the camera station.
sys.path.insert(0, str(REPO_ROOT / "assets" / "camera_station"))
import from_cad

MODELS = REPO_ROOT / "factory_models"
SOURCE = MODELS / "imt_atlantique" / "training_factory_industry_simplified.glb"
CAMERA_STATION = MODELS / "camera_station" / "camera_station.glb"
OUT = MODELS / "factory_24v" / "factory_24v.glb"

MM = 0.001

FROM_CAD = "fischertechnik CAD of the 9 V factory; local use only, do not pass on"
FROM_PHOTOS = "drawn from photos of our factory; shape simplified, position good to a few centimetres"

# Nodes of the 9 V CAD that are stations of the kickoff slides as they are.
STATIONS = ("HBW", "VGR", "DPS", "MPO", "SLD")
SENSOR_UNIT = "MPOSensorUnit"
SENSOR_POLE = "HBWSensorPole"
# The CAD calls the TXT controller beside the input station "Console".
TXT_CONTROLLER = "Console"
# The plate of the 9 V factory; ours stands on a larger tray.
CAD_BASE_PLATE = "FactoryBasePlate"
PLATE_LINKS = "ModulePhysicalLinks"
COMPRESSORS = ("MPOCompressor", "SLDCompressor", "VGRCompressor")

# The station plates of the CAD lie on this height (CAD coordinates).
TRAY_TOP = 63.0
STATION_PLATE_TOP = 71.0
# 1140 x 740 mm with base, from the fischertechnik catalogue of 2024. The
# tray is put around the stations as in photo 01: the sorting line reaches
# the right edge, the control parts take the left quarter.
TRAY_X = (-675.0, 465.0)
TRAY_Y = (-368.0, 372.0)
TRAY_THICKNESS = 18.0
FRAME_WIDTH = 20.0
FRAME_RISE = 12.0

# ET 200SP, width x height x depth from the Siemens data sheets: CPU 1512SP
# 100 x 117 x 75, base unit 15 x 117 x 35, I/O module 15 x 73 x 58, server
# module 7 x 117 x 36. A module plugs into the upper part of its base unit;
# the lower part of the base unit holds the terminals. Photo 02 shows 13
# modules; the parts list of fischertechnik names 9, the trainer package
# brings the rest.
PLC_CPU_WIDTH = 100.0
PLC_MODULE_WIDTH = 15.0
PLC_MODULE_COUNT = 13
PLC_SERVER_MODULE_WIDTH = 7.0
PLC_HEIGHT = 117.0
PLC_CPU_DEPTH = 75.0
PLC_BASE_UNIT_DEPTH = 35.0
PLC_MODULE_HEIGHT = 73.0
# The PLC lies back on its plate so that the module fronts face up and away
# from the factory (photos 01 and 02). The angle is read off the photos.
PLC_LEAN_BACK_DEG = 60.0
# Lower front edge of the CPU, at its outer end.
PLC_FOOT = (-615.0, 290.0)

ADAPTER_BOARD = (80.0, 130.0)
# Centre, height of the surface below and turn about Z of the adapter boards
# we can see in the photos. The documents say every factory module has one;
# the others are hidden. Which board belongs to which module is our guess
# from where it lies.
ADAPTER_BOARDS = {
    "adapter_board_HBW": ((-240.0, 272.0, STATION_PLATE_TOP), 90.0),
    "adapter_board_VGR": ((-82.0, 40.0, TRAY_TOP), 0.0),
    "adapter_board_MPO": ((305.0, 328.0, STATION_PLATE_TOP), 90.0),
    "adapter_board_SLD": ((250.0, -20.0, STATION_PLATE_TOP), 0.0),
}

COLOURS = {
    "tray": ((0.62, 0.63, 0.63), 0.0, 0.5),
    "aluminium": ((0.72, 0.73, 0.74), 1.0, 0.35),
    "black_plate": ((0.02, 0.02, 0.022), 0.0, 0.45),
    "plc_housing": ((0.2, 0.23, 0.27), 0.0, 0.5),
    "plc_front": ((0.36, 0.41, 0.46), 0.0, 0.5),
    "plc_label": ((0.6, 0.63, 0.66), 0.0, 0.6),
    "terminal": ((0.5, 0.5, 0.48), 0.0, 0.6),
    "wires": ((0.85, 0.45, 0.08), 0.0, 0.6),
    "circuit_board": ((0.05, 0.33, 0.12), 0.0, 0.4),
    "relay": ((0.06, 0.16, 0.45), 0.0, 0.4),
    "status_led": ((0.1, 0.9, 0.2), 0.0, 0.3),
    "compressor": ((0.03, 0.17, 0.55), 0.0, 0.4),
}


def material(name: str) -> bpy.types.Material:
    found = bpy.data.materials.get(name)
    if found is not None:
        return found
    colour, metallic, roughness = COLOURS[name]
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = made.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*colour, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return made


def group(
    name: str,
    parent: bpy.types.Object,
    source: str,
    at: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    node = from_cad.empty(name, parent, Vector(at) * MM)
    node["source"] = source
    return node


def box(
    name: str,
    parent: bpy.types.Object,
    low: tuple[float, float, float],
    high: tuple[float, float, float],
    colour: str,
) -> bpy.types.Object:
    """A box between two corners, given in millimetres in the frame of parent."""
    corners = [
        (x, y, z)
        for x in (low[0], high[0])
        for y in (low[1], high[1])
        for z in (low[2], high[2])
    ]
    faces = [
        (0, 1, 3, 2),
        (4, 6, 7, 5),
        (0, 4, 5, 1),
        (2, 3, 7, 6),
        (0, 2, 6, 4),
        (1, 5, 7, 3),
    ]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(
        [tuple(value * MM for value in corner) for corner in corners], [], faces
    )
    mesh.materials.append(material(colour))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def lowest_point(root: bpy.types.Object) -> float:
    return min(
        float(from_cad.world_points(obj)[:, 2].min())
        for obj in (root, *root.children_recursive)
        if obj.type == "MESH"
    )


def remove_tree(root: bpy.types.Object) -> None:
    for obj in (*root.children_recursive, root):
        bpy.data.objects.remove(obj)


def place_camera_station(factory: bpy.types.Object, camera_station: Path) -> None:
    """Put the camera station with joints where the rigid one of the CAD stands."""
    unit = bpy.data.objects[SENSOR_UNIT]
    pan_part, tilt_part = (
        bpy.data.objects[from_cad.PAN_PART],
        bpy.data.objects[from_cad.TILT_PART],
    )
    # from_cad.py moved the pan axis to the Z axis and the floor of the unit to Z = 0, then turned the unit
    # in quarter turns until the camera looked along +Y. The same numbers, taken here, undo that.
    turntable = from_cad.flat_round_faces(pan_part)[0]
    _, looks = from_cad.lens_axis(tilt_part, from_cad.flat_round_faces(tilt_part)[0][2])
    quarter_turns = round(math.atan2(looks[0], looks[1]) / (math.pi / 2))
    stands_at = Matrix.Translation(
        Vector((turntable[1][0], turntable[1][1], lowest_point(unit)))
    ) @ Matrix.Rotation(-quarter_turns * math.pi / 2, 4, "Z")
    remove_tree(unit)

    known = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(camera_station))
    imported = [obj for obj in bpy.data.objects if obj not in known]
    station = next(obj for obj in imported if obj.name == "camera_station")
    station.parent = None
    station.matrix_world = stands_at
    bpy.context.view_layer.update()
    ssc = group("SSC", factory, FROM_CAD, tuple(stands_at.translation / MM))
    from_cad.adopt(station, ssc)
    # The importer wraps a file in a root node of its own when the file has several; nothing may be left of it.
    for obj in imported:
        if obj.parent is None and obj is not station:
            bpy.data.objects.remove(obj)


def build_base(factory: bpy.types.Object) -> None:
    base = group("BASE", factory, FROM_PHOTOS)
    (x_low, x_high), (y_low, y_high) = TRAY_X, TRAY_Y
    box(
        "tray",
        base,
        (x_low, y_low, TRAY_TOP - TRAY_THICKNESS),
        (x_high, y_high, TRAY_TOP),
        "tray",
    )
    frame_low, frame_high = TRAY_TOP - TRAY_THICKNESS - 5.0, TRAY_TOP + FRAME_RISE
    box(
        "frame_front",
        base,
        (x_low - FRAME_WIDTH, y_low - FRAME_WIDTH, frame_low),
        (x_high + FRAME_WIDTH, y_low, frame_high),
        "aluminium",
    )
    box(
        "frame_back",
        base,
        (x_low - FRAME_WIDTH, y_high, frame_low),
        (x_high + FRAME_WIDTH, y_high + FRAME_WIDTH, frame_high),
        "aluminium",
    )
    box(
        "frame_left",
        base,
        (x_low - FRAME_WIDTH, y_low, frame_low),
        (x_low, y_high, frame_high),
        "aluminium",
    )
    box(
        "frame_right",
        base,
        (x_high, y_low, frame_low),
        (x_high + FRAME_WIDTH, y_high, frame_high),
        "aluminium",
    )
    box(
        "plc_plate",
        base,
        (-668.0, -40.0, TRAY_TOP),
        (-480.0, 356.0, TRAY_TOP + 12.0),
        "black_plate",
    )
    box(
        "spare_plate",
        base,
        (-668.0, -350.0, TRAY_TOP),
        (-400.0, -70.0, TRAY_TOP + 5.0),
        "black_plate",
    )
    board = group(
        "power_distribution", base, FROM_PHOTOS, (-600.0, 328.0, TRAY_TOP + 12.0)
    )
    box("board", board, (-35.0, -22.0, 0.0), (35.0, 22.0, 2.0), "circuit_board")
    for index in range(6):
        box(
            f"led_{index + 1}",
            board,
            (-27.0 + 10.0 * index, 8.0, 2.0),
            (-22.0 + 10.0 * index, 13.0, 4.0),
            "status_led",
        )
    from_cad.adopt(bpy.data.objects[PLATE_LINKS], base)


def build_plc(factory: bpy.types.Object) -> None:
    """The ET 200SP station. In its own frame X runs along the rail from the CPU, -Y is the front, Z is up the modules."""
    plc = group("PLC", factory, FROM_PHOTOS + "; sizes from the Siemens data sheets")
    plc["modules"] = (
        "CPU 1512SP F-1 PN (trainer package 6ES7512-1SK00-4AB2) and 13 modules; which module sits in which slot is not recorded"
    )
    carrier_width = (
        PLC_CPU_WIDTH + PLC_MODULE_COUNT * PLC_MODULE_WIDTH + PLC_SERVER_MODULE_WIDTH
    )
    box(
        "carrier",
        plc,
        (-8.0, PLC_CPU_DEPTH, -6.0),
        (carrier_width + 8.0, PLC_CPU_DEPTH + 6.0, PLC_HEIGHT + 6.0),
        "black_plate",
    )
    box(
        "cpu_1512sp",
        plc,
        (0.0, 0.0, 0.0),
        (PLC_CPU_WIDTH, PLC_CPU_DEPTH, PLC_HEIGHT),
        "plc_housing",
    )
    box(
        "cpu_1512sp_front",
        plc,
        (4.0, -2.0, 40.0),
        (PLC_CPU_WIDTH - 4.0, 0.0, PLC_HEIGHT - 4.0),
        "plc_front",
    )
    for index in range(PLC_MODULE_COUNT):
        left = PLC_CPU_WIDTH + index * PLC_MODULE_WIDTH
        # A gap of half a millimetre keeps the modules apart to the eye.
        low, high = left + 0.5, left + PLC_MODULE_WIDTH - 0.5
        box(
            f"base_unit_{index + 1:02d}",
            plc,
            (low, PLC_CPU_DEPTH - PLC_BASE_UNIT_DEPTH, 0.0),
            (high, PLC_CPU_DEPTH, PLC_HEIGHT),
            "plc_housing",
        )
        # The plugged module ends level with the CPU; 58 mm minus what sits inside the base unit.
        box(
            f"module_{index + 1:02d}",
            plc,
            (low, 0.0, PLC_HEIGHT - PLC_MODULE_HEIGHT),
            (high, PLC_CPU_DEPTH - PLC_BASE_UNIT_DEPTH, PLC_HEIGHT),
            "plc_front",
        )
        box(
            f"module_{index + 1:02d}_label",
            plc,
            (left + 2.0, -1.0, 62.0),
            (left + PLC_MODULE_WIDTH - 2.0, 0.0, 108.0),
            "plc_label",
        )
    box(
        "server_module",
        plc,
        (carrier_width - PLC_SERVER_MODULE_WIDTH, PLC_CPU_DEPTH - 36.0, 0.0),
        (carrier_width, PLC_CPU_DEPTH, PLC_HEIGHT),
        "plc_housing",
    )
    # The wires of the model end in a terminal strip in front of the modules and run up into them.
    box(
        "terminal_strip",
        plc,
        (PLC_CPU_WIDTH, -40.0, -30.0),
        (carrier_width, 0.0, -6.0),
        "terminal",
    )
    box(
        "wiring",
        plc,
        (PLC_CPU_WIDTH + 4.0, -22.0, -8.0),
        (carrier_width - 4.0, PLC_CPU_DEPTH - PLC_BASE_UNIT_DEPTH, 36.0),
        "wires",
    )

    lean = Matrix.Rotation(-math.radians(PLC_LEAN_BACK_DEG), 4, "X")
    # The rail runs along the warehouse with the CPU at the far end; the fronts face away from the factory.
    along_the_warehouse = Matrix.Rotation(-math.pi / 2, 4, "Z")
    foot = Vector((PLC_FOOT[0], PLC_FOOT[1], TRAY_TOP + 12.0 + 32.0)) * MM
    plc.matrix_world = Matrix.Translation(foot) @ along_the_warehouse @ lean
    bpy.context.view_layer.update()


def build_gateway(factory: bpy.types.Object) -> None:
    gateway = group(
        "IOT_GATEWAY",
        factory,
        FROM_PHOTOS + "; a Raspberry Pi 4 in a case",
        (-440.0, 332.0, TRAY_TOP),
    )
    box("case", gateway, (-35.0, -48.0, 0.0), (35.0, 48.0, 32.0), "black_plate")


def build_adapter_boards(factory: bpy.types.Object) -> None:
    boards = group("ADAPTER_BOARDS", factory, FROM_PHOTOS)
    width, length = ADAPTER_BOARD
    for name, ((x, y, surface), turn_deg) in ADAPTER_BOARDS.items():
        board = group(name, boards, FROM_PHOTOS, (x, y, surface + 8.0))
        box(
            "board",
            board,
            (-width / 2, -length / 2, 0.0),
            (width / 2, length / 2, 1.6),
            "circuit_board",
        )
        box(
            "plc_header",
            board,
            (-23.0, -length / 2 + 6.0, 1.6),
            (23.0, -length / 2 + 15.0, 10.0),
            "black_plate",
        )
        box(
            "terminals",
            board,
            (-30.0, length / 2 - 14.0, 1.6),
            (30.0, length / 2 - 5.0, 12.0),
            "status_led",
        )
        for index in range(4):
            left = -34.0 + 18.0 * index
            box(
                f"relay_{index + 1}",
                board,
                (left, -12.0, 1.6),
                (left + 12.0, 12.0, 17.0),
                "relay",
            )
        board.rotation_euler = (0.0, 0.0, math.radians(turn_deg))
    bpy.context.view_layer.update()


def fix_materials() -> None:
    # The file marks every material as metal, which renders plastic as dark glass.
    ours = {bpy.data.materials.get(name) for name in COLOURS}
    for made in bpy.data.materials:
        shader = made.node_tree.nodes.get("Principled BSDF") if made.node_tree else None
        if shader is None or made in ours:
            continue
        red, green, blue, _ = shader.inputs["Base Color"].default_value
        if max(red, green, blue) < 0.2:
            # The black of the CAD is a dark grey that lights up to mid grey.
            shader.inputs["Base Color"].default_value = (0.015, 0.015, 0.017, 1.0)
        bare_metal = (
            abs(red - green) < 0.02 and abs(green - blue) < 0.02 and 0.4 < red < 0.7
        )
        shader.inputs["Metallic"].default_value = 1.0 if bare_metal else 0.0
        shader.inputs["Roughness"].default_value = 0.3 if bare_metal else 0.4
    # The compressors of the CAD are light blue; ours are dark blue.
    for name in COMPRESSORS:
        for slot in bpy.data.objects[name].material_slots:
            red, green, blue, _ = (
                slot.material.node_tree.nodes["Principled BSDF"]
                .inputs["Base Color"]
                .default_value
            )
            if blue > 1.5 * red and green > 1.5 * red:
                slot.material = material("compressor")


def build(source: Path, camera_station: Path) -> bpy.types.Object:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    bpy.context.view_layer.update()
    cad_root = next(obj for obj in bpy.data.objects if obj.parent is None)

    factory = from_cad.empty("factory_24v", None, Vector((0.0, 0.0, 0.0)))
    factory["variant"] = (
        "Training Factory Industry 4.0 24V with PLC S7-1500, Art. 560840"
    )
    factory["source"] = (
        "stations: " + FROM_CAD + "; control parts and base: " + FROM_PHOTOS
    )
    for name in STATIONS:
        station = bpy.data.objects[name]
        from_cad.adopt(station, factory)
        station["source"] = FROM_CAD

    place_camera_station(factory, camera_station)

    pole = bpy.data.objects[SENSOR_POLE]
    env = group("ENV", factory, FROM_CAD, tuple(pole.matrix_world.translation / MM))
    from_cad.adopt(pole, env)
    controller = bpy.data.objects[TXT_CONTROLLER]
    txt = group(
        "TXT",
        factory,
        FROM_CAD + "; the CAD shows the older TXT controller, ours is a TXT 4.0",
        tuple(controller.matrix_world.translation / MM),
    )
    from_cad.adopt(controller, txt)

    bpy.data.objects.remove(bpy.data.objects[CAD_BASE_PLATE])
    build_base(factory)
    build_plc(factory)
    build_gateway(factory)
    build_adapter_boards(factory)
    left_over = [obj.name for obj in cad_root.children]
    if left_over:
        raise RuntimeError(f"nodes of the CAD that no station took: {left_over}")
    bpy.data.objects.remove(cad_root)
    fix_materials()

    # The model stands on Z = 0 with the underside of the frame.
    factory.location.z -= lowest_point(factory)
    bpy.context.view_layer.update()
    return factory


def setup_render() -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1100
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("backdrop")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (
        0.85,
        0.87,
        0.9,
        1.0,
    )
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    scene.world = world
    bpy.ops.mesh.primitive_plane_add(size=20.0)
    floor_material = bpy.data.materials.new("floor")
    floor_material.use_nodes = True
    floor_material.node_tree.nodes["Principled BSDF"].inputs[
        "Base Color"
    ].default_value = (0.42, 0.34, 0.24, 1.0)
    bpy.context.active_object.data.materials.append(floor_material)
    for location, energy in (
        ((-1.2, -1.4, 1.8), 50.0),
        ((1.6, -0.4, 1.4), 30.0),
        ((0.2, 1.6, 1.5), 30.0),
    ):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.active_object
        light.data.energy = energy
        light.data.size = 1.5
        light.rotation_euler = (
            (Vector((0.0, 0.0, 0.1)) - Vector(location))
            .to_track_quat("-Z", "Y")
            .to_euler()
        )


def render(
    path: Path,
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    lens_mm: float = 35.0,
) -> None:
    scene = bpy.context.scene
    camera = bpy.data.objects.new("preview", bpy.data.cameras.new("preview"))
    camera.data.lens = lens_mm
    scene.collection.objects.link(camera)
    camera.location = Vector(eye)
    camera.rotation_euler = (
        (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    scene.camera = camera
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera)


def main() -> None:
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=SOURCE,
        help="glTF file of the 9 V factory (default: %(default)s)",
    )
    parser.add_argument(
        "--camera-station",
        type=Path,
        default=CAMERA_STATION,
        help="result of from_cad.py (default: %(default)s)",
    )
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument(
        "--renders", type=Path, help="directory for preview images (default: none)"
    )
    args = parser.parse_args(arguments)
    for needed in (args.source, args.camera_station):
        if not needed.is_file():
            sys.exit(
                f"factory_24v: {needed} is missing (docs/camera/model.md says where the CAD comes from)"
            )

    factory = build(args.source, args.camera_station)
    for node in sorted(factory.children, key=lambda node: node.name):
        print(
            f"NODE {node.name}: {sum(1 for part in node.children_recursive if part.type == 'MESH')} meshes"
        )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=str(args.out),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_extras=True,
        export_yup=True,
    )
    if args.renders is not None:
        args.renders.mkdir(parents=True, exist_ok=True)
        setup_render()
        # The first three stand where photos 01, 02 and 04 of docs/camera/reference_photos were taken.
        render(
            args.renders / "factory_24v_front.png",
            (0.15, -1.2, 0.95),
            (-0.1, 0.0, 0.08),
            28.0,
        )
        render(
            args.renders / "factory_24v_plc_side.png",
            (-1.35, 0.2, 0.62),
            (-0.25, 0.08, 0.12),
            32.0,
        )
        render(
            args.renders / "factory_24v_delivery.png",
            (0.25, -1.0, 0.5),
            (0.05, 0.0, 0.15),
            30.0,
        )
        render(
            args.renders / "factory_24v_top.png",
            (-0.1, -0.02, 1.9),
            (-0.1, 0.0, 0.0),
            35.0,
        )


if __name__ == "__main__":
    main()
