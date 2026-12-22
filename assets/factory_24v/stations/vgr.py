"""VGR: the vacuum gripper robot. Its signs, terminal strips and the wiring that moves with it: parts/signs.py and
parts/detail_vgr.py."""

import bpy

from stations.cad import Cad, Part


def _paint(part: Part, code: str) -> str | None:
    # Photos 1 to 3: axles, bushes, clips and the bracket at the front of the gripper head are black, not grey.
    if code == "666666":
        return "ft_black"
    # Photos 1 and 2: the sleeves at the ends of both worms are red.
    if part.article.startswith("zangenmutter"):
        return "ft_red"
    # Photo 3 and camera frame 475: between crown wheel and red pinion the shaft of both worms is black.
    if part.article.startswith("35112_ritzel") and code == "ff0000":
        return "ft_black"
    # The green socket of the 9 V encoder motor; the plugs of ours are drawn in detail_vgr.py.
    if part.article.startswith("135484_encodermotor") and code == "339933":
        return "ft_black"
    return None


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.station("VGR", factory, paint=_paint)
