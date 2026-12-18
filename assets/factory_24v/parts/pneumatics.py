"""PNEUMATICS: the blue hoses between compressors, valves, cylinders and suction cups.

The 9 V CAD has the compressors, the 3/2-way solenoid valves (art. 77622),
the cylinders, the blue T-pieces and the suction cups, but no hose. This
module draws the hoses, plus the few T-pieces a route needs that the CAD
lacks. It never looks at CAD objects: every end point is a nipple position
measured once in the CAD (world frame of the factory, mm) and written here,
with the CAD node it belongs to.

Valve ports follow the 77622 drawing: the side nipple is the supply (P),
the nipple on top of the coil the output (A).

Which valve feeds which cylinder, and the exact path of every loop, are read
off the photos where visible and otherwise invented to look plausible; the
hose ends sit on the CAD nipples to about a millimetre.
"""

import math
from dataclasses import dataclass, field

import bpy
from mathutils import Vector

import kit
from kit import FROM_PHOTOS, Point

# fischertechnik hose is 4 x 1 mm (outer x wall).
HOSE_RADIUS = 2.0
# The hose slides this far over a nipple; it hides the seam at the tip.
OVER_NIPPLE = 3.0
# Straight run out of a nipple before the hose may bend: a stiff hose leaves along the nipple axis.
LEAD = 9.0
# Sampling of the centre line and how much it is relaxed (see centre_line).
SPACING = 2.0
SMOOTHING = 60

PLUS_X, MINUS_X = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)
PLUS_Y, MINUS_Y = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
UP = (0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Port:
    """The tip of a nipple and the way it points, out of its part."""

    tip: Point
    out: Point


@dataclass(frozen=True)
class Route:
    name: str
    start: Port
    end: Port
    via: tuple[Point, ...] = field(default_factory=tuple)


# ---- Ports measured in the CAD (node in the comment) ----

# SLD (sorting line): compressor at the back of the front plate, three valves, three ejectors.
SLD_COMPRESSOR = Port((428.8, -22.2, 90.1), MINUS_Y)  # SLDCompressor, outlet nipple
# Blue T-pieces of the CAD on red brackets: bar along X at Z ~100, black stub on the -X end up to Z 112.6.
SLD_T1_RIGHT = Port((422.2, -28.4, 100.0), PLUS_X)  # SLDCompressorCircuit, T-piece at Y -28
SLD_T1_TOP = Port((414.2, -28.4, 112.1), UP)
SLD_T1_STUB = Port((402.0, -28.4, 112.6), UP)
SLD_T2_RIGHT = Port((407.2, -88.4, 100.0), PLUS_X)  # SLDCompressorCircuit, T-piece at Y -88
SLD_T2_TOP = Port((399.2, -88.4, 112.1), UP)
SLD_T2_STUB = Port((387.5, -88.4, 112.6), UP)
SLD_VALVE_WHITE_P = Port((438.1, -46.9, 89.3), PLUS_X)  # SLDCompressorCircuitWhite, valve side nipple
SLD_VALVE_WHITE_A = Port((412.7, -47.0, 111.0), UP)  # same valve, top nipple
SLD_VALVE_RED_P = Port((453.1, -91.9, 89.3), PLUS_X)  # SLDCompressorCircuitRed
SLD_VALVE_RED_A = Port((427.7, -92.0, 111.0), UP)
SLD_VALVE_BLUE_P = Port((423.1, -106.9, 89.3), PLUS_X)  # SLDCompressorCircuitBlue
SLD_VALVE_BLUE_A = Port((397.7, -107.0, 111.0), UP)
# Black elbow beside the back end of each ejector cylinder, axis at Z 123.
SLD_EJECTOR_WHITE = Port((443.7, -139.0, 123.1), PLUS_X)  # SLDCompressorCircuitWhite, elbow
SLD_EJECTOR_RED = Port((443.7, -199.0, 123.1), PLUS_X)  # SLDCompressorCircuitRed, elbow
SLD_EJECTOR_BLUE = Port((443.7, -259.0, 123.1), PLUS_X)  # SLDCompressorCircuitBlue, elbow

# VGR (vacuum gripper robot): compressor and valve at the front right of the base, vacuum
# cylinder pair behind the tower, suction cup under the vertical slide at the end of the arm.
VGR_COMPRESSOR = Port((136.3, -125.3, 86.1), PLUS_Y)  # VGRCompressor, outlet nipple
VGR_VALVE_P = Port((111.3, -103.4, 81.6), MINUS_X)  # VGRCompressorCircuit, valve lying on its side
VGR_VALVE_A = Port((133.0, -78.0, 81.6), PLUS_Y)
VGR_DRIVE_CYLINDER = Port((113.7, 35.0, 83.1), PLUS_Y)  # VGRCompressorCircuit, back end of the left cylinder
VGR_VACUUM_CYLINDER = Port((128.7, 35.0, 83.1), PLUS_Y)  # VGRCompressorCircuit, back end of the right cylinder
VGR_SUCTION = Port((41.5, -312.5, 188.0), UP)  # VGRVaccum, top of the suction head

# MPO (multi-processing station).
MPO_COMPRESSOR = Port((-13.7, 339.7, 91.1), PLUS_Y)  # MPOCompressor, outlet nipple at the back
# Blue T-pieces of the CAD standing on a bracket, bar along Y at Z ~105, middle leg up to Z 117.
MPO_TA_BACK = Port((102.7, 234.6, 105.0), PLUS_Y)  # MPOCompressor, T-piece at X 103
MPO_TA_FRONT = Port((102.7, 218.6, 105.0), MINUS_Y)
MPO_TA_TOP = Port((102.7, 226.6, 117.1), UP)
MPO_TB_BACK = Port((111.7, 234.6, 105.0), PLUS_Y)  # MPOCompressor, T-piece at X 112
MPO_TB_FRONT = Port((111.7, 218.6, 105.0), MINUS_Y)
MPO_TB_TOP = Port((111.7, 226.6, 117.1), UP)
MPO_DOOR_VALVE_P = Port((138.1, 210.0, 89.4), PLUS_X)  # MPOOvenDoorCompressorCircuit, valve
MPO_DOOR_VALVE_A = Port((112.7, 210.1, 110.0), UP)
MPO_DOOR_CYLINDER_RIGHT = Port((98.7, 173.6, 81.0), PLUS_Y)  # MPOOvenDoorCompressorCircuit, foot of the right door cylinder
MPO_DOOR_CYLINDER_LEFT = Port((-6.3, 173.6, 81.0), PLUS_Y)  # same, left door cylinder
MPO_CRANE_VALVE1_P = Port((130.2, 253.0, 89.3), PLUS_Y)  # MPOCraneCompressorCircuit, valve at X 130
MPO_CRANE_VALVE1_A = Port((130.2, 227.6, 110.0), UP)
MPO_CRANE_VALVE2_P = Port((83.8, 243.1, 89.3), MINUS_X)  # MPOCraneCompressorCircuit, valve at X 106
MPO_CRANE_VALVE2_A = Port((109.2, 243.1, 110.0), UP)
MPO_DRIVE_CYLINDER = Port((7.9, 196.6, 83.1), MINUS_X)  # MPOCraneCompressorCircuit, back of the cylinder at Y 197
MPO_SECOND_CYLINDER = Port((7.9, 211.6, 83.1), MINUS_X)  # MPOCraneCompressorCircuit, back of the cylinder at Y 212
# Where the vacuum line leaves the cylinder pair is hidden in the photos; taken at the rod end of the second cylinder.
MPO_VACUUM_CYLINDER = Port((51.0, 211.6, 89.6), UP)  # MPOCraneCompressorCircuit, rod end of the cylinder at Y 212
MPO_SUCTION = Port((171.7, 136.7, 185.0), UP)  # MPOVacuumGripper, top of the suction head
MPO_FEEDER_VALVE_P = Port((316.7, 261.0, 89.3), MINUS_X)  # MPOFeederCompressorCircuit, black elbow on the side nipple
MPO_FEEDER_VALVE_A = Port((325.2, 287.6, 110.0), UP)
MPO_FEEDER_PISTON = Port((243.1, 232.5, 158.1), PLUS_Y)  # FeederPiston, back end of the pusher cylinder

# ---- T-pieces the CAD lacks (drawn here) ----
# (centre, bar axis); legs leave along the bar both ways and straight up.
MPO_DOOR_TEE = ((45.0, 186.0, 76.0), PLUS_X)
MPO_SUPPLY_TEE = ((150.0, 200.0, 76.0), PLUS_Y)
TEE_HALF = 8.0
TEE_LEG = 6.0


def tee_ports(centre: Point, bar: Point) -> tuple[Port, Port, Port]:
    """The three nipple tips of a T-piece: both ends of the bar, then the leg on top."""
    c, b = Vector(centre), Vector(bar)
    return (
        Port(tuple(c + TEE_HALF * b), tuple(b)),
        Port(tuple(c - TEE_HALF * b), tuple(-b)),
        Port(tuple(c + Vector((0.0, 0.0, TEE_LEG + 2.0))), UP),
    )


DOOR_TEE_A, DOOR_TEE_B, DOOR_TEE_TOP = tee_ports(*MPO_DOOR_TEE)
SUPPLY_TEE_A, SUPPLY_TEE_B, SUPPLY_TEE_TOP = tee_ports(*MPO_SUPPLY_TEE)

# ---- Routes. Via points are mm in the factory frame; the curve passes through them. ----

SLD_ROUTES = (
    # Photo 5: short hoses from the compressor over the T-pieces to the side nipples of the valves.
    Route("sld_compressor_t1", SLD_COMPRESSOR, SLD_T1_RIGHT, ((432.0, -40.0, 86.0), (440.0, -34.0, 96.0))),
    Route("sld_t1_valve_white", SLD_T1_TOP, SLD_VALVE_WHITE_P, ((418.0, -32.0, 128.0), (446.0, -38.0, 112.0), (454.0, -46.0, 92.0))),
    Route("sld_t1_t2", SLD_T1_STUB, SLD_T2_RIGHT, ((398.0, -40.0, 130.0), (402.0, -62.0, 124.0), (420.0, -76.0, 104.0))),
    Route("sld_t2_valve_red", SLD_T2_TOP, SLD_VALVE_RED_P, ((402.0, -78.0, 132.0), (440.0, -72.0, 124.0), (466.0, -80.0, 100.0), (464.0, -92.0, 86.0))),
    Route("sld_t2_valve_blue", SLD_T2_STUB, SLD_VALVE_BLUE_P, ((380.0, -96.0, 130.0), (392.0, -122.0, 104.0), (420.0, -122.0, 80.0), (438.0, -112.0, 84.0))),
    # Photo 5: from the valve tops the hoses curl over the plate and climb to the elbows of the ejectors.
    Route(
        "sld_valve_white_ejector",
        SLD_VALVE_WHITE_A,
        SLD_EJECTOR_WHITE,
        ((410.0, -58.0, 134.0), (400.0, -84.0, 124.0), (412.0, -126.0, 80.0), (440.0, -134.0, 76.0), (460.0, -132.0, 96.0), (458.0, -138.0, 118.0)),
    ),
    Route(
        "sld_valve_red_ejector",
        SLD_VALVE_RED_A,
        SLD_EJECTOR_RED,
        ((428.0, -104.0, 136.0), (430.0, -130.0, 108.0), (420.0, -160.0, 78.0), (436.0, -190.0, 76.0), (458.0, -194.0, 96.0), (458.0, -198.0, 118.0)),
    ),
    Route(
        "sld_valve_blue_ejector",
        SLD_VALVE_BLUE_A,
        SLD_EJECTOR_BLUE,
        ((392.0, -122.0, 132.0), (396.0, -150.0, 98.0), (412.0, -184.0, 76.0), (424.0, -232.0, 76.0), (446.0, -250.0, 82.0), (459.0, -254.0, 102.0), (458.0, -258.0, 120.0)),
    ),
)

VGR_ROUTES = (
    Route("vgr_compressor_valve", VGR_COMPRESSOR, VGR_VALVE_P, ((134.0, -106.0, 100.0), (112.0, -112.0, 96.0), (96.0, -108.0, 84.0))),
    Route("vgr_valve_drive", VGR_VALVE_A, VGR_DRIVE_CYLINDER, ((136.0, -58.0, 92.0), (102.0, -40.0, 100.0), (98.0, 20.0, 98.0), (104.0, 52.0, 92.0), (114.0, 52.0, 86.0))),
    # Photos 3 and 5: the vacuum hose climbs in a wide arc in front of the tower and runs along the arm
    # to the suction head; the slack lets the arm turn and reach.
    Route(
        "vgr_vacuum",
        VGR_VACUUM_CYLINDER,
        VGR_SUCTION,
        (
            (132.0, 60.0, 100.0),
            (160.0, 30.0, 140.0),
            (168.0, -80.0, 170.0),
            (150.0, -200.0, 170.0),
            (95.0, -230.0, 205.0),
            (70.0, -215.0, 260.0),
            (74.0, -175.0, 292.0),
            (76.0, -240.0, 296.0),
            (74.0, -290.0, 290.0),
            (62.0, -318.0, 262.0),
            (44.0, -314.0, 222.0),
        ),
    ),
)

MPO_ROUTES = (
    Route("mpo_compressor_ta", MPO_COMPRESSOR, MPO_TA_BACK, ((-10.0, 356.0, 100.0), (30.0, 352.0, 112.0), (96.0, 300.0, 118.0), (104.0, 252.0, 112.0))),
    Route("mpo_ta_tb", MPO_TA_TOP, MPO_TB_TOP, ((101.0, 224.0, 132.0), (107.0, 222.0, 140.0), (112.0, 225.0, 132.0))),
    Route("mpo_tb_valve1", MPO_TB_BACK, MPO_CRANE_VALVE1_P, ((114.0, 254.0, 112.0), (128.0, 274.0, 100.0), (132.0, 268.0, 90.0))),
    Route("mpo_tb_valve2", MPO_TB_FRONT, MPO_CRANE_VALVE2_P, ((110.0, 204.0, 112.0), (84.0, 214.0, 106.0), (70.0, 236.0, 92.0))),
    Route("mpo_ta_supply_tee", MPO_TA_FRONT, SUPPLY_TEE_B, ((100.0, 200.0, 112.0), (126.0, 178.0, 100.0), (150.0, 182.0, 84.0))),
    Route("mpo_tee_door_valve", SUPPLY_TEE_TOP, MPO_DOOR_VALVE_P, ((152.0, 196.0, 100.0), (154.0, 206.0, 96.0))),
    Route(
        "mpo_tee_feeder_valve",
        SUPPLY_TEE_A,
        MPO_FEEDER_VALVE_P,
        ((150.0, 226.0, 75.0), (182.0, 252.0, 74.0), (250.0, 318.0, 75.0), (290.0, 300.0, 76.0), (300.0, 266.0, 82.0)),
    ),
    Route("mpo_door_valve_tee", MPO_DOOR_VALVE_A, DOOR_TEE_TOP, ((114.0, 206.0, 132.0), (90.0, 194.0, 120.0), (52.0, 190.0, 100.0))),
    Route("mpo_door_tee_right", DOOR_TEE_A, MPO_DOOR_CYLINDER_RIGHT, ((76.0, 188.0, 78.0), (96.0, 186.0, 80.0))),
    Route("mpo_door_tee_left", DOOR_TEE_B, MPO_DOOR_CYLINDER_LEFT, ((14.0, 188.0, 78.0), (-4.0, 186.0, 80.0))),
    Route("mpo_valve1_drive", MPO_CRANE_VALVE1_A, MPO_DRIVE_CYLINDER, ((132.0, 222.0, 128.0), (100.0, 190.0, 124.0), (40.0, 180.0, 104.0), (-6.0, 184.0, 90.0), (-10.0, 196.0, 84.0))),
    Route("mpo_valve2_second_cylinder", MPO_CRANE_VALVE2_A, MPO_SECOND_CYLINDER, ((108.0, 248.0, 130.0), (60.0, 250.0, 120.0), (-4.0, 232.0, 96.0), (-10.0, 212.0, 86.0))),
    # Photos 1, 2 and 3: the vacuum hose goes up behind the oven and hangs in large loops above
    # the crane before it drops onto the suction head.
    Route(
        "mpo_vacuum",
        MPO_VACUUM_CYLINDER,
        MPO_SUCTION,
        (
            (54.0, 222.0, 112.0),
            (40.0, 262.0, 124.0),
            (60.0, 300.0, 140.0),
            (175.0, 290.0, 175.0),
            (190.0, 240.0, 250.0),
            (200.0, 175.0, 312.0),
            (210.0, 120.0, 300.0),
            (190.0, 108.0, 268.0),
            (176.0, 132.0, 240.0),
            (172.0, 137.0, 212.0),
        ),
    ),
    Route(
        "mpo_feeder_piston",
        MPO_FEEDER_VALVE_A,
        MPO_FEEDER_PISTON,
        ((326.0, 290.0, 140.0), (300.0, 284.0, 188.0), (262.0, 262.0, 196.0), (244.0, 252.0, 176.0)),
    ),
)

ROUTES = SLD_ROUTES + VGR_ROUTES + MPO_ROUTES


def path_of(route: Route) -> list[Point]:
    """Points of the hose centre line: over the start nipple, straight out, the via points, and back on the end nipple."""
    start_tip, start_out = Vector(route.start.tip), Vector(route.start.out)
    end_tip, end_out = Vector(route.end.tip), Vector(route.end.out)
    return [
        tuple(start_tip - OVER_NIPPLE * start_out),
        tuple(start_tip + LEAD * start_out),
        *route.via,
        tuple(end_tip + LEAD * end_out),
        tuple(end_tip - OVER_NIPPLE * end_out),
    ]


def _resample(points: list[Vector], spacing: float) -> list[Vector]:
    """The same polyline with its points evenly spaced along its length."""
    lengths = [0.0]
    for before, after in zip(points, points[1:]):
        lengths.append(lengths[-1] + (after - before).length)
    count = max(2, round(lengths[-1] / spacing) + 1)
    out, span = [], 0
    for index in range(count):
        at = lengths[-1] * index / (count - 1)
        while span < len(points) - 2 and lengths[span + 1] < at:
            span += 1
        piece = lengths[span + 1] - lengths[span]
        out.append(points[span].lerp(points[span + 1], 0.0 if piece == 0.0 else (at - lengths[span]) / piece))
    return out


def centre_line(route: Route) -> list[Vector]:
    """The hose centre line, evenly sampled and relaxed like a stiff hose.

    A Catmull-Rom curve through hand-placed points kinks where the points are
    unevenly spaced. Relaxing the sampled curve (each point moves halfway to
    the mean of its neighbours, SMOOTHING times) spreads every bend over about
    SPACING * sqrt(SMOOTHING) mm, which keeps the bend radius near the 15 mm a
    4 x 1 hose takes. The run over each nipple and the straight lead stay fixed.
    """
    curve, _ = kit._spline(path_of(route), SPACING)
    line = _resample(curve, SPACING)
    fixed = math.ceil((OVER_NIPPLE + LEAD) / SPACING)
    for _ in range(SMOOTHING):
        line = line[:fixed] + [
            0.5 * line[index] + 0.25 * (line[index - 1] + line[index + 1]) for index in range(fixed, len(line) - fixed)
        ] + line[len(line) - fixed :]
    return line


def draw_tee(name: str, parent: bpy.types.Object, centre: Point, bar: Point) -> None:
    c, b = Vector(centre), Vector(bar)
    kit.cylinder(name + "_bar", parent, tuple(c - TEE_HALF * b), tuple(c + TEE_HALF * b), 2.2, "ft_blue", segments=12)
    kit.cylinder(name + "_leg", parent, tuple(c), tuple(c + Vector((0.0, 0.0, TEE_LEG + 2.0))), 2.0, "ft_blue", segments=12)


def build(factory: bpy.types.Object) -> None:
    pneumatics = kit.group(
        "PNEUMATICS",
        factory,
        FROM_PHOTOS + "; hose ends on nipples measured in the 9 V CAD; hose 4 x 1 mm (data sheet); routes are examples, not a piping plan",
    )
    for station, routes in (("SLD", SLD_ROUTES), ("VGR", VGR_ROUTES), ("MPO", MPO_ROUTES)):
        hoses = kit.group(f"HOSES_{station}", pneumatics, FROM_PHOTOS)
        for route in routes:
            kit.tube(f"hose_{route.name}", hoses, [tuple(point) for point in centre_line(route)], HOSE_RADIUS, "hose_blue", step=SPACING)
    tees = kit.group("TEE_PIECES", pneumatics, "T-pieces the CAD lacks; shape of the fischertechnik blue T-piece, size estimated")
    draw_tee("tee_mpo_door", tees, *MPO_DOOR_TEE)
    draw_tee("tee_mpo_supply", tees, *MPO_SUPPLY_TEE)
