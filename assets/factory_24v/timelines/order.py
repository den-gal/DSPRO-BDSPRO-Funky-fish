"""One order of the factory as a timeline: order() for any slot of the warehouse and any colour of the puck.

The cycle: the high-bay warehouse fetches the container of the slot to its conveyor, the belt brings it
to the gripper, the vacuum gripper carries the puck to the oven, the oven bakes it, the crane of the
multi-processing station sets it on the turntable, the saw works it, the conveyor and the sorting line
carry it to the bin of its colour, and the gripper brings it to the delivery station.

There is one function for each step of a station. The steps overlap: a step takes the time at which it may
start and returns the time at which the next one may. The positions come from the named poses of joints.json,
which are the positions of the PLC. Where the PLC gives none (how far a lift goes down to take a puck, how far
a belt runs), it is measured on the part files. Plain Python: no Blender, no numpy.
"""

import math
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glb import Model, Vector, belt_direction
from timeline import Timeline

MM = 1000.0
# Height of a puck with its lid (docs/factory_model/parts/workpieces.md).
PUCK_HEIGHT_MM = 14.0
PUCK_RADIUS_MM = 13.0
# Air between the plate of the fork and the container when the plate goes in or out. A container has a channel in
# its underside for the plate, 3.3 mm high, so little of the plate is below it: the lift has no room for more in row C.
FORK_AIR_MM = 3.0
# How far the fork lifts a container off its supports, and lowers it onto the belt.
FORK_LIFT_MM = 6.0
# Middle of the container at the end of the belt, x in mm: there it touches the stop
# (HBWConveyorStructure, x -125.8).
BELT_END_X_MM = -141.0
# Middle of the well of the oven tray, x and z in mm with the feeder in the oven. Measured on
# MPOOvenTray: the floor is free for x 32.5 .. 61 and z -202 .. -173, the puck needs 26.
TRAY_WELL_MM = (46.9, -187.7)
# Middle of the puck on the turntable, x in mm: where the crane ends (mpo_crane_travel 193.7), 0.6 beside the axis.
TABLE_X_MM = 240.6
# From the turntable to the belt the puck passes below the slanted roof (MPOConveyorRoof), over
# the lip of the turntable (x 309) and a short ramp (x 316 .. 331): x and height of its underside.
# A real puck tips onto the ramp. The timeline cannot tilt it, so there it cuts 1 mm into the
# ramp, and it falls onto the belt when it has passed it.
EJECT_WAY_MM = ((309.0, 93.3), (322.6, 94.2), (344.2, 89.8))
# Middle of a puck in a bin of the sorting line, x in mm: between the back wall of the bin (x 249)
# and the foot of the chute.
BIN_X_MM = 262.3
# The plates of the belts that are flat on top; those at the rollers stand higher.
MPO_BELT_PLATE, SLD_BELT_PLATE = "MPOTrailnode.005", "SLDTrailnode.010"
# The camera turns about this fast: 26 degrees of the unit per second (docs/camera/pan_tilt_unit.md).
CAMERA_DEG_S = 20.0
# When the first station moves.
START_S = 0.5
# How long the puck slides down the ramp to the belt, and down the chute to the bin.
ON_BELT_S, CHUTE_S = 0.15, 0.9
# How long a cup stands on a puck before it lifts it, and stays when it has set it down: the vacuum has to build up and to
# go. The gripper stands 1 to 2 s on a puck in the recorded order; how long it stays afterwards is an estimate.
GRIP_S, RELEASE_S = 1.5, 1.0
# How long the gripper holds the puck over the NFC reader (observed/order_white_20261130.json).
NFC_S = 8.3
# How long the oven bakes and the saw works at full speed. The baking time is plausible, not measured; the turntable
# stands 4 s at the saw in frames 202 to 209 of datasets/recorded/errors/color_recognition_failure.
BAKE_S, SAW_S = 4.0, 3.0
SAW_TURNS_PER_S, SAW_RUN_UP_S = 2.5, 0.5


@dataclass
class Run:
    """One order while it is written: what every step needs."""

    model: Model
    poses: dict[str, dict[str, dict[str, float]]]
    timeline: Timeline
    slot: str
    colour: str
    container: str
    puck: str

    def look(self, start: float, point: Vector, at_least: float = 1.5) -> None:
        """The camera turns to a point (metres) as soon as it can. Nothing waits for it."""
        pose = aim(self.model, point)
        way = max(
            abs(value - self.timeline.value[name]) for name, value in pose.items()
        )
        # A smooth move is half as fast again in its middle.
        duration = max(at_least, 1.5 * way / CAMERA_DEG_S)
        self.timeline.move_slowly(max(start, self.timeline.free(*pose)), duration, pose)

    def run_belt(self, start: float, belt: str, way: Vector) -> float:
        """Run a belt until what stands on it has gone this way (metres)."""
        joint = self.model.joints[belt]
        along = sum(a * b for a, b in zip(way, belt_direction(self.model, belt)))
        turn = along * MM / joint["belt_mm_per_deg"]
        return self.timeline.run(
            start, abs(turn) / joint["speed"], {belt: self.timeline.value[belt] + turn}
        )

    def cup_lift(self, cup: str, joint: str, height: float, what: str) -> float:
        """The lift at which the underside of a suction cup is at height (metres)."""
        rest = self.model.joints[joint]["rest"]
        return clamp_lift(
            self.timeline,
            joint,
            rest + (self.model.box(cup, {})[0][1] - height) * MM,
            what,
        )

    def vgr_lift(self, height: float, what: str) -> float:
        return self.cup_lift("VGRVaccum", "vgr_lift", height, what)

    def vgr_up(self, start: float) -> float:
        """To the lift at which the arm may turn and extend: the puck clears the rim of a container on the belt."""
        up = self.timeline.joints["vgr_lift"]["travel"]
        return self.timeline.move(start, {"vgr_lift": up})

    def vgr_turn(self, start: float, goal: dict[str, float]) -> float:
        """Only with the gripper up: turn and extend to goal."""
        return self.timeline.move(
            start, {name: goal[name] for name in ("vgr_rotate", "vgr_extend")}
        )

    def vgr_home(self, start: float) -> float:
        idle = self.poses["VGR"]["idle"]
        return self.timeline.move(
            self.vgr_turn(start, idle), {"vgr_lift": idle["vgr_lift"]}
        )


# --- Measuring on the parts ------------------------------------------------------------


@cache
def stand(
    model: Model,
    names: tuple[str, ...],
    pose: tuple[tuple[str, float], ...],
    x: float,
    z: float,
) -> float:
    """Height of the underside of an upright puck that stands at (x, z) on the parts names, in metres."""
    # The lower edge of the puck is rounded by 0.8 mm.
    radii = (0.5 * PUCK_RADIUS_MM / 1000, (PUCK_RADIUS_MM - 0.8) / 1000)
    turns = [math.radians(15 * i) for i in range(24)]
    ring = [(x + r * math.cos(a), z + r * math.sin(a)) for r in radii for a in turns]
    return model.highest(list(names), dict(pose), [(x, z), *ring])


def gripper_over(
    model: Model, x: float, z: float, near: dict[str, float]
) -> dict[str, float]:
    """vgr_rotate and vgr_extend that put the cup over (x, z), in metres; near: the pose of the PLC there.

    The poses are within 10 mm of the seats of the model. A puck that is taken or set down that
    far off would stand in a wall, so the gripper goes to the seat itself.
    """
    pose = {"vgr_rotate": near["vgr_rotate"], "vgr_extend": near["vgr_extend"]}
    for _ in range(4):
        here = model.point("VGRVaccum", pose)
        turned = model.point(
            "VGRVaccum", dict(pose, vgr_rotate=pose["vgr_rotate"] + 0.1)
        )
        out = model.point("VGRVaccum", dict(pose, vgr_extend=pose["vgr_extend"] + 0.1))
        (a, c), (b, d) = ((q[0] - here[0], q[2] - here[2]) for q in (turned, out))
        dx, dz = x - here[0], z - here[2]
        det = a * d - b * c
        pose["vgr_rotate"] += 0.1 * (dx * d - b * dz) / det
        pose["vgr_extend"] += 0.1 * (a * dz - c * dx) / det
    return pose


def clamp_lift(timeline: Timeline, joint: str, wanted: float, what: str) -> float:
    """wanted inside the range of joint; says so when the model cannot reach it."""
    low, high = timeline.joints[joint]["range"]
    if low <= wanted <= high:
        return wanted
    reached = min(max(wanted, low), high)
    print(
        f"warning: {what}: {joint} would need {wanted:.1f}, the range ends at {reached:.1f}"
    )
    return reached


def aim(model: Model, target: Vector) -> dict[str, float]:
    """Pan and tilt that point the optical axis of the station's camera at target (metres), or as near as they can.

    The camera cannot turn as far as the back of the warehouse; the slots there are beside the middle of the picture.
    """
    pose = {"pan": 0.0, "tilt": 0.0}
    # The optical centre moves a little with the joints, so a second pass corrects the first.
    for _ in range(3):
        o = model.point("optical_centre", pose)
        dx, dy, dz = (target[i] - o[i] for i in range(3))
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        # At pan 0 and tilt 0 the camera looks along +Z of the model; positive pan turns it towards -X.
        pose = {
            "pan": math.degrees(math.atan2(-dx, dz)),
            "tilt": math.degrees(math.asin(dy / length)),
        }
    nearest = {}
    for name, value in pose.items():
        low, high = model.joints[name]["range"]
        nearest[name] = round(min(max(value, low), high), 1)
    return nearest


@dataclass(frozen=True)
class Warehouse:
    """Where the crane takes the container of the slot, and where it sets it on the belt."""

    slot_centre: Vector
    slot_travel: float
    lift_touch: float  # the fork touches the container in the slot; the lift counts down, more is lower
    fork_out: dict[str, float]
    belt_drop: Vector  # under the middle of the container when it is set on the belt
    belt_end: Vector  # the same when the belt has brought it to the gripper
    lift_place: float  # the container touches the belt

    @property
    def belt_way(self) -> Vector:
        return tuple(b - a for a, b in zip(self.belt_drop, self.belt_end))  # type: ignore[return-value]


def measure_warehouse(run: Run) -> Warehouse:
    model, timeline = run.model, run.timeline
    centre = model.point(run.container, {})
    underside = centre[1]
    # The container must stand in the middle of the belt, or it cuts into a guide rail. The crane
    # cannot go that far at the belt, so the fork takes the container off its own middle.
    cables = [model.box(f"HBWConveyorCable{side}", {}) for side in ("Left", "Right")]
    belt_z = sum(low[2] + high[2] for low, high in cables) / 4
    in_slot = dict(
        run.poses["HBW"][f"slot_{run.slot}"], hbw_travel=(belt_z - centre[2]) * MM
    )
    fork_out = {"hbw_fork": timeline.joints["hbw_fork"]["range"][1]}
    plate = model.top(["hbw_fork"], in_slot | fork_out, centre[0], centre[2])
    channel = model.bottom([run.container], {}, centre[0], centre[2])
    lift_touch = in_slot["hbw_lift"] + (plate - channel) * MM
    # The container stands on the rims of the wheels, which are a little higher than the cables.
    belt_top = model.box("HBWConveyorAxeWheelStartLeft", {})[1][1]
    return Warehouse(
        slot_centre=centre,
        slot_travel=in_slot["hbw_travel"],
        lift_touch=lift_touch,
        fork_out=fork_out,
        belt_drop=(centre[0], belt_top, belt_z),
        belt_end=(BELT_END_X_MM / MM, belt_top, belt_z),
        lift_place=lift_touch + (underside - belt_top) * MM,
    )


@dataclass(frozen=True)
class Oven:
    """The oven with its feeder out, so far that its well is below the crane that takes the puck."""

    well: tuple[float, float]  # x and z of the middle of the puck
    feeder_out: dict[str, float]
    door_open: dict[str, float]
    puck_floor: float
    puck_top: float


def measure_oven(run: Run) -> Oven:
    crane = run.model.point("MPOVacuumGripper", run.poses["MPO"]["gripper_at_oven"])
    feeder_out = {"mpo_oven_feeder": crane[2] * MM - TRAY_WELL_MM[1]}
    well = (TRAY_WELL_MM[0] / MM, crane[2])
    floor = stand(run.model, ("MPOOvenTray",), tuple(feeder_out.items()), *well)
    door_open = {"mpo_oven_door": run.poses["MPO"]["oven_open"]["mpo_oven_door"]}
    return Oven(well, feeder_out, door_open, floor, floor + PUCK_HEIGHT_MM / MM)


# --- The steps of the stations -----------------------------------------------------------


def fetch_container(run: Run, rack: Warehouse, start: float) -> tuple[float, float]:
    """HBW: the container out of its slot and on the belt to the gripper.

    Returns when the fork is back in, and when the container is at the gripper.
    """
    timeline, move = run.timeline, run.timeline.move
    fork_back = {"hbw_fork": 0.0}
    run.look(start, rack.slot_centre)
    timeline.mark("hbw_start", start)
    # From the first moment: the crane is on its way, and nobody else can have this container.
    timeline.slot_changes.append([0.0, run.slot, "out"])
    t = move(
        start,
        {"hbw_travel": rack.slot_travel, "hbw_lift": rack.lift_touch + FORK_AIR_MM},
    )
    t = move(t, rack.fork_out)
    t = move(t, {"hbw_lift": rack.lift_touch})
    timeline.hand_over(t, run.container, "hbw_fork", station="HBW")
    t = move(t, {"hbw_lift": rack.lift_touch - FORK_LIFT_MM})
    timeline.mark("container_out", t)
    t = move(t, fork_back)
    run.look(t, rack.belt_drop)
    t = move(t, {"hbw_travel": 0.0, "hbw_lift": rack.lift_place - FORK_LIFT_MM})
    t = move(t, rack.fork_out)
    t = move(t, {"hbw_lift": rack.lift_place})
    timeline.hand_over(t, run.container, "hbw_belt", station="HBW")
    t = move(t, {"hbw_lift": rack.lift_place + FORK_AIR_MM})
    timeline.mark("belt_starts", t)
    fork_in = move(t, fork_back)
    run.look(t, rack.belt_end)
    at_gripper = run.run_belt(t, "hbw_belt", rack.belt_way)
    timeline.mark("container_at_gripper", at_gripper)
    return fork_in, at_gripper


def take_puck(run: Run, rack: Warehouse, start: float, at_gripper: float) -> float:
    """VGR: the puck out of the container; returns when it is up."""
    timeline, move = run.timeline, run.timeline.move
    over_belt = gripper_over(
        run.model, rack.belt_end[0], rack.belt_end[2], run.poses["VGR"]["hbw"]
    )
    timeline.mark("vgr_start", start)
    ready = run.vgr_turn(run.vgr_up(start), over_belt)
    timeline.mark("vgr_ready", ready)
    t = max(ready, at_gripper)
    timeline.mark("vgr_lowers", t)
    bed = run.model.point(run.puck, {})[1] - rack.slot_centre[1]
    lift = run.vgr_lift(
        rack.belt_end[1] + bed + PUCK_HEIGHT_MM / MM,
        "VGR takes the puck from the container",
    )
    t = move(t, {"vgr_lift": lift})
    timeline.hand_over(t, run.puck, "vgr_extend", station="VGR")
    t += GRIP_S
    timeline.mark("puck_taken", t)
    return run.vgr_up(t)


def return_container(run: Run, rack: Warehouse, puck_up: float, fork_in: float) -> None:
    """HBW: the empty container back to its slot, while the puck goes on."""
    timeline, move = run.timeline, run.timeline.move
    fork_back = {"hbw_fork": 0.0}
    timeline.mark("container_leaves", puck_up)
    t = run.run_belt(puck_up, "hbw_belt", tuple(-way for way in rack.belt_way))
    # The fork goes in below the container only when that has stopped.
    t = move(max(t, fork_in), rack.fork_out)
    t = move(t, {"hbw_lift": rack.lift_place})
    timeline.hand_over(t, run.container, "hbw_fork", station="HBW")
    t = move(t, {"hbw_lift": rack.lift_place - FORK_LIFT_MM})
    t = move(t, fork_back)
    t = move(
        t, {"hbw_travel": rack.slot_travel, "hbw_lift": rack.lift_touch - FORK_LIFT_MM}
    )
    t = move(t, rack.fork_out)
    t = move(t, {"hbw_lift": rack.lift_touch})
    timeline.hand_over(t, run.container, "WORKPIECES", station="HBW")
    timeline.mark("container_back", t)
    timeline.slot_changes.append([t, run.slot, "empty"])
    t = move(t, {"hbw_lift": rack.lift_touch + FORK_AIR_MM})
    t = move(t, fork_back)
    timeline.mark("hbw_parked", move(t, run.poses["HBW"]["idle"]))


def load_oven(run: Run, oven: Oven, puck_up: float) -> tuple[float, float, float]:
    """VGR: the puck onto the feeder of the oven.

    Returns when the cup is up again, when the arm is out of the way of the crane, and when it is idle.
    """
    timeline, move = run.timeline, run.timeline.move
    over_tray = gripper_over(run.model, *oven.well, run.poses["VGR"]["mpo"])
    # The puck is between the guide rails of the belt: first out over the stop, then the turn. At
    # the oven the arm goes in straight, beside the crane.
    t = move(puck_up, {"vgr_extend": 0.0})
    timeline.mark("vgr_leaves_hbw", t)
    t = move(t, {"vgr_rotate": over_tray["vgr_rotate"]})
    run.look(t, (oven.well[0], oven.puck_floor, oven.well[1]))
    over_oven = move(t, {"vgr_extend": over_tray["vgr_extend"]})
    timeline.mark("vgr_over_oven", over_oven)
    # The feeder is out when the arm is there.
    opens = (
        over_oven - timeline.seconds(oven.feeder_out) - timeline.seconds(oven.door_open)
    )
    timeline.mark("oven_opens", opens)
    move(move(opens, oven.door_open), oven.feeder_out)
    t = move(
        over_oven,
        {"vgr_lift": run.vgr_lift(oven.puck_top, "VGR sets the puck on the feeder")},
    )
    timeline.hand_over(t, run.puck, "mpo_oven_feeder", station="VGR")
    timeline.mark("puck_in_oven", t)
    up = run.vgr_up(t + RELEASE_S)
    arm_in = move(up, {"vgr_extend": run.poses["VGR"]["idle"]["vgr_extend"]})
    timeline.mark("vgr_leaves_oven", arm_in)
    idle = run.vgr_home(arm_in)
    timeline.mark("vgr_parked_1", idle)
    return up, arm_in, idle


def bake_and_cross(
    run: Run, oven: Oven, start: float, arm_away: float, bake_s: float
) -> float:
    """MPO: the oven bakes the puck, the crane sets it on the turntable; returns when the cup is up."""
    timeline, move = run.timeline, run.timeline.move
    door_shut, feeder_in = {"mpo_oven_door": 0.0}, {"mpo_oven_feeder": 0.0}
    t = move(start, feeder_in)
    t = move(t, door_shut) + bake_s
    t = move(t, oven.door_open)
    baked = move(t, oven.feeder_out)
    at_oven = run.poses["MPO"]["gripper_at_oven"]
    # The crane comes while the oven bakes. The arm of the gripper is in its way only at the oven itself.
    travel_s = timeline.seconds(at_oven)
    crane_there = move(max(start, arm_away - travel_s, baked - travel_s), at_oven)
    timeline.mark("crane_at_oven", crane_there)
    lower_take = run.cup_lift(
        "MPOVacuumGripper", "mpo_crane_lower", oven.puck_top, "MPO crane takes the puck"
    )
    t = move(max(baked, crane_there), {"mpo_crane_lower": lower_take})
    timeline.hand_over(t, run.puck, "mpo_crane_lower", station="MPO")
    t = move(t + GRIP_S, {"mpo_crane_lower": 0.0})
    timeline.mark("crane_leaves_oven", t)
    move(move(t, feeder_in), door_shut)
    x, z = TABLE_X_MM / MM, oven.well[1]
    table_top = stand(run.model, ("mpo_turntable",), (), x, z)
    run.look(t, (x, table_top, z))
    t = move(
        t,
        {
            "mpo_crane_travel": at_oven["mpo_crane_travel"]
            + TABLE_X_MM
            - TRAY_WELL_MM[0]
        },
    )
    puck_top = table_top + PUCK_HEIGHT_MM / MM
    lower_put = run.cup_lift(
        "MPOVacuumGripper",
        "mpo_crane_lower",
        puck_top,
        "MPO crane sets the puck on the turntable",
    )
    t = move(t, {"mpo_crane_lower": lower_put})
    timeline.hand_over(t, run.puck, "mpo_turntable", station="MPO")
    t = move(t + RELEASE_S, {"mpo_crane_lower": 0.0})
    move(t, run.poses["MPO"]["idle"])
    return t


def saw(run: Run, start: float, saw_s: float) -> float:
    """MPO: the turntable takes the puck to the saw and on to the conveyor."""
    timeline = run.timeline
    t = timeline.move(start, run.poses["MPO"]["turntable_at_saw"])
    # Half the turns while it runs up or down: the straight pieces of the track stand for the change of speed.
    slow, fast = 180.0 * SAW_TURNS_PER_S * SAW_RUN_UP_S, 360.0 * SAW_TURNS_PER_S * saw_s
    for duration, turn in ((SAW_RUN_UP_S, slow), (saw_s, fast), (SAW_RUN_UP_S, slow)):
        t = timeline.run(t, duration, {"mpo_saw": timeline.value["mpo_saw"] + turn})
    return timeline.move(t, run.poses["MPO"]["turntable_at_conveyor"])


def eject_to_belt(run: Run, oven: Oven, start: float) -> tuple[float, Vector]:
    """MPO: the puck from the turntable to the start of the sorting line; returns when and where."""
    model, timeline, move = run.model, run.timeline, run.timeline.move
    axis = model.point("mpo_turntable", {})
    quarter = math.radians(run.poses["MPO"]["turntable_at_conveyor"]["mpo_turntable"])
    rx, rz = TABLE_X_MM / MM - axis[0], oven.well[1] - axis[2]
    puck_x = axis[0] + rx * math.cos(quarter) + rz * math.sin(quarter)
    puck_z = axis[2] - rx * math.sin(quarter) + rz * math.cos(quarter)
    links = model.box("MPOTrailnodeLinks", {})
    belt = (
        (links[0][0] + links[1][0]) / 2,
        model.box(MPO_BELT_PLATE, {})[1][1],
        puck_z,
    )

    # The ejector pushes the puck to the lip of the turntable and follows it over the lip.
    timeline.hand_over(start, run.puck, "mpo_eject", station="MPO")
    timeline.mark("mpo_eject", start)
    (lip_x, _), over_lip, ramp_end = EJECT_WAY_MM
    to_lip = lip_x - puck_x * MM
    t = move(start, {"mpo_eject": to_lip})
    slide_s = 0.3
    timeline.hand_over(
        t, run.puck, "MPO", (*over_lip, puck_z * MM), slide=slide_s, station="MPO"
    )
    pushed = t
    for part in (1 / 3, 2 / 3, 1.0):
        # The puck gains speed as it slides (animation.md); the ejector must not overtake it.
        pushed = timeline.run(
            pushed, slide_s / 3, {"mpo_eject": to_lip + (over_lip[0] - lip_x) * part**2}
        )
    t = round(t + slide_s, 3)
    timeline.hand_over(
        t, run.puck, "MPO", (*ramp_end, puck_z * MM), slide=slide_s, station="MPO"
    )
    pushed = move(pushed, run.poses["MPO"]["eject_out"])
    pulled_in = move(pushed, run.poses["MPO"]["eject_in"])
    move(pulled_in, run.poses["MPO"]["turntable_at_gripper"])
    t = round(t + slide_s, 3)
    timeline.hand_over(
        t,
        run.puck,
        "mpo_belt",
        tuple(c * MM for c in belt),
        slide=ON_BELT_S,
        station="MPO",
    )
    run.look(t, belt)

    # The hand-over between the two belts, where the links of the sorting line begin.
    end = (
        belt[0],
        belt[1],
        model.box("SLDTrailnodeLinks", {})[0][2] + PUCK_HEIGHT_MM / MM,
    )
    return run.run_belt(t + ON_BELT_S, "mpo_belt", (0.0, 0.0, end[2] - puck_z)), end


def sort_puck(run: Run, start: float, belt: Vector) -> tuple[float, Vector]:
    """SLD: the puck from the start of the belt into the bin of its colour; returns when and where it lies."""
    model, timeline, move = run.model, run.timeline, run.timeline.move
    timeline.hand_over(start, run.puck, "sld_belt", station="SLD")
    timeline.mark("on_sld_belt", start)
    ejector = f"sld_eject_{run.colour}"
    low, high = model.box(ejector, {})
    eject_z = (low[2] + high[2]) / 2
    run.look(start, (belt[0], model.box(SLD_BELT_PLATE, {})[1][1], eject_z), 3.0)
    t = run.run_belt(start, "sld_belt", (0.0, 0.0, eject_z - belt[2]))
    # The ejector of the colour pushes the puck off the belt to the edge of the chute. The chute
    # falls evenly from there to the bin, so the puck slides down it in a straight line.
    timeline.hand_over(t, run.puck, ejector, station="SLD")
    timeline.mark("sld_eject", t)
    t = move(t, run.poses["SLD"][f"eject_{run.colour}"])
    in_bin = (
        BIN_X_MM / MM,
        stand(model, ("SLDSortingRamp",), (), BIN_X_MM / MM, eject_z),
        eject_z,
    )
    timeline.hand_over(
        t, run.puck, "SLD", tuple(c * MM for c in in_bin), slide=CHUTE_S, station="SLD"
    )
    timeline.mark("puck_in_bin", t + CHUTE_S)
    move(t, {ejector: 0.0})
    run.look(t, in_bin)
    return t + CHUTE_S, in_bin


def deliver(run: Run, start: float, in_bin: Vector) -> None:
    """VGR: the puck from the bin to the NFC reader and to the output of the delivery station."""
    model, timeline, move = run.model, run.timeline, run.timeline.move
    over_bin = gripper_over(
        model, in_bin[0], in_bin[2], run.poses["VGR"][f"sld_{run.colour}"]
    )
    timeline.mark("vgr_to_bin", start)
    t = run.vgr_turn(run.vgr_up(start), over_bin)
    timeline.mark("vgr_over_bin", t)
    lift = run.vgr_lift(
        in_bin[1] + PUCK_HEIGHT_MM / MM, f"VGR takes the puck from the {run.colour} bin"
    )
    t = move(t, {"vgr_lift": lift})
    timeline.hand_over(t, run.puck, "vgr_extend", station="VGR")
    t += GRIP_S
    timeline.mark("puck_from_bin", t)
    t = run.vgr_up(t)
    timeline.mark("vgr_leaves_bin", t)
    # The factory writes the order onto the tag of the puck: the gripper holds it over the reader,
    # as low as the plugs and wires there let it.
    over_reader = run.poses["VGR"]["nfc"]
    t = run.vgr_turn(t, over_reader)
    timeline.mark("vgr_over_nfc", t)
    cup = model.point("VGRVaccum", over_reader)
    around = tuple(name for name in ("DPS", "CABLES") if name in model.children)
    reader_top = stand(model, around, (), cup[0], cup[2])
    lift = run.vgr_lift(
        reader_top + PUCK_HEIGHT_MM / MM, "VGR holds the puck over the NFC reader"
    )
    t = move(t, {"vgr_lift": lift})
    timeline.mark("puck_at_nfc", t)
    timeline.mark("puck_leaves_nfc", t + NFC_S)
    t = run.vgr_up(t + NFC_S)
    timeline.mark("vgr_leaves_nfc", t)
    # The pose of the PLC sets the puck against the light barrier of the output; it goes in the middle.
    gate = [
        model.box(name, {})
        for name in ("DPSLightBarriersLED.001", "DPSPhotoTransistor.001")
    ]
    out_x, out_z = (
        (gate[0][1][0] + gate[1][0][0]) / 2,
        model.point("VGRVaccum", run.poses["VGR"]["dps_out"])[2],
    )
    out_floor = stand(model, ("DPS",), (), out_x, out_z)
    run.look(t, (out_x, out_floor, out_z))
    t = run.vgr_turn(t, gripper_over(model, out_x, out_z, run.poses["VGR"]["dps_out"]))
    timeline.mark("vgr_over_output", t)
    lift = run.vgr_lift(
        out_floor + PUCK_HEIGHT_MM / MM,
        "VGR sets the puck down at the delivery station",
    )
    t = move(t, {"vgr_lift": lift})
    timeline.hand_over(t, run.puck, "DPS", station="VGR")
    timeline.mark("puck_delivered", t)
    timeline.output = [t, run.puck]
    t = run.vgr_up(t + RELEASE_S)
    timeline.mark("vgr_parked_2", run.vgr_home(t))
    timeline.move_slowly(t, 2.0, run.poses["SSC"]["default"])


def order(
    model: Model,
    joints: dict,
    slot: str,
    colour: str,
    bake_s: float = BAKE_S,
    saw_s: float = SAW_S,
) -> Timeline:
    """The order that takes the container of slot and sorts its puck as colour.

    bake_s, saw_s: how long the oven and the saw hold the puck.
    """
    timeline = Timeline(joints["joints"])
    # Where the stations wait for an order; the others wait as the parts are exported.
    for poses in joints["poses"].values():
        timeline.value.update(poses.get("idle", {}))
    container = f"container_{slot}"
    # The colour is not read from the name: the page paints pucks, but their nodes keep their names.
    puck = next(
        name for name in model.children[container] if name.startswith("workpiece_")
    )
    run = Run(model, joints["poses"], timeline, slot, colour, container, puck)

    rack = measure_warehouse(run)
    # The crane and the gripper start together, as in the recorded order; the gripper waits over the belt.
    fork_in, at_gripper = fetch_container(run, rack, START_S)
    puck_up = take_puck(run, rack, START_S, at_gripper)
    return_container(run, rack, puck_up, fork_in)
    oven = measure_oven(run)
    loaded, arm_away, vgr_idle = load_oven(run, oven, puck_up)
    on_table = bake_and_cross(run, oven, loaded, arm_away, bake_s)
    sawn = saw(run, on_table, saw_s)
    on_belt, belt_start = eject_to_belt(run, oven, sawn)
    sorted_at, in_bin = sort_puck(run, on_belt, belt_start)
    deliver(run, max(sorted_at, vgr_idle), in_bin)
    return timeline
