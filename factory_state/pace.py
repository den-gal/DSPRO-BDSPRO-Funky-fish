"""How long the real factory takes for each part of an order.

The 3D model has the movement, but it moves faster than the factory. So its time is stretched, leg
by leg, to what was measured. experiments/step_times/measure.py prints every measurement behind these numbers.

What the recordings show: the factory repeats itself. On four tags, which have exact times, the way from the
rack to the end of the oven took 46.7 to 47.0 s. The states scatter by a second or two
only because they are asked every 2 s. The one thing that varies is the sorting.
"""

import bisect
import random
from dataclasses import dataclass

from factory_state.order_plan import OrderPlan


@dataclass(frozen=True)
class Leg:
    """The way from the moment before to this one, in seconds; low and high are the limits of what was measured."""

    ends: str
    low: float
    high: float


# The crane needs longer for a far slot. The model knows by how much; the factory needs this much more for each.
FETCH = Leg("container_at_gripper", 2.7, 3.3)
# From the container to the bin it is the same for all slots. Twelve recordings, in a few only a part is of use. The
# limits are narrower than the scatter of the states, which is mostly that of the polling.
TO_THE_BELT = (Leg("puck_in_oven", 24.3, 24.8), Leg("on_sld_belt", 41.2, 41.9))
# The bins are one behind the other. White three times, red three times, blue only once: in the other two blue
# orders the piece did not get to its bin. Then the sorting line gives up after 30 s; that is no normal order.
SORTING = {
    "white": Leg("vgr_to_bin", 4.2, 6.4),
    "red": Leg("vgr_to_bin", 6.8, 13.7),
    "blue": Leg("vgr_to_bin", 15.0, 17.5),
}
# In the two orders of 2026-09-30 the way from the bin to the delivery took 44 and 51 s, in six later ones 35 to
# 39. These are the later ones.
TO_THE_END = (
    Leg("puck_from_bin", 17.6, 18.2),
    Leg("puck_leaves_nfc", 23.3, 25.2),
    Leg("puck_delivered", 13.1, 13.4),
    Leg("vgr_parked_2", 10.4, 11.2),
)


@dataclass(frozen=True)
class Pace:
    """The time of one order: seconds of the movement (plan) against seconds of the factory (real)."""

    plan_s: tuple[float, ...]
    real_s: tuple[float, ...]

    @classmethod
    def of(cls, plan: OrderPlan, rng: random.Random | None = None) -> Pace:
        """An order as the factory makes it: a usual one, or with rng one that varies as the real ones do."""

        def seconds(leg: Leg) -> float:
            if rng is None:
                return (leg.low + leg.high) / 2
            return rng.uniform(leg.low, leg.high)

        begin = plan.at("hbw_start")
        plan_s, real_s = [0.0, begin], [0.0, begin]

        def add(moment: float, takes_s: float) -> None:
            plan_s.append(moment)
            real_s.append(real_s[-1] + takes_s)

        fetched = plan.at(FETCH.ends)
        add(fetched, fetched - begin + seconds(FETCH))
        for leg in (*TO_THE_BELT, SORTING[plan.colour], *TO_THE_END):
            add(plan.at(leg.ends), seconds(leg))
        add(plan.duration_s, plan.duration_s - plan_s[-1])
        return cls(tuple(plan_s), tuple(real_s))

    @property
    def duration_s(self) -> float:
        return self.real_s[-1]

    def real(self, plan_s: float) -> float:
        """When the movement is at plan_s."""
        return _between(plan_s, self.plan_s, self.real_s)

    def plan(self, real_s: float) -> float:
        """Where the movement is after real_s."""
        return _between(real_s, self.real_s, self.plan_s)

    def rate(self, real_s: float) -> float:
        """How fast the movement goes then: 1 is the speed of the model, 0 is standing still."""
        if not 0 <= real_s < self.duration_s:
            return 0.0
        i = bisect.bisect_right(self.real_s, real_s)
        return (self.plan_s[i] - self.plan_s[i - 1]) / (
            self.real_s[i] - self.real_s[i - 1]
        )


def _between(x: float, xs: tuple[float, ...], ys: tuple[float, ...]) -> float:
    """y at x on straight lines through the points, and the first or last y beyond them."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect.bisect_right(xs, x)
    share = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
    return ys[i - 1] + share * (ys[i] - ys[i - 1])
