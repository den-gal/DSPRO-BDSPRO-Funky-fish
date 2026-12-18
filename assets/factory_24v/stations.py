"""The stations of the factory, taken from fischertechnik's CAD of the 9 V factory.

No CAD of the 24 V factory is public. The mechanics of the stations are the
same in both factories as far as our photos show, so the stations come from
the glTF file that IMT Atlantique made from the 9 V CAD. SSC is the camera
station that from_cad.py cut out of that file, with its pan and tilt joints.

What the 9 V CAD shows and our factory does not have is taken out here; what
only our factory has is drawn by the modules in parts/.
"""

import math
from pathlib import Path
from typing import Callable

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import FROM_CAD, MM, from_cad

# Nodes of the 9 V CAD that are stations of the kickoff slides as they are.
STATIONS = ("HBW", "VGR", "DPS", "MPO", "SLD")
SENSOR_UNIT = "MPOSensorUnit"
SENSOR_POLE = "HBWSensorPole"
# The CAD calls the TXT controller beside the input station "Console". Ours is a TXT 4.0, drawn in parts/electronics.py.
TXT_CONTROLLER = "Console"
# The plate of the 9 V factory; ours stands on a larger tray.
CAD_BASE_PLATE = "FactoryBasePlate"
PLATE_LINKS = "ModulePhysicalLinks"
# Parts of the 9 V CAD that our 24 V factory does not have. The router of the 9 V factory stood at
# x[-208,-151] y[185,203] z[88,145] (factory frame, mm), right of the rack; ours is drawn as ROUTER.
NOT_IN_24V = ("HBWRouter",)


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
        Vector((turntable[1][0], turntable[1][1], kit.lowest_point(unit)))
    ) @ Matrix.Rotation(-quarter_turns * math.pi / 2, 4, "Z")
    kit.remove_tree(unit)

    known = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(camera_station))
    imported = [obj for obj in bpy.data.objects if obj not in known]
    station = next(obj for obj in imported if obj.name == "camera_station")
    station.parent = None
    station.matrix_world = stands_at
    bpy.context.view_layer.update()
    ssc = kit.group("SSC", factory, FROM_CAD, tuple(stands_at.translation / MM))
    from_cad.adopt(station, ssc)
    # The importer wraps a file in a root node of its own when the file has several; nothing may be left of it.
    for obj in imported:
        if obj.parent is None and obj is not station:
            bpy.data.objects.remove(obj)


# What each material of the CAD is, by its name in the file without Blender's ".001" suffixes. The CAD
# colours are flat codes (one per kind of part), so the kind is read off the colour and off the parts that
# use it (isolation renders of every material, 2026-12-18): see the comment of each entry.
CAD_MATERIALS: dict[str, str] = {
    "mat_1": "ft_black",  # #3f3f3f: building blocks, base plates, rack
    "mat_19": "ft_black",  # #000000: mini switches, crane arm
    "mat_28": "ft_black",
    "mat_2": "ft_red",  # #fe0000: building blocks; same red as the parts drawn from photos
    "mat_12": "ft_red",  # #bf0000: housing of the encoder motors, red in our factory too
    "mat_13": "aluminium_profile",  # #999999: slotted aluminium profiles of the feeder and crane arms
    "mat_4": "ft_dark_grey",  # #666666: small grey parts: valve bodies, cylinder caps, colour sensors
    "mat_3": "steel",  # #cccccc: piston rods, valve internals (mostly hidden)
    "mat_5": "steel",  # #bfbfbf: axle ends, clamps
    "mat_0": "steel",  # #cad1ee: axles and metal hubs
    "mat_10": "steel",
    "mat_15": "aluminium_profile",  # #808080: the long slotted profiles of the VGR and HBW cranes
    "mat_20": "steel",  # #00fefe: couplings of the worm gears
    "mat_30": "steel",
    "mat_39": "steel",  # #a49e96: the guide rods of the warehouse crane
    "mat_7": "ft_white",  # #fefefe: lenses, white plastic, sign plates
    "mat_21": "print_white",  # #eefdfe: lettering field of the signs
    "mat_27": "ft_yellow",  # #feed19: photo transistors
    "mat_23": "ft_yellow",
    "mat_25": "clear_plastic",  # #fdddc1: barrels of the pneumatic cylinders, clear in the photos
    "mat_9": "compressor",  # light blue in the CAD; our compressors are dark blue (photo_05)
    "mat_8": "compressor",
    "mat_36": "ft_blue",  # #0000fe: valve coils
    "mat_26": "ft_blue",
    "mat_14": "ft_green",  # #329932: connectors of the encoder motors
    "mat_11": "ft_green",
    "mat_38": "wire_orange",  # cables
    "mat_6": "wire_orange",
    "mat_37": "led_off",  # magenta flag colour of tiny lamp parts
    "mat_29": "brass",
    "mat_31": "ft_grey",
    "mat_40": "router_white",
    "mat_41": "router_white",
    "mat_42": "router_white",
}
# (part of an object name, CAD material) -> colour, where the part says more than the CAD colour.
BY_PART: tuple[tuple[str, str, str], ...] = (
    # The barrels of the pneumatic cylinders are white in the CAD but clear tubes in our factory; the red
    # piston shows through (photos 03, 05). The rods are black.
    ("CompressorCircuit", "mat_7", "clear_plastic"),
    ("Piston", "mat_4", "ft_black"),
    # The MPO pusher: its barrel sits in the turntable mesh, its return spring is coded like a profile.
    ("FeederRotor", "mat_7", "clear_plastic"),
    ("FeederPiston", "mat_13", "steel"),
    # 24 V encoder and mini motors are black cylinders in red housings (photos 02 and 04), not grey.
    ("Motor", "mat_13", "ft_black"),
    ("Motor", "mat_4", "ft_black"),
    ("Gearbox", "mat_4", "ft_black"),
    ("GearBox", "mat_4", "ft_black"),
    ("Gearbox", "mat_13", "ft_black"),
    ("GearBox", "mat_13", "ft_black"),
    # The white LEDs of the light barriers are lit in every photo.
    ("LightBarriersLED", "mat_7", "led_white"),
    ("LightBarriersLED", "mat_13", "ft_dark_grey"),
    # Lamps of the camera station: green lamp of the traffic light and red "online" lamp lit (photos 01, 02, 04).
    ("MPOLEDGreen", "mat_11", "led_green"),
    ("MPOLEDGreen", "mat_7", "led_green"),
    ("MPOLEDRedFront", "mat_2", "led_red"),
    ("MPOLEDRedFront", "mat_7", "led_red"),
    ("MPOLED", "mat_7", "clear_plastic"),
    ("MPOLED", "mat_13", "ft_dark_grey"),
    ("MPOLEDOrange", "mat_38", "ft_yellow"),
    # The camera of the camera station is black (photos 01, 04); from_cad.py left the CAD's grey on it.
    ("MPOCameraRotor", "mat_4", "ft_black"),
    ("MPOCameraRotor", "mat_13", "ft_black"),
    # Station signs: white plate in a yellow frame with black text (photos 01, 03, 04).
    ("Sign", "mat_2", "ft_yellow"),
    ("Sign", "mat_7", "print_white"),
    ("Sign", "mat_1", "print_black"),
    # The environment sensor housing is a muted mid green (photo_03, front of the warehouse: #406929 in shade).
    ("EnvironmentalSensor", "mat_11", "sensor_green"),
)
# Share of light that passes through; the barrels of the cylinders show the piston inside (photo_05).
TRANSPARENT = {"clear_plastic": 0.95}


def _cad_name(made: bpy.types.Material) -> str:
    return made.name.split(".")[0]


def _station_meshes(factory: bpy.types.Object) -> list[bpy.types.Object]:
    tops = [node for node in factory.children if node.name in (*STATIONS, "SSC", "ENV", "PLATE_LINKS")]
    return [obj for top in tops for obj in (top, *top.children_recursive) if obj.type == "MESH"]


def _colour(name: str) -> bpy.types.Material:
    made = kit.material(name)
    if name in TRANSPARENT and made.get("transmission_set") is None:
        shader = made.node_tree.nodes["Principled BSDF"]
        # Transmission and IOR are what the glTF exporter writes as KHR_materials_transmission/ior.
        shader.inputs["Transmission Weight"].default_value = TRANSPARENT[name]
        # A barrel is a thin tube: with the IOR of acrylic (1.49) the solid tube of the CAD bends the view of
        # the piston into a dark smear; close to 1 it reads like the thin wall of the photos (photo 05).
        shader.inputs["IOR"].default_value = 1.1
        made["transmission_set"] = True
    return made


def fix_materials(factory: bpy.types.Object) -> None:
    """Put every CAD material onto a colour of kit.PALETTE, so the CAD red is the red of the drawn parts."""
    unknown: set[str] = set()
    for obj in _station_meshes(factory):
        for slot in obj.material_slots:
            if slot.material is None:
                continue
            cad = _cad_name(slot.material)
            # camera_station.glb already carries palette names; imported after a palette material exists,
            # its copy is named NAME.001 and must fold back onto the one material of that name.
            if cad in kit.PALETTE:
                if slot.material.name != cad:
                    slot.material = _colour(cad)
                continue
            target = next(
                (colour for part, material, colour in BY_PART if part in obj.name and material == cad),
                CAD_MATERIALS.get(cad),
            )
            if target is None:
                unknown.add(cad)
                continue
            slot.material = _colour(target)
    if unknown:
        raise RuntimeError(f"CAD materials without a colour: {sorted(unknown)}")
    for made in [made for made in bpy.data.materials if made.users == 0]:
        bpy.data.materials.remove(made)


def remove_9v_only() -> None:
    for name in NOT_IN_24V:
        kit.remove_tree(bpy.data.objects[name])


# An island of faces, as the corners of its box in the factory frame (mm) and the CAD materials it uses.
Island = tuple[Vector, Vector, set[str]]


def _is_sld_ejector_rod(low: Vector, high: Vector, materials: set[str]) -> bool:
    # Rod, clevis and push plate start in front of x = 420; the rear cap of the rod guide starts at x = 427.
    return low.x < 420.0


def _is_pusher_rod(low: Vector, high: Vector, materials: set[str]) -> bool:
    # Rod and push plate start below y = 205; the rear holder starts at y = 217. The return spring
    # (mat_13) stays with the holder: it has to compress, which no rigid part can do.
    return low.y < 205.0 and "mat_13" not in materials


def _is_oven_door_rod(low: Vector, high: Vector, materials: set[str]) -> bool:
    # Only the rod tips stand out of the two vertical cylinders (above their caps at z = 131); the flat
    # top of each cap is a 15 mm wide island at z = 131 and stays.
    return low.z > 128.9 and high.x - low.x < 10.0


# CAD node -> (which islands move, a point of the cylinder axis at the front end of the barrel, factory frame mm).
# Measured on the CAD: SLD barrels end at x = 395 (axis z = 123.1, as the CAD node origins); the MPO pusher barrel
# ends at y = 184 (axis x = 243, z = 143.1); the oven door cylinders stand at x = -6 and 99, caps at z = 131.
RODS: dict[str, tuple[Callable[[Vector, Vector, set[str]], bool], tuple[float, float, float], str]] = {
    "SLDPistonWhite": (_is_sld_ejector_rod, (395.0, -156.0, 123.1), "SLDPistonWhiteRod"),
    "SLDPistonRed": (_is_sld_ejector_rod, (395.0, -216.0, 123.1), "SLDPistonRedRod"),
    "SLDPistonBlue": (_is_sld_ejector_rod, (395.0, -276.0, 123.1), "SLDPistonBlueRod"),
    "FeederPiston": (_is_pusher_rod, (243.0, 184.0, 143.1), "FeederPistonRod"),
    "MPOOvenDoorCompressorCircuit": (_is_oven_door_rod, (-6.0, 167.0, 131.0), "MPOOvenDoorRod"),
}


def _islands(obj: bpy.types.Object, to_factory: Matrix) -> list[tuple[list[int], Island]]:
    """Face indices and box of every connected patch of the mesh."""
    built = bmesh.new()
    built.from_mesh(obj.data)
    built.faces.ensure_lookup_table()
    names = [slot.material.name.split(".")[0] if slot.material else "" for slot in obj.material_slots]
    seen: set[int] = set()
    found = []
    for first in built.faces:
        if first.index in seen:
            continue
        seen.add(first.index)
        stack, faces = [first], []
        while stack:
            face = stack.pop()
            faces.append(face)
            for edge in face.edges:
                for other in edge.link_faces:
                    if other.index not in seen:
                        seen.add(other.index)
                        stack.append(other)
        points = [to_factory @ vertex.co / MM for face in faces for vertex in face.verts]
        low = Vector(tuple(min(point[axis] for point in points) for axis in range(3)))
        high = Vector(tuple(max(point[axis] for point in points) for axis in range(3)))
        materials = {names[face.material_index] for face in faces if face.material_index < len(names)}
        found.append(([face.index for face in faces], (low, high, materials)))
    built.free()
    return found


def _keep_faces(mesh: bpy.types.Mesh, keep: set[int]) -> None:
    built = bmesh.new()
    built.from_mesh(mesh)
    built.faces.ensure_lookup_table()
    bmesh.ops.delete(built, geom=[face for face in built.faces if face.index not in keep], context="FACES")
    built.to_mesh(mesh)
    built.free()


def split_rods(factory: bpy.types.Object) -> None:
    """Cut the moving rod of each cylinder out of the mesh it is fused with, so that a joint can move it.

    The rod becomes a sibling of the CAD node, named in RODS, with its origin on the cylinder axis at the
    front end of the barrel and the axes of the CAD node.
    """
    to_factory_of_world = factory.matrix_world.inverted()
    for name, (moves, axis_point, rod_name) in RODS.items():
        obj = bpy.data.objects[name]
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        to_factory = to_factory_of_world @ obj.matrix_world
        moving: set[int] = set()
        for faces, (low, high, materials) in _islands(obj, to_factory):
            if moves(low, high, materials):
                moving.update(faces)
        if not moving or len(moving) == len(obj.data.polygons):
            raise RuntimeError(f"{name}: no rod to cut out ({len(moving)} of {len(obj.data.polygons)} faces)")
        rod_mesh = obj.data.copy()
        rod_mesh.name = rod_name
        _keep_faces(rod_mesh, moving)
        _keep_faces(obj.data, set(range(len(obj.data.polygons))) - moving)
        origin = obj.matrix_world.inverted() @ (factory.matrix_world @ (Vector(axis_point) * MM))
        rod_mesh.transform(Matrix.Translation(-origin))
        rod = bpy.data.objects.new(rod_name, rod_mesh)
        bpy.context.scene.collection.objects.link(rod)
        rod.parent = obj.parent
        rod.matrix_world = obj.matrix_world @ Matrix.Translation(origin)
    bpy.context.view_layer.update()


def build(factory: bpy.types.Object, source: Path, camera_station: Path) -> None:
    """Bring the CAD in and hang its stations below factory. The scene must hold nothing but factory."""
    known = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(source))
    bpy.context.view_layer.update()
    cad_root = next(obj for obj in bpy.data.objects if obj not in known and obj.parent is None)

    for name in STATIONS:
        station = bpy.data.objects[name]
        from_cad.adopt(station, factory)
        station["source"] = FROM_CAD

    place_camera_station(factory, camera_station)

    pole = bpy.data.objects[SENSOR_POLE]
    env = kit.group("ENV", factory, FROM_CAD, tuple(pole.matrix_world.translation / MM))
    from_cad.adopt(pole, env)

    links = kit.group("PLATE_LINKS", factory, FROM_CAD)
    from_cad.adopt(bpy.data.objects[PLATE_LINKS], links)

    bpy.data.objects.remove(bpy.data.objects[TXT_CONTROLLER])
    bpy.data.objects.remove(bpy.data.objects[CAD_BASE_PLATE])
    left_over = [obj.name for obj in cad_root.children]
    if left_over:
        raise RuntimeError(f"nodes of the CAD that no station took: {left_over}")
    bpy.data.objects.remove(cad_root)
    remove_9v_only()
    split_rods(factory)
    fix_materials(factory)
