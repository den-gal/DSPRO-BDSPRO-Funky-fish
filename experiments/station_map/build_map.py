"""Turn labelled poses into a station map and pictures to check it by eye.

    uv run python -m experiments.station_map.build_map POSES_JSONL LABELS_JSONL [--out-dir DIR]

Writes station_map.json, stations.png (best frame per station) and sweep.png
(every pose laid out by pan and tilt), and prints NAMED_POSITIONS entries.
Nothing is trusted until a person has looked at stations.png.
"""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

from experiments.frame_labels import STATIONS, read_jsonl
from factory_io.camera.cam_frame import decode_cam_frame

TILE_SIZE = (320, 240)
CAPTION_HEIGHT = 14


def captioned_tile(data_uri: str, caption: str) -> Image.Image:
    tile = Image.new("RGB", (TILE_SIZE[0], TILE_SIZE[1] + CAPTION_HEIGHT), "black")
    tile.paste(decode_cam_frame(data_uri).convert("RGB").resize(TILE_SIZE), (0, CAPTION_HEIGHT))
    ImageDraw.Draw(tile).text((3, 1), caption, fill="white")
    return tile


def sheet(tiles: list[Image.Image], columns: int) -> Image.Image:
    width, height = tiles[0].size
    rows = (len(tiles) + columns - 1) // columns
    page = Image.new("RGB", (columns * width, rows * height), "black")
    for position, tile in enumerate(tiles):
        page.paste(tile, ((position % columns) * width, (position // columns) * height))
    return page


def build_map(poses_path: Path, labels_path: Path, out_dir: Path) -> None:
    poses = {pose.get("index", line): pose for line, pose in enumerate(read_jsonl(poses_path))}
    labels = list(read_jsonl(labels_path))

    station_map: dict[str, dict[str, object]] = {}
    for station in STATIONS:
        candidates = [label for label in labels if label["primary"] == station]
        if candidates:
            station_map[station] = max(candidates, key=lambda label: float(str(label["centred"])))

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "station_map.json").write_text(json.dumps(station_map, indent=2) + "\n")

    if station_map:
        station_tiles = [
            captioned_tile(
                str(poses[best["index"]]["data"]),
                f"{station_id}  pan {best['pan_deg']:+.0f} tilt {best['tilt_deg']:+.0f}  "
                f"centred {best['centred']}",
            )
            for station_id, best in station_map.items()
        ]
        sheet(station_tiles, columns=3).save(out_dir / "stations.png")

    # Top row = highest tilt, left column = lowest pan, like looking at the scene.
    def tilt_row(label: dict[str, object]) -> int:
        return round(float(str(label["tilt_deg"])) / 10)

    ordered = sorted(labels, key=lambda label: (-tilt_row(label), float(str(label["pan_deg"]))))
    tilt_rows = {tilt_row(label) for label in labels}
    columns = max(1, round(len(labels) / max(1, len(tilt_rows))))
    sweep_tiles = [
        captioned_tile(
            str(poses[label["index"]]["data"]),
            f"{label['primary']}  pan {label['pan_deg']:+.0f} tilt {label['tilt_deg']:+.0f}",
        )
        for label in ordered
    ]
    if sweep_tiles:
        sheet(sweep_tiles, columns).save(out_dir / "sweep.png")

    missing = [station for station in STATIONS if station not in station_map]
    print(f"found {len(station_map)} of {len(STATIONS)} stations; missing: {missing or 'none'}")
    print("Paste into NAMED_POSITIONS in factory_io/camera/ptu_position.py after checking stations.png:")
    for station_id, best in station_map.items():
        print(
            f'    "{station_id}": PtuPosition(pan_deg={best["pan_deg"]}, tilt_deg={best["tilt_deg"]}),'
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("poses", type=Path)
    parser.add_argument("labels", type=Path)
    parser.add_argument("--out-dir", type=Path, help="default: next to the labels file")
    args = parser.parse_args()
    build_map(args.poses, args.labels, args.out_dir or args.labels.parent)


if __name__ == "__main__":
    main()
