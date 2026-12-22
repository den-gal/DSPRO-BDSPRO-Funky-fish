"""MPO: the multi-processing station with oven, vacuum crane, turntable, saw and conveyor."""

import bmesh
import bpy
from mathutils import Matrix, Vector

from kit import MM
from stations import camera_station
from stations.cad import SPRING, Cad, Part

# Rod and push plate of the ejector on the turntable; the return spring and the rear holder stay (a rigid part
# cannot compress). Front end of the barrel, mm.
PUSHER, PUSHER_ROD, PUSHER_AT = "FeederPiston", "FeederPistonRod", (243.0, 184.0, 143.1)
# The two cylinders that lift the oven door. The CAD draws each with its rod as one body; the tips of the rods
# stand out of the caps, which end at z = 131.
DOOR, DOOR_ROD, DOOR_AT = "MPOOvenDoorCompressorCircuit", "MPOOvenDoorRod", (-6.0, 167.0, 131.0)
DOOR_CYLINDERS_X = (-6.0, 99.0)
ROD_WIDTH = 10.0


def _node_of(part: Part) -> str | None:
    if part.node == PUSHER and part.low.y < 205.0 and not part.article.startswith(SPRING):
        return PUSHER_ROD
    return part.node


def _cut_door_rods(factory: bpy.types.Object) -> None:
    """The tips of the door rods into a node of their own, so that they rise with the door."""
    door = bpy.data.objects[DOOR]
    to_factory = factory.matrix_world.inverted() @ door.matrix_world
    from_factory = to_factory.inverted()
    origin = from_factory @ (Vector(DOOR_AT) * MM)
    up = (from_factory.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()

    def is_tip(face: bmesh.types.BMFace) -> bool:
        points = [to_factory @ vertex.co / MM for vertex in face.verts]
        return min(point.z for point in points) > DOOR_AT[2] - 0.01 and any(
            all(abs(point.x - x) < ROD_WIDTH / 2 for point in points) for x in DOOR_CYLINDERS_X
        )

    meshes = []
    for keep_tips in (True, False):
        built = bmesh.new()
        built.from_mesh(door.data)
        bmesh.ops.bisect_plane(built, geom=[*built.verts, *built.edges, *built.faces], plane_co=origin, plane_no=up)
        gone = [face for face in built.faces if is_tip(face) != keep_tips]
        if len(gone) in (0, len(built.faces)):
            raise RuntimeError(f"{DOOR}: no rod tips above z = {DOOR_AT[2]}")
        bmesh.ops.delete(built, geom=gone, context="FACES")
        mesh = door.data.copy()
        built.to_mesh(mesh)
        built.free()
        meshes.append(mesh)
    tips, rest = meshes
    tips.transform(Matrix.Translation(-origin))
    door.data = rest
    rod = bpy.data.objects.new(DOOR_ROD, tips)
    bpy.context.scene.collection.objects.link(rod)
    rod.parent = door.parent
    rod.matrix_world = door.matrix_world @ Matrix.Translation(origin)
    bpy.context.view_layer.update()


def build(factory: bpy.types.Object, cad: Cad) -> None:
    rods = {PUSHER_ROD: (cad.nodes[PUSHER]["parent"], PUSHER_AT)}
    # The camera station stands on the oven, but it is a part of its own.
    cad.station("MPO", factory, without=(camera_station.UNIT,), node_of=_node_of, new_nodes=rods)
    _cut_door_rods(factory)
