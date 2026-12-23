"""Turn a vendor STEP file into a glTF part for the factory model.

This is a plain Python script, not a Blender script:

    uv run --no-project --with cadquery python assets/factory_24v/step_to_glb.py \
        IN.step OUT.glb [--tolerance 0.1] [--angle 20] [--colour-by-face]

It reads the STEP file as an assembly (XDE), keeps the names of the parts
and their colours, tessellates every solid with a chord tolerance in
millimetres and writes glTF binary in metres with Y up, as glTF wants. It
prints the number of triangles (as drawn, every instance counted) and the
bounding box in millimetres in the frame of the STEP file.

Why OCP (the OpenCASCADE binding that cadquery installs) and not cadquery,
build123d or FreeCAD: cadquery's own importStep() returns bare shapes and
drops the XDE document, so names and colours are gone; FreeCAD would keep
them but needs nix and a GUI-free document dance. The XDE reader and the
glTF writer of OpenCASCADE (RWGltf_CafWriter) work on the same document,
keep the assembly tree (a part the file references several times becomes
one mesh shared by several nodes) and convert units and axes themselves, so
this script only has to choose the tessellation and the colours.

Output frame: the origin and the axes of the STEP file are kept, only
turned from Z up to Y up and scaled to metres, so a point (X, Y, Z) mm of
the STEP file lands at (X, Z, -Y) / 1000 in the glTF file. Vendor files put
their origin where the vendor likes (Siemens ET 200SP: lower left corner of
the housing on the mounting plane, X along the rail, rail centreline at
Y = 55.9 mm; TE connectors: the footprint centre on the board plane); the
bounding box this script prints tells the factory build where to place the
part. assemble.py turns glTF axes back to the Z-up frame of the factory
when it loads a part.

Colours: by default every part gets one colour, the one that covers the
largest visible area, because a web page draws a primitive per colour.
Vendor files that print text and symbols as coloured faces (Siemens: white
lettering, type patches, light terminal boxes) need --colour-by-face, which
keeps the colours of the faces; faces of one colour still share one
primitive, so a Siemens module stays at 6 to 9 primitives.
"""

import argparse
import json
import math
import struct
import sys
import time
from pathlib import Path

from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.Message import Message_ProgressRange
from OCP.Quantity import Quantity_ColorRGBA
from OCP.RWGltf import RWGltf_CafWriter
from OCP.RWMesh import RWMesh_CoordinateSystem, RWMesh_NameFormat
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_AsciiString, TCollection_ExtendedString
from OCP.TColStd import TColStd_IndexedDataMapOfStringString
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_FACE
from OCP.TopExp import TopExp
from OCP.TopTools import TopTools_IndexedMapOfShape
from OCP.XCAFDoc import XCAFDoc_ColorTool, XCAFDoc_ColorType, XCAFDoc_DocumentTool, XCAFDoc_LengthUnit, XCAFDoc_ShapeTool

COLOUR_KINDS = (XCAFDoc_ColorType.XCAFDoc_ColorGen, XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorCurv)


def read_step(path: Path) -> TDocStd_Document:
    doc = TDocStd_Document(TCollection_ExtendedString("BinXCAF"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    reader.SetColorMode(True)
    reader.SetLayerMode(False)
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        sys.exit(f"step_to_glb: cannot read {path}")
    if not reader.Transfer(doc, Message_ProgressRange()):
        sys.exit(f"step_to_glb: no shapes in {path}")
    return doc


def metres_per_unit(doc: TDocStd_Document) -> float:
    # The reader converts every file to the unit of the document, whatever the file declares (inch files exist), so
    # the document is the only reliable source. Read its attribute: the binding drops the double of GetLengthUnit.
    unit = XCAFDoc_LengthUnit()
    if doc.Main().Root().FindAttribute(XCAFDoc_LengthUnit.GetID_s(), unit):
        return unit.GetUnitValue()
    return 0.001


def labels(sequence: TDF_LabelSequence) -> list[TDF_Label]:
    return [sequence.Value(index) for index in range(1, sequence.Length() + 1)]


def part_labels(shapes: XCAFDoc_ShapeTool) -> list[TDF_Label]:
    every = TDF_LabelSequence()
    shapes.GetShapes(every)
    return [label for label in labels(every) if XCAFDoc_ShapeTool.IsSimpleShape_s(label) and not XCAFDoc_ShapeTool.IsReference_s(label)]


def own_colour(label: TDF_Label) -> Quantity_ColorRGBA | None:
    colour = Quantity_ColorRGBA()
    for kind in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
        if XCAFDoc_ColorTool.GetColor_s(label, kind, colour):
            return colour
    return None


def area(shape) -> float:
    properties = GProp_GProps()
    BRepGProp.SurfaceProperties_s(shape, properties)
    return properties.Mass()


def visible_colour(part: TDF_Label, subs: list[TDF_Label], part_colour: Quantity_ColorRGBA | None) -> Quantity_ColorRGBA | None:
    """The colour that covers most of the surface a viewer sees.

    The part colour alone is not it: NX writes a default part colour (Siemens files: orange) and overrides it on
    every face, so it is never seen. A face shows its own colour, else the colour of the shell or solid that holds
    it, else the part colour.
    """
    faces = TopTools_IndexedMapOfShape()
    TopExp.MapShapes_s(XCAFDoc_ShapeTool.GetShape_s(part), TopAbs_FACE, faces)
    face_colour: dict[int, Quantity_ColorRGBA] = {}
    container_colour: dict[int, Quantity_ColorRGBA] = {}
    for sub in subs:
        colour = own_colour(sub)
        if colour is None:
            continue
        shape = XCAFDoc_ShapeTool.GetShape_s(sub)
        if shape.ShapeType() == TopAbs_FACE:
            face_colour[faces.FindIndex(shape)] = colour
            continue
        held = TopTools_IndexedMapOfShape()
        TopExp.MapShapes_s(shape, TopAbs_FACE, held)
        for index in range(1, held.Extent() + 1):
            container_colour.setdefault(faces.FindIndex(held.FindKey(index)), colour)
    votes: dict[tuple[float, ...], tuple[float, Quantity_ColorRGBA]] = {}
    for index in range(1, faces.Extent() + 1):
        colour = face_colour.get(index) or container_colour.get(index) or part_colour
        if colour is None:
            continue
        rgb = colour.GetRGB()
        key = (round(rgb.Red(), 3), round(rgb.Green(), 3), round(rgb.Blue(), 3), round(colour.Alpha(), 3))
        votes[key] = (votes.get(key, (0.0, colour))[0] + area(faces.FindKey(index)), colour)
    return max(votes.values(), key=lambda vote: vote[0])[1] if votes else part_colour


def one_colour_per_part(doc: TDocStd_Document) -> None:
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    colours = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for part in part_labels(shapes):
        sub_sequence = TDF_LabelSequence()
        XCAFDoc_ShapeTool.GetSubShapes_s(part, sub_sequence)
        subs = labels(sub_sequence)
        if not subs:
            continue
        chosen = visible_colour(part, subs, own_colour(part))
        for sub in subs:
            for kind in COLOUR_KINDS:
                colours.UnSetColor(sub, kind)
        if chosen is not None:
            colours.SetColor(part, chosen, XCAFDoc_ColorType.XCAFDoc_ColorSurf)


def tessellate(doc: TDocStd_Document, tolerance_mm: float, angle_deg: float) -> Bnd_Box:
    """Mesh every free shape and return the box of the whole file in document units."""
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    free = TDF_LabelSequence()
    shapes.GetFreeShapes(free)
    unit_mm = metres_per_unit(doc) * 1000.0
    box = Bnd_Box()
    for label in labels(free):
        shape = XCAFDoc_ShapeTool.GetShape_s(label)
        # The tolerance is given in mm so it means the same for every file; the mesher works in document units.
        BRepMesh_IncrementalMesh(shape, tolerance_mm / unit_mm, False, math.radians(angle_deg), True)
        # From the triangles and without the shape tolerance: vendor tolerances of 0.01 to 0.1 mm would grow the box.
        BRepBndLib.AddOptimal_s(shape, box, True, False)
    return box


def triangle_counts(glb: Path) -> tuple[int, int, int, int]:
    """Triangles as drawn (every instance), triangles stored, meshes and primitives, read back from the written file."""
    data = glb.read_bytes()
    length = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20 : 20 + length])
    meshes = gltf.get("meshes", [])
    per_mesh = [sum(gltf["accessors"][primitive["indices"]]["count"] // 3 for primitive in mesh["primitives"]) for mesh in meshes]
    drawn = sum(per_mesh[node["mesh"]] for node in gltf.get("nodes", []) if "mesh" in node)
    return drawn, sum(per_mesh), len(meshes), sum(len(mesh["primitives"]) for mesh in meshes)


def write_glb(doc: TDocStd_Document, out: Path) -> None:
    writer = RWGltf_CafWriter(TCollection_AsciiString(str(out)), True)
    converter = writer.ChangeCoordinateSystemConverter()
    converter.SetInputLengthUnit(metres_per_unit(doc))
    converter.SetInputCoordinateSystem(RWMesh_CoordinateSystem.RWMesh_CoordinateSystem_Zup)
    # Instance names in vendor files are mostly generated ("NAUO12"); product names say what a part is.
    writer.SetNodeNameFormat(RWMesh_NameFormat.RWMesh_NameFormat_ProductOrInstance)
    writer.SetMeshNameFormat(RWMesh_NameFormat.RWMesh_NameFormat_Product)
    # One primitive per colour of a part instead of one per face: a 2000-face terminal block is then 1 to 3 draw calls.
    writer.SetMergeFaces(True)
    writer.SetParallel(True)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not writer.Perform(doc, TColStd_IndexedDataMapOfStringString(), Message_ProgressRange()):
        sys.exit(f"step_to_glb: cannot write {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", type=Path)
    parser.add_argument("glb", type=Path)
    parser.add_argument("--tolerance", type=float, default=0.1, help="chord tolerance in mm (default: %(default)s); 0.1 hides facets at 1 m viewing distance")
    parser.add_argument("--angle", type=float, default=20.0, help="angular tolerance in degrees (default: %(default)s); bounds facets on small radii the chord tolerance lets through")
    parser.add_argument("--colour-by-face", action="store_true", help="keep the colours of single faces instead of one colour per part")
    args = parser.parse_args()

    start = time.monotonic()
    doc = read_step(args.step)
    read_s = time.monotonic() - start
    if not args.colour_by_face:
        one_colour_per_part(doc)
    box = tessellate(doc, args.tolerance, args.angle)
    mesh_s = time.monotonic() - start - read_s
    write_glb(doc, args.glb)
    total_s = time.monotonic() - start
    drawn, stored, meshes, primitives = triangle_counts(args.glb)

    unit_mm = metres_per_unit(doc) * 1000.0
    low = [value * unit_mm for value in box.CornerMin().Coord()]
    high = [value * unit_mm for value in box.CornerMax().Coord()]
    size = [h - l for l, h in zip(low, high)]
    print(f"STEP {args.step.name}: read {read_s:.1f} s, mesh {mesh_s:.1f} s, total {total_s:.1f} s")
    print(f"TRIANGLES drawn {drawn}, stored {stored}; meshes {meshes}, primitives {primitives}")
    print("BOX mm (STEP frame, Z up) min " + " ".join(f"{v:.2f}" for v in low) + " max " + " ".join(f"{v:.2f}" for v in high) + " size " + " x ".join(f"{v:.2f}" for v in size))
    print(f"GLB {args.glb} {args.glb.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
