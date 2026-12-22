"""VGR: the vacuum gripper robot. Its signs, terminal strips and the wiring that moves with it: parts/signs.py and
parts/detail_vgr.py."""

import bpy

from stations.cad import Cad, Part

# (part of the article, CAD colour or None for all, colour)
PAINT = (
    # Photos 1 and 2: the sleeves at the ends of both worms are red.
    ("zangenmutter", None, "ft_red"),
    # Photo 3 and camera frame 475: between crown wheel and red pinion the shaft of both worms is black.
    ("35112_ritzel", "ff0000", "ft_black"),
    # The green socket of the 9 V encoder motor; the plugs of ours are drawn in detail_vgr.py.
    ("135484_encodermotor", "339933", "ft_black"),
)


def _paint(part: Part, code: str) -> str | None:
    return next((colour for article, of, colour in PAINT if part.article.startswith(article) and of in (None, code)), None)


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.must_match(articles_with=[article for article, _, _ in PAINT])
    cad.station("VGR", factory, paint=_paint)
