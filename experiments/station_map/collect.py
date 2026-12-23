"""Step the real camera over a pan/tilt grid and record one frame per pose.

Needs the factory network and MOVES THE CAMERA. Run from the repo root:

    uv run python -m experiments.station_map.collect [grid options]

Output goes to runs/station_map/<time>_<label>_live/ (poses.jsonl, run.json).

Stop it with Ctrl-C: it finishes nothing further and sends no more commands.
Each output line has the "ts" and "data" of an i/cam message plus the pose
the position feed reported when the frame was taken.
"""

import argparse
import json
import time
from pathlib import Path

from factory_io.camera.cam_frame import CAM_TOPIC
from factory_io.camera.ptu_client import (
    COMMAND_GAP_S,
    generate_ts,
    read_ptu_position,
    read_topic_json,
    send_ptu,
    send_ptu_and_settle,
)
from factory_io.camera.ptu_position import PtuPosition, relative_moves_between
from factory_io.record.runs import new_run_dir, write_manifest

# About what one settled pose costs: the position feed lags a few seconds.
SECONDS_PER_POSE = 7


def grid_poses(
    pan_min: int, pan_max: int, pan_step: int, tilt_min: int, tilt_max: int, tilt_step: int
) -> list[PtuPosition]:
    """Row by row from the bottom, alternating pan direction to save travel."""
    poses: list[PtuPosition] = []
    pans = list(range(pan_min, pan_max + 1, pan_step))
    for row, tilt in enumerate(range(tilt_min, tilt_max + 1, tilt_step)):
        for pan in pans if row % 2 == 0 else reversed(pans):
            poses.append(PtuPosition(float(pan), float(tilt)))
    return poses


def go_to_and_settle(target: PtuPosition) -> PtuPosition:
    """Move to target and return the position the feed reports afterwards."""
    current = read_ptu_position()
    moves = relative_moves_between(current, target)
    if not moves:
        return current
    for cmd, degree in moves[:-1]:
        send_ptu(cmd, degree)
        time.sleep(COMMAND_GAP_S)
    last_cmd, last_degree = moves[-1]
    return send_ptu_and_settle(last_cmd, last_degree)


def collect(poses: list[PtuPosition], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w") as out:
        for index, target in enumerate(poses):
            reached = go_to_and_settle(target)
            frame = read_topic_json(CAM_TOPIC)
            pan, tilt = reached.to_units()
            record = {
                "index": index,
                "ts": frame["ts"],
                "target_pan_deg": target.pan_deg,
                "target_tilt_deg": target.tilt_deg,
                "pan": pan,
                "tilt": tilt,
                "pan_deg": round(reached.pan_deg, 2),
                "tilt_deg": round(reached.tilt_deg, 2),
                "data": frame["data"],
            }
            out.write(json.dumps(record) + "\n")
            out.flush()
            print(
                f"{index + 1:>3}/{len(poses)}  "
                f"pan {reached.pan_deg:+7.1f}  tilt {reached.tilt_deg:+7.1f}",
                flush=True,
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pan-min", type=int, default=-80)
    parser.add_argument("--pan-max", type=int, default=80)
    parser.add_argument("--pan-step", type=int, default=20)
    parser.add_argument("--tilt-min", type=int, default=-60)
    parser.add_argument("--tilt-max", type=int, default=30)
    parser.add_argument("--tilt-step", type=int, default=30)
    parser.add_argument("--label", default="sweep", help="short name used in the run directory")
    parser.add_argument("--yes", action="store_true", help="do not wait for Enter")
    args = parser.parse_args()

    poses = grid_poses(
        args.pan_min, args.pan_max, args.pan_step, args.tilt_min, args.tilt_max, args.tilt_step
    )
    unreachable = [pose for pose in poses if not pose.is_reachable()]
    if unreachable:
        parser.error(f"{len(unreachable)} poses are outside the axis limits, e.g. {unreachable[0]}")
    run_dir = new_run_dir("station_map", args.label, "live")
    out_path = run_dir / "poses.jsonl"
    grid = {
        name: getattr(args, name)
        for name in ("pan_min", "pan_max", "pan_step", "tilt_min", "tilt_max", "tilt_step")
    }

    minutes = len(poses) * SECONDS_PER_POSE / 60
    print(f"{len(poses)} poses, about {minutes:.0f} min, camera will move. Output: {out_path}")
    if not args.yes:
        input("Press Enter to start, Ctrl-C to cancel: ")

    started = generate_ts()
    end_reason = "completed"
    try:
        collect(poses, out_path)
    except KeyboardInterrupt:
        end_reason = "stopped by Ctrl-C"
        print("stopped; no further commands sent, camera left where it is")
    else:
        send_ptu("home", None)
        print("done, camera sent home")
    details: dict[str, object] = {
        "label": args.label,
        "grid": grid,
        "poses_planned": len(poses),
        "started": started,
        "ended": generate_ts(),
        "end_reason": end_reason,
    }
    write_manifest(run_dir, "station_map", "live", details)


if __name__ == "__main__":
    main()
