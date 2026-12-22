"""Write all timelines that are made by a script; run it after every build of the parts.

    uv run python assets/factory_24v/timelines/make_orders.py

- orders.json: an order for every slot of the warehouse and every colour of the puck, which the page joins into
  a queue (factory_io/camera/page/orders.js). A slot and a colour always give the same order.
- demo.json: the order of slot A1 alone.
- NAME.json for each recorded set that has a file in observed/ (from_recording.py).

docs/factory_model/animation.md describes the files.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from from_recording import from_recording
from glb import JOINTS_FILE, PARTS_DIR, REPO_ROOT, Model, digest
from order import MM, PUCK_HEIGHT_MM, order, stand
from timeline import TIMELINES_DIR

DEMO = ("A1", "white")

# Where the delivered pucks go when the next order begins: a row on the grey board to the right of the delivery
# station, in front of the sorting line, and then on top of each other. Further right is the type plate.
# x of each place and z of the row, mm.
SHELF_X_MM, SHELF_Z_MM, SHELF_LAYERS = (300.0, 328.0, 356.0), 347.0, 3


def names_of(poses: dict, prefix: str) -> list[str]:
    """What comes after prefix in the names of the poses: the slots of slot_..., the colours of eject_..."""
    return [name.removeprefix(prefix) for name in poses if name.startswith(prefix)]


def shelf(model: Model, pucks: int) -> dict:
    """The places for all delivered pucks but the last, which stays at the output. Fails if one is not free."""
    everything = tuple(name for name, parent in model.parent.items() if parent is None)
    places = []
    for x in SHELF_X_MM:
        board = model.top(["BASE"], {}, x / MM, SHELF_Z_MM / MM)
        highest = stand(model, everything, (), x / MM, SHELF_Z_MM / MM)
        if highest - board > 0.001:
            raise ValueError(
                f"the place for delivered pucks at x {x:.0f}, z {SHELF_Z_MM:.0f} is not free"
            )
        places.append([x, round(highest * MM, 1), SHELF_Z_MM])
    layers = [
        [x, y + layer * PUCK_HEIGHT_MM, z]
        for layer in range(SHELF_LAYERS)
        for x, y, z in places
    ]
    return {"holder": "BASE", "places_mm": layers[: pucks - 1]}


def orders_text(
    note: str, made_from: str, shelf_places: dict, orders: dict[str, dict[str, dict]]
) -> str:
    """JSON with one line for each order: 27 orders with one line for each key would be 30 000 lines."""
    head = json.dumps(
        {"note": note, "made_from": made_from, "shelf": shelf_places}, indent=1
    ).removesuffix("\n}")
    slots = [
        f'  "{slot}": {{\n'
        + ",\n".join(
            f'   "{colour}": {json.dumps(one, separators=(",", ":"))}'
            for colour, one in colours.items()
        )
        + "\n  }"
        for slot, colours in orders.items()
    ]
    return head + ',\n "orders": {\n' + ",\n".join(slots) + "\n }\n}\n"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--parts-dir", type=Path, default=PARTS_DIR, help="part files of build.py"
    )
    parser.add_argument(
        "--joints", type=Path, default=JOINTS_FILE, help="joints.json of the same build"
    )
    parser.add_argument(
        "--out", type=Path, default=TIMELINES_DIR, help="folder (default: %(default)s)"
    )
    args = parser.parse_args()
    joints = json.loads(args.joints.read_text())
    model = Model(args.parts_dir, joints["joints"])
    made_from = digest(args.parts_dir, args.joints)
    args.out.mkdir(parents=True, exist_ok=True)

    orders: dict[str, dict[str, dict]] = {}
    slots = names_of(joints["poses"]["HBW"], "slot_")
    colours = names_of(joints["poses"]["SLD"], "eject_")
    for slot in slots:
        timelines = {colour: order(model, joints, slot, colour) for colour in colours}
        orders[slot] = {
            # The moments are for factory_state/, which says what each station reports during an order.
            colour: timeline.scene() | {"moments": timeline.marks}
            for colour, timeline in timelines.items()
        }
        print(
            f"{slot}: {', '.join(f'{colour} {timeline.end:.1f} s' for colour, timeline in timelines.items())}"
        )
    note = "An order for each slot and colour, made by make_orders.py. Speeds: joints.json. The baking time is plausible, not measured."
    (args.out / "orders.json").write_text(
        orders_text(note, made_from, shelf(model, len(slots)), orders)
    )

    slot, colour = DEMO
    note = f"The order of slot {slot}, made by make_orders.py. Speeds: joints.json. The baking time is plausible, not measured."
    demo = {
        "name": "demo",
        "note": note,
        "made_from": made_from,
        **orders[slot][colour],
    }
    (args.out / "demo.json").write_text(json.dumps(demo, indent=1) + "\n")

    for observed in sorted((TIMELINES_DIR / "observed").glob("*.json")):
        dataset = REPO_ROOT / "datasets" / "recorded" / observed.stem
        document = from_recording(model, joints, dataset, observed)
        document["made_from"] = made_from
        (args.out / observed.name).write_text(json.dumps(document, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
