"""Print sheets of AprilTags (family 36h11) for the capture at the factory.

    uv run --with opencv-python-headless --with matplotlib \
        python assets/factory_24v/tools/make_apriltags.py [OUT.pdf] [--preview DIR]

Pages 1 to 5 stay whole and are taped to the table: six tags of 60 mm each,
at a pitch that is known from the print (PITCH_LARGE), so nobody measures
between them. Page 6 is cut up: twelve tags of 35 mm for the tray and the
station plates. Every page has a 100 mm line to check the print scale.

The size of a tag is the edge of its black square (8 cells). The white
margin of one cell around it belongs to the tag: the detector needs it.
"""

import argparse
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages

A4 = (210.0, 297.0)
MM_PER_INCH = 25.4
CELLS = 8  # 6 x 6 data bits and the black border
# A raster with hard edges at an exact extent: 100 pixels per cell keeps the
# edges sharp in any viewer, while the extent, not the pixels, sets the size.
PIXELS_PER_CELL = 100

LARGE_SIZE = 60.0
LARGE_CENTRES = [(x, y) for y in (240.0, 150.0, 60.0) for x in (57.5, 152.5)]
PITCH_LARGE = (95.0, 90.0)
LARGE_SHEETS = 5

SMALL_SIZE = 35.0
SMALL_CENTRES = [
    (x, y) for y in (250.0, 188.0, 126.0, 64.0) for x in (45.0, 105.0, 165.0)
]
SMALL_BOX = (60.0, 62.0)

DICTIONARY = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)


def tag_image(tag_id: int) -> np.ndarray:
    bits = cv2.aruco.generateImageMarker(DICTIONARY, tag_id, CELLS)
    return np.kron(bits, np.ones((PIXELS_PER_CELL, PIXELS_PER_CELL), dtype=np.uint8))


def new_page() -> tuple[plt.Figure, plt.Axes]:
    figure = plt.figure(figsize=(A4[0] / MM_PER_INCH, A4[1] / MM_PER_INCH))
    axes = figure.add_axes((0, 0, 1, 1))
    axes.set_xlim(0, A4[0])
    axes.set_ylim(0, A4[1])
    axes.set_aspect("equal")
    axes.axis("off")
    return figure, axes


def draw_tag(
    axes: plt.Axes,
    tag_id: int,
    centre: tuple[float, float],
    size: float,
    label_gap: float,
) -> None:
    x, y = centre
    half = size / 2
    axes.imshow(
        tag_image(tag_id),
        cmap="gray",
        vmin=0,
        vmax=255,
        extent=(x - half, x + half, y - half, y + half),
        interpolation="none",
        zorder=2,
    )
    axes.text(
        x,
        y - half - label_gap,
        f"36h11  ID {tag_id}",
        ha="center",
        va="top",
        fontsize=8,
        family="monospace",
    )


def draw_scale(axes: plt.Axes, y: float) -> None:
    left = (A4[0] - 100.0) / 2
    axes.plot([left, left + 100.0], [y, y], color="black", linewidth=0.6)
    for tick in range(0, 101, 10):
        axes.plot(
            [left + tick, left + tick],
            [y, y + (3.0 if tick % 50 == 0 else 1.5)],
            color="black",
            linewidth=0.6,
        )
    axes.text(left + 104.0, y, "100 mm: measure it", ha="left", va="center", fontsize=7)


def large_sheet(sheet: int) -> plt.Figure:
    figure, axes = new_page()
    first = sheet * len(LARGE_CENTRES)
    for offset, centre in enumerate(LARGE_CENTRES):
        draw_tag(axes, first + offset, centre, LARGE_SIZE, label_gap=10.0)
    axes.text(
        A4[0] / 2,
        287.0,
        f"Sheet {sheet + 1} of {LARGE_SHEETS}: do not cut, tape flat to the table.  Print at 100 %.\n"
        f"Black square {LARGE_SIZE:.0f} mm, centre to centre {PITCH_LARGE[0]:.0f} mm across, {PITCH_LARGE[1]:.0f} mm down.",
        ha="center",
        va="center",
        fontsize=8,
    )
    draw_scale(axes, 10.0)
    return figure


def small_sheet(first: int) -> plt.Figure:
    figure, axes = new_page()
    for offset, (x, y) in enumerate(SMALL_CENTRES):
        draw_tag(axes, first + offset, (x, y), SMALL_SIZE, label_gap=6.0)
        box_x, box_y = SMALL_BOX[0] / 2, SMALL_BOX[1] / 2
        axes.plot(
            [x - box_x, x + box_x, x + box_x, x - box_x, x - box_x],
            [y - box_y, y - box_y, y + box_y, y + box_y, y - box_y],
            color="0.6",
            linewidth=0.4,
            linestyle=(0, (4, 4)),
            zorder=1,
        )
    axes.text(
        A4[0] / 2,
        289.0,
        f"Cut along the dashed lines, stick each tag on card.  Print at 100 %.  Black square {SMALL_SIZE:.0f} mm.",
        ha="center",
        va="center",
        fontsize=8,
    )
    draw_scale(axes, 14.0)
    return figure


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Print sheets of AprilTags (family 36h11)."
    )
    parser.add_argument(
        "out",
        type=Path,
        nargs="?",
        default=Path("docs/factory_model/apriltags_36h11.pdf"),
    )
    parser.add_argument(
        "--preview", type=Path, help="directory for one PNG per page (default: none)"
    )
    args = parser.parse_args()

    pages = [large_sheet(sheet) for sheet in range(LARGE_SHEETS)]
    pages.append(small_sheet(first=LARGE_SHEETS * len(LARGE_CENTRES)))
    with PdfPages(args.out) as pdf:
        for number, figure in enumerate(pages, start=1):
            pdf.savefig(figure)
            if args.preview:
                args.preview.mkdir(parents=True, exist_ok=True)
                figure.savefig(args.preview / f"page_{number}.png", dpi=150)
            plt.close(figure)
    print(f"{args.out}: {len(pages)} pages")


if __name__ == "__main__":
    main()
