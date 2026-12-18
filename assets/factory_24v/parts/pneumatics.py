"""PNEUMATICS: the blue hoses between compressors, valves, cylinders and suction cups.

The 9 V CAD has the compressors, the 3/2-way solenoid valves (art. 77622),
the cylinders, the blue T-pieces and the suction cups, but no hose. This
module draws the hoses, plus the three T-pieces the MPO routes need that the
CAD lacks. It never looks at CAD objects: every end point is a nipple
position measured once in the CAD (frame of the factory, mm) and written
here, with the CAD node it belongs to.

Valve ports follow photo 5: the hoses on the nipples on top of the valves
loop up and over to the compressor side (supply), the hoses on the side
nipples run down to the plate and on to the cylinders (output).

Which valve feeds which cylinder, and the exact path of every loop, are read
off the photos where visible and otherwise chosen to look plausible and to
keep clear of the stations (checked with a distance test against the CAD
meshes, see docs/factory_model/parts/pneumatics.md).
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
SMOOTHING = 120

PLUS_X, MINUS_X = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)
PLUS_Y, MINUS_Y = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
UP = (0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Port:
    """The tip of a nipple, the way it points out of its part, and how far the hose runs straight from it."""

    tip: Point
    out: Point
    lead: float = LEAD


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
SLD_VALVE_WHITE_TOP = Port((412.7, -47.0, 111.0), UP)  # SLDCompressorCircuitWhite, valve top nipple
SLD_VALVE_WHITE_SIDE = Port((438.1, -46.9, 89.3), PLUS_X)  # same valve, side nipple
SLD_VALVE_RED_TOP = Port((427.7, -92.0, 111.0), UP)  # SLDCompressorCircuitRed
SLD_VALVE_RED_SIDE = Port((453.1, -91.9, 89.3), PLUS_X)
SLD_VALVE_BLUE_TOP = Port((397.7, -107.0, 111.0), UP)  # SLDCompressorCircuitBlue
SLD_VALVE_BLUE_SIDE = Port((423.1, -106.9, 89.3), PLUS_X)
# Black elbow beside the back end of each ejector cylinder, axis at Z 123.
SLD_EJECTOR_WHITE = Port((443.7, -139.0, 123.1), PLUS_X)  # SLDCompressorCircuitWhite, elbow
SLD_EJECTOR_RED = Port((443.7, -199.0, 123.1), PLUS_X)  # SLDCompressorCircuitRed, elbow
SLD_EJECTOR_BLUE = Port((443.7, -259.0, 123.1), PLUS_X)  # SLDCompressorCircuitBlue, elbow

# VGR (vacuum gripper robot): compressor and valve at the front right of the base, cylinder
# pair behind the tower, suction cup under the vertical slide at the end of the arm.
VGR_COMPRESSOR = Port((136.3, -125.3, 86.1), PLUS_Y)  # VGRCompressor, outlet nipple
VGR_VALVE_SIDE = Port((111.3, -103.4, 81.6), MINUS_X)  # VGRCompressorCircuit, valve lying on its side
VGR_VALVE_END = Port((133.0, -78.0, 81.6), PLUS_Y)
# The back ends of the cylinders sit in a holder block; the hoses leave it upwards.
VGR_DRIVE_CYLINDER = Port((113.7, 28.0, 90.5), UP)  # VGRCompressorCircuit, back end of the left cylinder
VGR_VACUUM_CYLINDER = Port((128.7, 28.0, 90.5), UP)  # VGRCompressorCircuit, back end of the right cylinder
# Photo 3: the hose runs straight down the middle of the slide to the cup; the lead is that run.
VGR_SUCTION = Port((41.5, -312.5, 188.0), UP, lead=104.0)  # VGRVaccum, top of the suction cup; VGRVerticalCrane top at Z 283

# MPO (multi-processing station).
MPO_COMPRESSOR = Port((-13.7, 339.7, 91.1), PLUS_Y)  # MPOCompressor, outlet nipple at the back
# Blue T-pieces of the CAD standing on a bracket, bar along Y at Z ~105, middle leg up to Z 117.
MPO_TA_BACK = Port((102.7, 234.6, 105.0), PLUS_Y)  # MPOCompressor, T-piece at X 103
MPO_TA_FRONT = Port((102.7, 218.6, 105.0), MINUS_Y)
MPO_TA_TOP = Port((102.7, 226.6, 117.1), UP)
MPO_TB_BACK = Port((111.7, 234.6, 105.0), PLUS_Y)  # MPOCompressor, T-piece at X 112
MPO_TB_FRONT = Port((111.7, 218.6, 105.0), MINUS_Y)
MPO_TB_TOP = Port((111.7, 226.6, 117.1), UP)
# The oven wall stands 12 mm beyond this nipple; the hose has to turn at once.
MPO_DOOR_VALVE_SIDE = Port((138.1, 210.0, 89.4), PLUS_X, lead=5.0)  # MPOOvenDoorCompressorCircuit, valve
MPO_DOOR_VALVE_TOP = Port((112.7, 210.1, 110.0), UP)
MPO_DOOR_CYLINDER_RIGHT = Port((98.7, 173.6, 81.0), PLUS_Y)  # MPOOvenDoorCompressorCircuit, foot of the right door cylinder
MPO_DOOR_CYLINDER_LEFT = Port((-6.3, 173.6, 81.0), PLUS_Y)  # same, left door cylinder
MPO_CRANE_VALVE1_SIDE = Port((130.2, 253.0, 89.3), PLUS_Y)  # MPOCraneCompressorCircuit, valve at X 130
MPO_CRANE_VALVE1_TOP = Port((130.2, 227.6, 110.0), UP)
MPO_CRANE_VALVE2_SIDE = Port((83.8, 243.1, 89.3), MINUS_X)  # MPOCraneCompressorCircuit, valve at X 106
MPO_CRANE_VALVE2_TOP = Port((109.2, 243.1, 110.0), UP)
# The back ends of the crane cylinders sit in a holder; the hoses leave it upwards.
MPO_DRIVE_CYLINDER = Port((12.0, 196.6, 89.6), UP)  # MPOCraneCompressorCircuit, back of the cylinder at Y 197
MPO_SECOND_CYLINDER = Port((12.0, 211.6, 89.6), UP)  # MPOCraneCompressorCircuit, back of the cylinder at Y 212
# Where the vacuum line leaves the cylinder pair is hidden in the photos; taken at the rod end of the second cylinder.
MPO_VACUUM_CYLINDER = Port((51.0, 211.6, 89.6), UP)  # MPOCraneCompressorCircuit, rod end of the cylinder at Y 212
# As at the VGR the hose runs straight down the slide to the cup.
MPO_SUCTION = Port((171.7, 136.7, 185.0), UP, lead=108.0)  # MPOVacuumGripper, top of the cup; MPOVerticalCrane top at Z 280
MPO_FEEDER_VALVE_SIDE = Port((316.7, 261.0, 89.3), MINUS_X)  # MPOFeederCompressorCircuit, black elbow on the side nipple
MPO_FEEDER_VALVE_TOP = Port((325.2, 287.6, 110.0), UP)
MPO_FEEDER_PISTON = Port((243.1, 232.5, 158.1), PLUS_Y)  # FeederPiston, back end of the pusher cylinder

# ---- T-pieces the CAD lacks (drawn here) ----
# (centre, bar axis); legs leave along the bar both ways and straight up. Placed where the
# distance test found free space.
# The door T-piece hangs on its hoses above the crane cylinders, the only free space there.
MPO_DOOR_TEE = ((40.0, 186.0, 100.0), PLUS_X)
MPO_SUPPLY_TEE = ((60.0, 335.0, 90.0), PLUS_X)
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


DOOR_TEE_RIGHT, DOOR_TEE_LEFT, DOOR_TEE_TOP = tee_ports(*MPO_DOOR_TEE)
SUPPLY_TEE_RIGHT, SUPPLY_TEE_LEFT, SUPPLY_TEE_TOP = tee_ports(*MPO_SUPPLY_TEE)

# ---- Routes. Via points are mm in the factory frame; the relaxed curve passes near them. ----

SLD_ROUTES = (
    # Photo 5: the supply hoses stand in loops above the valves.
    Route(
        "sld_compressor_t1",
        SLD_COMPRESSOR,
        SLD_T1_RIGHT,
        ((440.0, -44.0, 100.0), (456.0, -40.0, 130.0), (450.0, -18.0, 146.0), (436.0, -18.0, 128.0)),
    ),
    Route("sld_t1_valve_white", SLD_T1_TOP, SLD_VALVE_WHITE_TOP, ((418.0, -22.0, 150.0), (436.0, -36.0, 160.0), (424.0, -56.0, 146.0))),
    Route("sld_t1_t2", SLD_T1_STUB, SLD_T2_RIGHT, ((396.0, -40.0, 142.0), (398.0, -66.0, 138.0), (420.0, -78.0, 120.0), (420.0, -86.0, 104.0))),
    Route("sld_t2_valve_red", SLD_T2_TOP, SLD_VALVE_RED_TOP, ((404.0, -76.0, 148.0), (424.0, -78.0, 156.0), (436.0, -90.0, 140.0))),
    Route("sld_t2_valve_blue", SLD_T2_STUB, SLD_VALVE_BLUE_TOP, ((378.0, -96.0, 145.0), (386.0, -118.0, 158.0), (402.0, -116.0, 140.0))),
    # Photo 5: the output hoses drop to the plate, run along it between the ejector posts and climb
    # to the elbows at the back of the ejectors.
    Route(
        "sld_valve_white_ejector",
        SLD_VALVE_WHITE_SIDE,
        SLD_EJECTOR_WHITE,
        ((454.0, -60.0, 80.0), (452.0, -100.0, 74.0), (450.0, -120.0, 74.0), (459.0, -130.0, 94.0), (461.0, -137.0, 114.0)),
    ),
    Route(
        "sld_valve_red_ejector",
        SLD_VALVE_RED_SIDE,
        SLD_EJECTOR_RED,
        ((463.0, -104.0, 84.0), (445.0, -122.0, 86.0), (429.0, -140.0, 76.0), (428.0, -182.0, 74.0), (445.0, -193.0, 78.0), (459.0, -195.0, 100.0), (461.0, -197.0, 115.0)),
    ),
    Route(
        "sld_valve_blue_ejector",
        SLD_VALVE_BLUE_SIDE,
        SLD_EJECTOR_BLUE,
        ((430.0, -116.0, 78.0), (405.0, -128.0, 75.0), (388.0, -148.0, 74.0), (387.0, -200.0, 74.0), (392.0, -236.0, 74.0), (425.0, -246.0, 74.0), (446.0, -251.0, 80.0), (459.0, -255.0, 100.0), (461.0, -257.0, 115.0)),
    ),
)

VGR_ROUTES = (
    Route("vgr_compressor_valve", VGR_COMPRESSOR, VGR_VALVE_SIDE, ((142.0, -104.0, 108.0), (118.0, -120.0, 112.0), (98.0, -112.0, 92.0))),
    Route("vgr_valve_cylinder", VGR_VALVE_END, VGR_DRIVE_CYLINDER, ((136.0, -58.0, 96.0), (110.0, -40.0, 110.0), (100.0, 0.0, 112.0), (108.0, 22.0, 112.0))),
    # Photo 3: from the cup the hose rises out of the slide, swings in a wide circle to the left
    # and down, and runs back under the arm past the tower to the cylinder pair.
    Route(
        "vgr_vacuum",
        VGR_VACUUM_CYLINDER,
        VGR_SUCTION,
        (
            (126.0, 10.0, 120.0),
            (106.0, -40.0, 128.0),
            (100.0, -100.0, 128.0),
            (104.0, -200.0, 134.0),
            (60.0, -245.0, 145.0),
            (15.0, -280.0, 160.0),
            (-25.0, -300.0, 185.0),
            (-38.0, -305.0, 235.0),
            (-20.0, -310.0, 290.0),
            (8.0, -312.0, 312.0),
            (28.0, -312.0, 309.0),
        ),
    ),
)

MPO_ROUTES = (
    # Supply: compressor at the back -> T-piece behind the oven -> the CAD T-pieces -> the valves.
    Route("mpo_compressor_tee", MPO_COMPRESSOR, SUPPLY_TEE_LEFT, ((0.0, 356.0, 92.0), (30.0, 346.0, 91.0))),
    Route("mpo_tee_ta", SUPPLY_TEE_RIGHT, MPO_TA_BACK, ((100.0, 320.0, 98.0), (112.0, 298.0, 104.0), (106.0, 266.0, 112.0))),
    Route(
        "mpo_tee_feeder_valve",
        SUPPLY_TEE_TOP,
        MPO_FEEDER_VALVE_SIDE,
        ((70.0, 342.0, 106.0), (110.0, 342.0, 96.0), (200.0, 336.0, 92.0), (270.0, 328.0, 92.0), (283.0, 292.0, 100.0), (294.0, 268.0, 98.0)),
    ),
    Route("mpo_ta_tb", MPO_TA_TOP, MPO_TB_TOP, ((94.0, 224.0, 146.0), (107.0, 218.0, 162.0), (120.0, 224.0, 146.0))),
    Route("mpo_ta_door_valve", MPO_TA_FRONT, MPO_DOOR_VALVE_SIDE, ((104.0, 198.0, 108.0), (130.0, 197.0, 104.0), (145.0, 203.0, 94.0))),
    Route("mpo_tb_valve1", MPO_TB_FRONT, MPO_CRANE_VALVE1_SIDE, ((120.0, 198.0, 113.0), (142.0, 206.0, 111.0), (145.0, 238.0, 114.0), (138.0, 246.0, 118.0), (124.0, 262.0, 116.0), (128.0, 280.0, 104.0))),
    Route("mpo_tb_valve2", MPO_TB_BACK, MPO_CRANE_VALVE2_SIDE, ((114.0, 258.0, 110.0), (100.0, 262.0, 106.0), (82.0, 254.0, 96.0))),
    # Outputs, inside the oven base: below the oven tray, which fills Y 195-265 from Z 97 up.
    Route(
        "mpo_valve1_drive",
        MPO_CRANE_VALVE1_TOP,
        MPO_DRIVE_CYLINDER,
        ((128.0, 212.0, 128.0), (115.0, 196.0, 118.0), (90.0, 195.0, 104.0), (70.0, 194.0, 100.0), (40.0, 195.0, 102.0), (16.0, 196.0, 101.0)),
    ),
    Route(
        "mpo_valve2_second",
        MPO_CRANE_VALVE2_TOP,
        MPO_SECOND_CYLINDER,
        ((98.0, 236.0, 124.0), (92.0, 220.0, 116.0), (85.0, 204.0, 104.0), (50.0, 202.0, 102.0), (20.0, 205.0, 101.0)),
    ),
    Route("mpo_door_valve_tee", MPO_DOOR_VALVE_TOP, DOOR_TEE_TOP, ((106.0, 200.0, 126.0), (85.0, 190.0, 116.0), (55.0, 186.0, 114.0))),
    Route("mpo_door_tee_right", DOOR_TEE_RIGHT, MPO_DOOR_CYLINDER_RIGHT, ((72.0, 188.0, 100.0), (92.0, 188.0, 98.0), (98.0, 186.0, 94.0))),
    Route("mpo_door_tee_left", DOOR_TEE_LEFT, MPO_DOOR_CYLINDER_LEFT, ((12.0, 188.0, 98.0), (-2.0, 190.0, 90.0))),
    # Photos 1 and 2: the vacuum hose comes out of the oven, climbs behind it and hangs in a large
    # loop above the gripper crane before it drops through the slide onto the cup.
    Route(
        "mpo_vacuum",
        MPO_VACUUM_CYLINDER,
        MPO_SUCTION,
        (
            (40.0, 213.0, 102.0),
            (5.0, 216.0, 103.0),
            (-28.0, 232.0, 114.0),
            (-32.0, 260.0, 145.0),
            (-22.0, 305.0, 160.0),
            (10.0, 336.0, 180.0),
            (100.0, 338.0, 205.0),
            (185.0, 305.0, 235.0),
            (205.0, 240.0, 285.0),
            (210.0, 175.0, 325.0),
            (218.0, 128.0, 335.0),
            (190.0, 104.0, 322.0),
            (174.0, 122.0, 309.0),
        ),
    ),
    # Photo 1: the smaller loop over the feeder, from the valve to the back of the pusher on the turntable.
    Route(
        "mpo_feeder_piston",
        MPO_FEEDER_VALVE_TOP,
        MPO_FEEDER_PISTON,
        ((328.0, 292.0, 150.0), (318.0, 300.0, 200.0), (290.0, 294.0, 222.0), (264.0, 272.0, 214.0), (250.0, 256.0, 190.0)),
    ),
)

ROUTES = SLD_ROUTES + VGR_ROUTES + MPO_ROUTES


def path_of(route: Route) -> list[Point]:
    """Points of the hose centre line: over the start nipple, straight out, the via points, and back on the end nipple."""
    start_tip, start_out = Vector(route.start.tip), Vector(route.start.out)
    end_tip, end_out = Vector(route.end.tip), Vector(route.end.out)
    return [
        tuple(start_tip - OVER_NIPPLE * start_out),
        tuple(start_tip + route.start.lead * start_out),
        *route.via,
        tuple(end_tip + route.end.lead * end_out),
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
    4 x 1 hose takes. The run over each nipple and its straight lead stay fixed.
    """
    given = [Vector(point) for point in path_of(route)]
    curve, where = kit._spline(given, SPACING / 2)
    # The spline bows the first and last span towards the next via point; over a nipple and along
    # its lead the hose is straight, so those spans are put back on the straight line.
    last = len(given) - 1
    for index, at in enumerate(where):
        if at <= 1.0:
            curve[index] = given[0].lerp(given[1], at)
        elif at >= last - 1:
            curve[index] = given[last - 1].lerp(given[last], at - (last - 1))
    line = _resample(curve, SPACING)
    head = math.ceil((OVER_NIPPLE + route.start.lead) / SPACING)
    tail = math.ceil((OVER_NIPPLE + route.end.lead) / SPACING)
    for _ in range(SMOOTHING):
        line = line[:head] + [
            0.5 * line[index] + 0.25 * (line[index - 1] + line[index + 1]) for index in range(head, len(line) - tail)
        ] + line[len(line) - tail :]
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
