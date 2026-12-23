"""How long does each part of an order take on the real factory, and how much does that vary?

Reads the station states of every recorded order and prints, for each leg, its time in each
recording beside the limits that the virtual factory uses (factory_state/pace.py). Offline; a recording
that is not on this machine is left out (runs/ is not in git).

    uv run python -m experiments.step_times.measure

The states are asked every 2 s, so one time is only known to about a second. A new recording
is one more line in RECORDINGS. Look at its frames first: see the note of the blue order of 2026-12-04.
"""

import contextlib
import io
import statistics
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from factory_io.sim.replay import load_dataset
from factory_state.order_plan import load_plans
from factory_state.pace import FETCH, SORTING, TO_THE_BELT, TO_THE_END, Leg
from settings import REPO_ROOT

GIVEN, RECORDED, RUNS = "datasets/given", "datasets/recorded", "runs/order_run"


@dataclass(frozen=True)
class Recording:
    folder: str
    slot: str
    colour: str
    # The last moment of the order that is as it should be; what comes after it is not used.
    good_until: str = "vgr_parked_2"
    # Seconds of the recording in which this order is, if there is more than one.
    part: tuple[float, float] = (0.0, 1e9)
    note: str = ""


RECORDINGS = (
    Recording(f"{GIVEN}/TwoOrdersComplete", "B2", "red", part=(0, 205)),
    Recording(f"{GIVEN}/TwoOrdersComplete", "A3", "white", part=(205, 1e9)),
    Recording(f"{RECORDED}/order_white_20261130", "A1", "white"),
    Recording(f"{RECORDED}/order_blue_20261130", "C1", "blue", note="no camera"),
    Recording(f"{RUNS}/20261204_181457_white_live", "A1", "white"),
    Recording(f"{RUNS}/20261204_182542_red_live", "B1", "red"),
    Recording(
        f"{RUNS}/20261204_183750_blue_live",
        "C1",
        "blue",
        good_until="on_sld_belt",
        note="the piece got stuck behind the colour sensor; a hand moved it at 117, 123 and 136 s",
    ),
    Recording(f"{RECORDED}/errors/color_recognition_failure", "B3", "red"),
    Recording(
        f"{RECORDED}/errors/empty_buck_white",
        "A1",
        "white",
        good_until="container_at_gripper",
        note="the oven reports code 4",
    ),
    Recording(
        f"{RECORDED}/errors/sorting_line_error",
        "B1",
        "red",
        good_until="puck_in_oven",
        part=(300, 1e9),
        note="the second order in it; its slot is not known, column 1 by its time",
    ),
    Recording(
        f"{RECORDED}/errors/sorting_line_issue",
        "B1",
        "red",
        good_until="puck_in_oven",
        note="its slot is not known, column 1 by its time",
    ),
    Recording(
        f"{RECORDED}/order_blue_dropped_20261102",
        "C1",
        "blue",
        good_until="on_sld_belt",
        note="the sorting line gives up after 30 s",
    ),
)

# station, code, active, target
State = tuple[str, int, bool, str]
# What a station begins to report at each moment, in the order of the movement.
MOMENTS: tuple[tuple[str, Callable[[State], bool]], ...] = (
    ("hbw_start", lambda s: s[:3] == ("hbw", 2, False)),
    ("container_at_gripper", lambda s: s[:3] == ("hbw", 1, True)),
    ("puck_in_oven", lambda s: s[:3] == ("mpo", 2, True)),
    ("on_sld_belt", lambda s: s[:3] == ("sld", 2, True)),
    ("vgr_to_bin", lambda s: s[:3] == ("vgr", 2, False)),
    ("puck_from_bin", lambda s: s[0] == "vgr" and s[3] == "dso"),
    ("puck_delivered", lambda s: s[:2] == ("dso", 0)),
    ("vgr_parked_2", lambda s: s[:3] == ("vgr", 1, False)),
)


def moments_of(recording: Recording) -> dict[str, float] | None:
    """Moment -> seconds after the warehouse began; None if the recording is not here."""
    folder = REPO_ROOT / recording.folder
    if not (folder / "raw").is_dir() and not list(
        folder.glob("factory_station_state.*")
    ):
        return None
    # The raw capture has the time stamps of the factory unchanged.
    raw = folder / "raw"
    with contextlib.redirect_stderr(io.StringIO()):
        messages = load_dataset(
            raw if raw.is_dir() else folder, frozenset({"factory_station_state"})
        )
    zero = messages[0].ts
    last: dict[str, State] = {}
    begun: list[tuple[float, State]] = []
    for message in messages:
        time = (message.ts - zero) / 1000
        if not recording.part[0] <= time <= recording.part[1]:
            continue
        p = message.payload
        state = (p["station"], p["code"], bool(p["active"]), p.get("target") or "")
        if last.get(state[0]) not in (None, state):
            begun.append((time, state))
        last[state[0]] = state
    found: dict[str, float] = {}
    after = -1.0
    for name, test in MOMENTS:
        # The gripper goes to the bin after it was idle, so each moment is sought after the one before it.
        times = [time for time, state in begun if time >= after and test(state)]
        if not times:
            break
        found[name] = after = times[0]
        if name == recording.good_until:
            break
    return {name: time - found["hbw_start"] for name, time in found.items()}


def tag_leg(first: Leg, second: Leg) -> Leg:
    """Two legs as one: the moment at the tag reader is in no state."""
    return Leg(second.ends, first.low + second.low, first.high + second.high)


def main() -> int:
    plans = load_plans()
    measured = [(recording, moments_of(recording)) for recording in RECORDINGS]
    for recording, moments in measured:
        name = Path(recording.folder).name
        state = "not here" if moments is None else f"until {list(moments)[-1]}"
        print(f"{name:34s} {recording.slot} {recording.colour:6s} {state}", end="")
        print(f"  ({recording.note})" if recording.note else "")
    here = [(recording, moments) for recording, moments in measured if moments]

    def show(title: str, begins: str, leg: Leg, colour: str | None = None) -> None:
        times = []
        for recording, moments in here:
            if leg.ends not in moments or colour not in (None, recording.colour):
                continue
            time = moments[leg.ends] - moments[begins]
            if leg is FETCH:
                # The way to the slot is in the model; only what is more is measured.
                plan = plans[recording.slot][recording.colour]
                time -= plan.at(leg.ends) - plan.at(begins)
            times.append(time)
        spread = f"{statistics.pstdev(times):4.1f}" if len(times) > 1 else "   -"
        print(
            f"{title:42s} {leg.low:5.1f} .. {leg.high:4.1f}  mean {statistics.mean(times):5.1f}  "
            f"spread {spread}  {' '.join(f'{time:.1f}' for time in sorted(times))}"
        )

    print("\nseconds: limits in pace.py, then what was recorded")
    show("to the gripper, more than the model", "hbw_start", FETCH)
    show("gripper to oven", "container_at_gripper", TO_THE_BELT[0])
    show("oven and saw", "puck_in_oven", TO_THE_BELT[1])
    for colour, leg in SORTING.items():
        show(f"sorting, {colour}", "on_sld_belt", leg, colour)
    from_bin, tag, output, home = TO_THE_END
    show("gripper to the bin and down", "vgr_to_bin", from_bin)
    show("bin to delivery, with the tag", "puck_from_bin", tag_leg(tag, output))
    show("gripper home", "puck_delivered", home)
    return 0


if __name__ == "__main__":
    sys.exit(main())
