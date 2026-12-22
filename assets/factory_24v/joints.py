"""Joints of the stations, so that the model moves like the factory.

The model is the 3D side of the digital twin. Every axis of a station is an
empty ("joint") at a point of the axis; the CAD nodes that the axis moves
hang below it, and a joint that rides on another hangs below that one, as
the mechanics do (HBW: travel -> lift -> fork). The camera station brings
its joints "pan" and "tilt" (camera_station.py); they are
listed here too, so that one table has every axis.

Values are those of the PLC of the 24 V factory where it has the axis
(fischertechnik/plc_training_factory_24v, Main.scl, gtyp_HBW and gtyp_VGR):
mm from the reference switch and degrees from the reference position, with
the counts converted as below. Elsewhere zero is said per joint.

Convention, the same as for pan and tilt of the camera station:

- A joint node has the extras joint_kind (prismatic, revolute or
  continuous), joint_axis_gltf (the axis in the node's own frame, glTF axes,
  Y up), unit (mm or deg), rest (the value of the exported pose), range
  [low, high] (not for continuous joints), range_source and note.
- For a value v, a viewer moves the node from its exported transform by
  (v - rest) along joint_axis_gltf (prismatic, mm) or turns it by (v - rest)
  degrees about joint_axis_gltf through the node origin (revolute,
  continuous), in the frame of the node itself. The joints made here have
  the axes of the whole model, but for the few with "turned".

The model is exported in the pose DEFAULT_POSE, not in the pose of the CAD:
apply() moves every joint there. Lengths of origins are mm in the frame of
the factory (X to the sorting line, Y to the back, Z up), as in kit.py.

This module cuts no mesh: stations/cylinders.py has taken rod and barrel of
each cylinder apart before apply() runs.
"""

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

import kit
from kit import MM

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory_io.camera.ptu_position import (
    NAMED_POSITIONS,
    PAN_MAX_DEG,
    PAN_MIN_DEG,
    TILT_MAX_DEG,
    TILT_MIN_DEG,
    PtuPosition,
    real_angles,
)

MANUAL = "manual"
PLC = "PLC of the 24 V factory"
CAD_GEOMETRY = "CAD geometry"
ESTIMATE = "estimate"
MEASURED = "measured in photos of our factory"

AXES = {"+X": (1, 0, 0), "-X": (-1, 0, 0), "+Y": (0, 1, 0), "-Y": (0, -1, 0), "+Z": (0, 0, 1), "-Z": (0, 0, -1)}
# Blender (x, y, z) is glTF (x, z, -y).
GLTF_AXIS = {"+X": "+X", "-X": "-X", "+Y": "-Z", "-Y": "+Z", "+Z": "+Y", "-Z": "-Y"}

# Encoder motor 24 V: 61.2 pulses per output turn, counted x4 by the PLC (Cyclic interrupt.scl), so
# 244.8 counts per turn. Worm m1.5 (4.712 mm per turn) behind a 2:1 gear pair (HBW CAD): 9.42 mm per
# turn. The same factor gives the official VGR strokes from the PLC soft limits within 7 %.
MM_PER_COUNT = 9.4248 / 244.8
# VGR turn: from two targets measured on the CAD about the tower axis, delivery in (heading -87.2 deg,
# 30 counts) and the HBW conveyor (heading 182.2 deg, 5350 counts): 5320 counts over 269.4 deg.
VGR_COUNTS_PER_DEG = 5320 / 269.4


def _mm(counts: float) -> float:
    return round(counts * MM_PER_COUNT, 1)


def _deg(counts: float) -> float:
    return round(counts / VGR_COUNTS_PER_DEG, 1)


def _camera(reported: PtuPosition) -> tuple[float, float]:
    looks = real_angles(reported)
    return round(looks.real_pan_deg, 1), round(looks.real_tilt_deg, 1)


# The joints pan and tilt are true degrees; the limits and the home pose are known in the degrees of the unit.
CAMERA_LOW = _camera(PtuPosition(PAN_MIN_DEG, TILT_MIN_DEG))
CAMERA_HIGH = _camera(PtuPosition(PAN_MAX_DEG, TILT_MAX_DEG))
CAMERA_HOME = _camera(NAMED_POSITIONS["home"])


@dataclass(frozen=True)
class Joint:
    station: str
    name: str
    parent: str | None  # joint this one rides on; None: the station node
    moves: tuple[str, ...]  # CAD nodes that move, with their children; empty: node made by the camera station
    kind: str  # prismatic, revolute or continuous
    origin: tuple[float, float, float] | None  # a point of the axis, mm, factory frame, CAD pose
    axis: str  # direction of a positive value in the node's own frame (factory frame for joints made here)
    range: tuple[float, float] | None  # mm or degrees; None for continuous joints
    cad: float  # value at which the CAD is drawn
    default: float  # value of the exported pose
    range_from: str
    note: str  # where zero lies
    # (joint, ratio): turned by another joint, never set by itself.
    follows: tuple[str, float] | None = None
    # How far the node is turned about Z, degrees, where the axis is not one of the factory.
    turned: float = 0.0

    @property
    def unit(self) -> str:
        return "mm" if self.kind == "prismatic" else "deg"

    @property
    def part_file(self) -> str:
        # build.export_parts writes every top node to parts/<name>.glb.
        return f"parts/{self.station.lower()}.glb"


# HBW, gtyp_HBW. Travel in mm from the reference switch at the conveyor end, lift in mm down from the top.
# Column 1 is the one next to the conveyor (di_PosRack_A1_Horizontal := 2870); the camera frames of the recorded
# white order show the same: A1 empty, B1 blue, C1 empty in the front column, as the stock message says.
HBW_COLUMN_COUNTS = {1: 2870, 2: 5200, 3: 7550}
HBW_ROW_COUNTS = {"A": 400, "B": 1750, "C": 3150}
HBW_CONVEYOR_COUNTS = (18, 2800)
HBW_PARK_COUNTS = (600, 3200)
HBW_SOFT_LIMIT_COUNTS = (7900, 3350)
# The crane at home, against its switches, in photos 1 and 2 (solved cameras, verify/overlay.py): the CAD draws it
# 292 (+-1) mm along, 7 (+-1) mm down and with the fork 36.4 mm out. The fork has no encoder; it is out where the
# CAD presses the switch, 2.4 mm further. It does not come back by the 76 mm between the two switches: other
# parts of the fork press them, and it would run into its motor.
HBW_CAD = {"hbw_travel": 292.0, "hbw_lift": 7.0, "hbw_fork": 36.4}
HBW_FORK_STROKE = 38.8
# Radius of the drum against that of the wheels, under the cords (CAD).
HBW_WHEEL_RATIO = 1.40

# VGR, gtyp_VGR: (turn, out, down) in counts.
VGR_TARGETS = {
    "dps_in": (30, 20, 2950),
    "colour_sensor": (430, 150, 2450),
    "nfc": (700, 900, 2450),
    "dps_out": (970, 2070, 1480),
    "reject": (1100, 0, 2700),  # the PLC sets no extension for NiO
    "sld_blue": (1200, 2150, 3100),
    "sld_red": (1460, 1580, 3100),
    "sld_white": (1770, 1370, 3100),
    "mpo": (3500, 3400, 1800),
    "hbw": (5350, 600, 650),
    "park": (1750, 150, 3000),
}

# How far the CAD draws the arm of the VGR below the zero of the PLC, mm; the joint says why.
VGR_LIFT_CAD = 47.0

JOINTS: tuple[Joint, ...] = (
    # The crane rides on the worm HBWWormGear along Y.
    Joint("HBW", "hbw_travel", None, ("HBWCraneHorizontal",), "prismatic", (-344.0, 88.0, 83.0), "+Y",
          (0.0, _mm(HBW_SOFT_LIMIT_COUNTS[0])), HBW_CAD["hbw_travel"], 0.0, PLC,
          "mm from the reference switch at the conveyor end"),
    # With this zero the PLC rows bring the plate of the fork 4 and 3 mm below the containers of rows A and B, and
    # in row C into the channel in the underside of the container (parts/workpieces.py).
    Joint("HBW", "hbw_lift", "hbw_travel", ("HBWCraneVerticalArm",), "prismatic", (-351.0, 78.5, 271.0), "-Z",
          (0.0, _mm(HBW_SOFT_LIMIT_COUNTS[1])), HBW_CAD["hbw_lift"], 0.0, PLC,
          "mm down from the top reference"),
    Joint("HBW", "hbw_fork", "hbw_lift", ("HBWCraneArm",), "prismatic", (-309.0, 113.5, 281.5), "+X",
          (0.0, HBW_FORK_STROKE), HBW_CAD["hbw_fork"], 0.0, MEASURED,
          "0 retracted, 38.8 in the rack or over the belt"),
    # The belt is two smooth cords, so nothing of it is seen to move but the drum and the three wheels it turns.
    Joint("HBW", "hbw_belt", None, ("HBWConveyorMainGear",), "continuous", (-201.0, -174.0, 88.0), "+Y",
          None, 0.0, 0.0, CAD_GEOMETRY, "drive drum of the belt"),
    *(
        Joint("HBW", name, None, (wheel,), "continuous", (x, -174.0, 168.1), "+Y",
              None, 0.0, 0.0, CAD_GEOMETRY, "wheel that the cords turn", follows=("hbw_belt", HBW_WHEEL_RATIO))
        for name, wheel, x in (
            ("hbw_wheel_end", "HBWConveyorAxeWheelEnd", -141.3),
            ("hbw_wheel_left", "HBWConveyorAxeWheelStartLeft", -246.3),
            ("hbw_wheel_right", "HBWConveyorAxeWheelStartRight", -246.3),
        )
    ),
    # Axis of the tower: centre of the round faces of VGRRotor and VGRRotorBase. Positive turns
    # counter-clockwise seen from above, front -> right -> back -> left, as the PLC targets run.
    # At 0 the cup points to heading -88.7 deg; the CAD draws it at -91.7.
    Joint("VGR", "vgr_rotate", None, ("VGRRotor",), "revolute", (46.2, -155.9, 93.1), "+Z",
          (0.0, 272.0), -2.9, 0.0, MANUAL + " (270 deg); " + PLC,
          "deg from the reference; delivery in at 1.5, HBW at 270.9"),
    # The CAD draws the arm against VGRMiniSwitchVertical, but that is not the zero of the PLC. On ours the arm rests
    # at 0 +-0.5 when the CAD pose is 47: three photos and twelve frames of the pan-tilt camera (verify/). At four
    # targets of a recorded order the frames give 0.0390 +-0.0005 mm per count and 19.70 +-0.10 counts per degree;
    # single targets are up to 3 mm and 2 degrees off, so ours may have been taught anew.
    Joint("VGR", "vgr_lift", "vgr_rotate", ("VGRVerticalArm",), "prismatic", (68.5, -157.0, 240.0), "-Z",
          (0.0, 120.0), VGR_LIFT_CAD, 0.0, MANUAL + "; zero measured in photos and frames",
          "mm down from the top reference; the CAD draws 47"),
    # At rest our arm stands 5 (+-1) mm further out than the CAD draws it. The arm does not run along the axis of the
    # factory: in the pose of the CAD it points to heading -91.67 deg, 3.8 mm to the side at full reach.
    Joint("VGR", "vgr_extend", "vgr_lift", ("VGRHorizontalArmStructure",), "prismatic", (32.5, -63.0, 245.5), "-Y",
          (0.0, 140.0), -5.0, 0.0, MANUAL + "; zero measured in photos and frames", "mm out from the reference", turned=-1.67),
    # The rods of the two door cylinders lift with the door.
    Joint("MPO", "mpo_oven_door", None, ("MPOOvenDoor", "MPOOvenDoorRod"), "prismatic", (46.0, 166.5, 133.0), "+Z",
          (0.0, 30.0), 0.0, 0.0, ESTIMATE, "0 closed, as drawn; 30 lets a 14 mm workpiece through"),
    # The feeder brings the workpiece out of the oven to under the gripper (y 136.5).
    Joint("MPO", "mpo_oven_feeder", None, ("MPOOvenTray",), "prismatic", (47.5, 173.0, 97.0), "-Y",
          (0.0, 70.0), 0.0, 0.0, ESTIMATE, "0 in the oven, as drawn"),
    # The crane runs on MPOCraneRail along X between the switches MPOCraneMiniSwitchOven and ...Feeder:
    # the cup over the feeder (x 47.5) and over the turntable axis (x 241.2). Origin: tip of the cup.
    Joint("MPO", "mpo_crane_travel", None, ("MPOHorizontalCrane",), "prismatic", (171.5, 136.5, 169.0), "+X",
          (0.0, 193.7), 124.0, 124.0, CAD_GEOMETRY, "0 over the oven feeder, 193.7 over the turntable"),
    # A pneumatic cylinder lowers the cup; cup tip z 169, top of a workpiece on the turntable about z 125.
    Joint("MPO", "mpo_crane_lower", "mpo_crane_travel", ("MPOVerticalCrane",), "prismatic", (171.5, 136.5, 169.0), "-Z",
          (0.0, 40.0), 0.0, 0.0, ESTIMATE, "0 up, as drawn"),
    # Centre of the round faces of MPOFeederRotor. Its platform points to -Y, to the gripper. It turns clockwise seen
    # from above, by the oven to the saw and on to the conveyor, and back the same way (frames 212 to 216 of
    # color_recognition_failure; "TurnTableClockwise" in the PLC program): its two switches stand in the fourth corner.
    Joint("MPO", "mpo_turntable", None, ("MPOFeederRotor",), "revolute", (241.2, 189.1, 110.8), "+Z",
          (-270.0, 0.0), 0.0, 0.0, "frames of the pan-tilt camera", "0 gripper, -180 saw, -270 conveyor"),
    # The ejector rides on the turntable. Drawn retracted; the plate (y 151) reaches the
    # edge of the turntable (y 120) after about 31 mm. Rides on the turntable, so its axis turns with it.
    Joint("MPO", "mpo_eject", "mpo_turntable", ("FeederPistonRod",), "prismatic", (243.0, 184.0, 143.1), "-Y",
          (0.0, 31.0), 0.0, 0.0, CAD_GEOMETRY, "0 retracted, as drawn; 31 at the edge of the turntable"),
    Joint("MPO", "mpo_saw", None, ("MPOSaw",), "continuous", (249.1, 249.5, 171.0), "+Z",
          None, 0.0, 0.0, MEASURED, "spindle of the saw; ours stands 17.5 mm from its place in the CAD"),
    Joint("MPO", "mpo_belt", None, ("MPOConveyorStartGear",), "continuous", (351.0, 211.5, 100.5), "+X",
          None, 0.0, 0.0, CAD_GEOMETRY, "drive roller of the belt"),
    Joint("SLD", "sld_belt", None, ("SLDConveyorGearDriver",), "continuous", (350.0, 76.5, 100.5), "+X",
          None, 0.0, 0.0, CAD_GEOMETRY, "drive roller of the belt"),
    # Drawn retracted (plate at x 358); 24 mm bring the plate to the edge of the chute (x 334), and after 28 the cap
    # of the axle meets its bearing.
    *(
        Joint("SLD", f"sld_eject_{colour.lower()}", None, (f"SLDPiston{colour}Rod",), "prismatic", (395.0, y, 123.1), "-X",
              (0.0, 28.0), 0.0, 0.0, CAD_GEOMETRY, "0 retracted, as drawn; 24 at the edge of the chute")
        for colour, y in (("White", -156.0), ("Red", -216.0), ("Blue", -276.0))
    ),
    # Made by camera_station.py; limits measured on our unit (docs/camera/pan_tilt_unit.md), in true degrees.
    # At pan 0 the camera looks to the front (-Y); a positive pan turns it clockwise seen from above, to the warehouse.
    Joint("SSC", "pan", None, (), "revolute", None, "-Z",
          (CAMERA_LOW[0], CAMERA_HIGH[0]), 0.0, CAMERA_HOME[0], "measured on our unit", "deg; 0 looks to the front; rest is the home pose"),
    Joint("SSC", "tilt", "pan", (), "revolute", None, "+X",
          (CAMERA_LOW[1], CAMERA_HIGH[1]), 0.0, CAMERA_HOME[1], "measured on our unit", "deg; 0 level, negative down; rest is the home pose"),
)

# Belt per degree of the drive roller, mm; radii read off the CAD.
BELT_MM_PER_DEG = {name: round(radius * math.pi / 180.0, 4) for name, radius in (("hbw_belt", 14.5), ("mpo_belt", 15.0), ("sld_belt", 15.0))}

# How fast each axis is: speed, acceleration, source; mm/s or deg/s, and that per second. The generator of the
# timelines and the page read them from joints.json. An encoder motor 24 V does 200 rpm without load (data sheet
# 144643), which is 31 mm/s on its worm (9.42 mm per turn) and 41 deg/s at the tower. The recordings show less, and
# they win: "white" is datasets/recorded/order_white_20261130, the others are in datasets/recorded/errors. No
# acceleration is measured.
_CRANE = (18.0, 90.0, "sorting_line_error: 290 mm in 16 s; B3 in color_recognition_failure needs 19 s more to the belt than A1 in empty_buck_white; data sheet 31")
_ARM = (16.0, 90.0, "white: 131 mm out in 8.0 s, 105 mm down in 8.1 s, 89 mm up in 5.3 s; data sheet 31")
_CYLINDER = (80.0, 500.0, "estimate")
_BELT = (190.0, 900.0, "white: 1.7 s for the belt of the warehouse, 50 mm/s; the other belts taken as equal")
_CAMERA = (90.0, 720.0, "faster than the real 20: its position comes every 2 s, and the model must catch up")
LIMITS: dict[str, tuple[float, float, str]] = {
    "hbw_travel": _CRANE,
    "hbw_lift": _CRANE,
    "hbw_fork": _CRANE,
    "hbw_belt": _BELT,
    "vgr_rotate": (16.0, 60.0, "white: 271 deg in 16.8 s, 177 in 10.8 s, 90 in 6.1 s; data sheet 41"),
    "vgr_lift": _ARM,
    "vgr_extend": _ARM,
    "mpo_oven_door": _CYLINDER,
    "mpo_oven_feeder": (60.0, 300.0, "color_recognition_failure: in within about 1 s"),
    "mpo_crane_travel": (17.5, 90.0, "color_recognition_failure: 190 mm in 11 s"),
    "mpo_crane_lower": _CYLINDER,
    "mpo_turntable": (130.0, 400.0, "color_recognition_failure, frames 212 to 216: 270 deg in 2.3 to 2.8 s"),
    "mpo_eject": _CYLINDER,
    "mpo_saw": (900.0, 1800.0, "estimate"),
    "mpo_belt": _BELT,
    "sld_belt": _BELT,
    "sld_eject_white": _CYLINDER,
    "sld_eject_red": _CYLINDER,
    "sld_eject_blue": _CYLINDER,
    "pan": _CAMERA,
    "tilt": _CAMERA,
}


def _named_poses() -> dict[str, dict[str, dict[str, float]]]:
    """station -> pose name -> joint values. A pose names only the joints it needs."""
    hbw: dict[str, dict[str, float]] = {
        "conveyor": {"hbw_travel": _mm(HBW_CONVEYOR_COUNTS[0]), "hbw_lift": _mm(HBW_CONVEYOR_COUNTS[1]), "hbw_fork": 0.0},
        "park": {"hbw_travel": _mm(HBW_PARK_COUNTS[0]), "hbw_lift": _mm(HBW_PARK_COUNTS[1]), "hbw_fork": 0.0},
        # Photos 1 and 2 and the frames before and after an order: at home, not where the PLC parks between two moves.
        "idle": {"hbw_travel": 0.0, "hbw_lift": 0.0, "hbw_fork": 0.0},
    }
    # The fork goes in below the container and lifts it by 370 counts (14.2 mm, PLC pick offset).
    for row, down in HBW_ROW_COUNTS.items():
        for column, along in HBW_COLUMN_COUNTS.items():
            hbw[f"slot_{row}{column}"] = {"hbw_travel": _mm(along), "hbw_lift": _mm(down), "hbw_fork": 0.0}
    vgr = {
        name: {"vgr_rotate": _deg(turn), "vgr_extend": _mm(out), "vgr_lift": _mm(down)}
        for name, (turn, out, down) in VGR_TARGETS.items()
    }
    # Where the arm waits before, between and after its jobs: to the front, in and up. Camera frames 4, 290 and 600 of
    # order_white_20261130 show it there, and not at "park" of the PLC. Lift 0 +-0.5: 3 photos and 12 frames.
    vgr["idle"] = {"vgr_rotate": 0.0, "vgr_extend": 0.0, "vgr_lift": 0.0}
    return {
        "HBW": hbw,
        "VGR": vgr,
        "MPO": {
            # 51 brings the well of the tray under the cup of the crane; the stroke of the real feeder is not measured.
            "oven_open": {"mpo_oven_door": 30.0, "mpo_oven_feeder": 51.0},
            # The crane waits over the turntable (camera frame 233 of errors/sorting_line_error).
            "idle": {"mpo_crane_travel": 193.7},
            "gripper_at_oven": {"mpo_crane_travel": 0.0},
            "gripper_at_turntable": {"mpo_crane_travel": 193.7},
            "turntable_at_gripper": {"mpo_turntable": 0.0},
            "turntable_at_conveyor": {"mpo_turntable": -270.0},
            "turntable_at_saw": {"mpo_turntable": -180.0},
            "eject_out": {"mpo_eject": 31.0},
            "eject_in": {"mpo_eject": 0.0},
        },
        "SLD": {
            **{f"eject_{colour}": {f"sld_eject_{colour}": 24.0} for colour in ("white", "red", "blue")},
            "ejectors_in": {f"sld_eject_{colour}": 0.0 for colour in ("white", "red", "blue")},
        },
        "SSC": {"front": {"pan": 0.0, "tilt": 0.0}, "default": dict(zip(("pan", "tilt"), CAMERA_HOME))},
    }


NAMED_POSES = _named_poses()
DEFAULT_POSE = {joint.name: joint.default for joint in JOINTS}

# The links of the belts that the CAD draws link by link, numbered along the loop in the running
# direction. The belt of the HBW is one mesh with its frame and has none.
BELT_LINKS = {"mpo_belt": "MPOTrailnodeLinks", "sld_belt": "SLDTrailnodeLinks"}

# Transform of every joint in the pose of the CAD, to measure pose() against.
_cad_basis: dict[str, Matrix] = {}


def _limits(joint: Joint) -> tuple[float, float, str]:
    if joint.follows is None:
        return LIMITS[joint.name]
    leader, ratio = joint.follows
    speed, acceleration, source = LIMITS[leader]
    return speed * ratio, acceleration * ratio, f"turned by {leader}; {source}"


def table() -> dict:
    """The joints as data for a viewer: what joints.json holds."""
    return {
        "note": "Joints of the factory model. For a value v, move the node from its exported transform by "
        "(v - rest) along axis_gltf (prismatic, mm), or turn it by (v - rest) degrees about axis_gltf through "
        "its origin (revolute, continuous), in the node's own frame. Made by assets/factory_24v/joints.py.",
        "joints": [
            {
                "name": joint.name,
                "node": joint.name,
                "station": joint.station,
                "part_file": joint.part_file,
                "parent": joint.parent,
                "kind": joint.kind,
                "axis_gltf": GLTF_AXIS[joint.axis],
                "unit": joint.unit,
                "range": list(joint.range) if joint.range else None,
                "rest": joint.default,
                "range_source": joint.range_from,
                "speed": _limits(joint)[0],
                "acceleration": _limits(joint)[1],
                "speed_source": _limits(joint)[2],
                "note": joint.note,
                **({"belt_mm_per_deg": BELT_MM_PER_DEG[joint.name]} if joint.name in BELT_MM_PER_DEG else {}),
                **({"follows": {"joint": joint.follows[0], "ratio": joint.follows[1]}} if joint.follows else {}),
                **({"links": BELT_LINKS[joint.name]} if joint.name in BELT_LINKS else {}),
            }
            for joint in JOINTS
        ],
        "poses": NAMED_POSES,
    }


def write_table(path: Path) -> None:
    path.write_text(json.dumps(table(), indent=2) + "\n")


def apply(factory: bpy.types.Object) -> None:
    """Make the joints and put them in DEFAULT_POSE. Call after stations.build, while the CAD nodes have their names."""
    _cad_basis.clear()
    frame = factory.matrix_world
    for joint in JOINTS:
        if joint.moves:
            # Made without a parent, the joint has the axes of the factory (but for turned); adopt keeps that.
            node = kit.empty(joint.name, None, frame @ (Vector(joint.origin) * MM))
            node.rotation_euler.z = math.radians(joint.turned)
            bpy.context.view_layer.update()
            kit.adopt(node, bpy.data.objects[joint.parent or joint.station])
            for moved in joint.moves:
                kit.adopt(bpy.data.objects[moved], node)
        else:
            node = bpy.data.objects[joint.name]
        node["joint_kind"] = joint.kind
        node["joint_axis_gltf"] = GLTF_AXIS[joint.axis]
        node["unit"] = joint.unit
        node["rest"] = joint.default
        if joint.range is not None:
            node["range"] = list(joint.range)
        if joint.name in BELT_MM_PER_DEG:
            node["belt_mm_per_deg"] = BELT_MM_PER_DEG[joint.name]
        node["range_source"] = joint.range_from
        node["note"] = joint.note
        _cad_basis[joint.name] = node.matrix_basis.copy()
    pose({})


def pose(values: dict[str, float]) -> None:
    """Move joints to values (mm or degrees); joints not named go to DEFAULT_POSE."""
    unknown = set(values) - set(DEFAULT_POSE)
    if unknown:
        raise KeyError(f"no such joints: {sorted(unknown)}")
    for joint in JOINTS:
        delta = values.get(joint.name, joint.default) - joint.cad
        axis = Vector(AXES[joint.axis])
        motion = (
            Matrix.Translation(axis * delta * MM)
            if joint.kind == "prismatic"
            else Matrix.Rotation(math.radians(delta), 4, axis)
        )
        bpy.data.objects[joint.name].matrix_basis = _cad_basis[joint.name] @ motion
    bpy.context.view_layer.update()
