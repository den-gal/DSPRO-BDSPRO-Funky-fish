"""What an order changes, and when.

When each thing happens comes from the 3D model: orders.json has the moments of the
movement for every slot and colour, so a view that plays that movement shows what the stations report. How long the
factory takes from one to the next is in pace.py. What the stations report at each moment is read from
recordings of the real factory, which agree with each other in every step.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from factory_state.station import BUSY, IDLE, OCCUPIED, READY, StationState
from settings import REPO_ROOT

ORDERS_FILE = REPO_ROOT / "assets" / "factory_24v" / "timelines" / "orders.json"

# (moment of the movement, seconds after it, station, what it reports from then on). The seconds are those of the
# real factory, the mean of up to twelve recordings (experiments/step_times): there a station needs a while for what the
# model does at once. They also keep every state longer than the 2 s between two questions, so that each one is told.
STATION_STEPS: tuple[tuple[str, float, str, StationState], ...] = (
    ("hbw_start", 0.0, "hbw", StationState(BUSY)),
    ("vgr_start", 0.0, "vgr", StationState(BUSY)),
    ("container_out", 4.0, "hbw", StationState(BUSY, active=True)),
    ("container_at_gripper", 0.0, "hbw", StationState(READY, active=True)),
    ("container_at_gripper", 2.2, "mpo", StationState(BUSY)),
    ("container_at_gripper", 2.6, "hbw", StationState(BUSY)),
    ("container_at_gripper", 7.5, "vgr", StationState(BUSY, active=True, target="mpo")),
    ("puck_in_oven", 0.0, "mpo", StationState(BUSY, active=True)),
    ("hbw_parked", 2.0, "hbw", IDLE),
    ("vgr_leaves_oven", 0.0, "vgr", StationState(BUSY)),
    ("vgr_parked_1", 0.0, "vgr", IDLE),
    ("on_sld_belt", 0.0, "mpo", StationState(BUSY)),
    ("on_sld_belt", 0.0, "sld", StationState(BUSY, active=True)),
    ("on_sld_belt", 4.9, "mpo", IDLE),
    ("vgr_to_bin", 0.0, "vgr", StationState(BUSY)),
    ("vgr_to_bin", 2.3, "sld", StationState(READY, active=True)),
    ("puck_from_bin", 0.0, "sld", IDLE),
    ("puck_from_bin", 0.0, "vgr", StationState(BUSY, active=True, target="dso")),
    ("puck_delivered", 0.0, "dso", StationState(OCCUPIED, active=True)),
    ("puck_delivered", 1.8, "vgr", StationState(BUSY)),
    ("puck_delivered", 5.8, "dso", StationState(OCCUPIED)),
    ("vgr_parked_2", 0.0, "vgr", IDLE),
)
# The same for f/i/order. An order is ORDERED from its start.
ORDER_STEPS = (
    ("puck_in_oven", 0.4, "IN_PROCESS"),
    ("puck_delivered", 0.6, "SHIPPED"),
    ("puck_delivered", 4.7, "WAITING_FOR_ORDER"),
)
# The same for the slot in the rack.
SLOT_STEPS = (("container_out", 4.0, "out"), ("container_back", 2.0, "empty"))
# What the factory writes onto the tag of the piece: taken from the rack, baked, sawn, sorted, sent out.
# From the four recorded tags of complete orders, which agree within a second.
TAG_STEPS = (
    ("container_out", 3.6, 400),
    ("puck_in_oven", 10.2, 500),
    ("puck_in_oven", 36.4, 600),
    ("vgr_to_bin", -0.5, 700),
    ("puck_from_bin", -1.0, 800),
)
TAG_READ = "puck_leaves_nfc"


@dataclass(frozen=True)
class OrderPlan:
    """The order of one slot and one colour. All times in seconds of the movement after its start."""

    slot: str
    colour: str
    duration_s: float
    moments: dict[str, float]

    def at(self, moment: str) -> float:
        return self.moments[moment]


# Slot, colour.
Plans = dict[str, dict[str, OrderPlan]]


def load_plans(file: Path = ORDERS_FILE) -> Plans:
    """The plan of every order that the 3D model can show."""
    orders = json.loads(file.read_text())["orders"]
    return {
        slot: {
            colour: OrderPlan(slot, colour, order["duration"], order["moments"])
            for colour, order in colours.items()
        }
        for slot, colours in orders.items()
    }
