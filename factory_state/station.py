"""What a station reports on f/i/state/NAME."""

from dataclasses import dataclass

# Code 0 comes from the two delivery stations only, while a piece lies there.
OCCUPIED, READY, BUSY = 0, 1, 2

# The names in the topics: delivery in and out, warehouse, sorting line, oven with saw, gripper.
# In the order in which the real factory reports them. The camera has no such topic.
STATIONS = ("dsi", "dso", "hbw", "sld", "mpo", "vgr")


@dataclass(frozen=True)
class StationState:
    code: int = READY
    # The station has the piece of the order. It does not say that something moves.
    active: bool = False
    # Where the gripper takes the piece; the other stations have none.
    target: str = ""


IDLE = StationState()
