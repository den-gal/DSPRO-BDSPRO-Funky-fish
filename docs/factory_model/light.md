# The light on the web page

The page shows the factory in the light of the lab in which photos 1 to 3 were taken. A browser cannot trace that
light while somebody turns the model. So Blender traces it once, and the web parts carry the result.

```
assets/factory_24v/optimise.sh            from the repo root; --draft for a quick look
```

It reads `factory_models/factory_24v/parts/` and writes `factory_models/factory_24v/parts_web/`: the same names, and
`light.glb` for the room. Run it after every `build.py`. A run that broke off goes on where it was.

How long it takes depends on what has changed:

| Change | Command | Time |
|---|---|---|
| Shape, or the room | `optimise.sh` | one and a half hours; `--draft` ten minutes, for a look |
| Some colours, a little | `optimise.sh --keep-light` | four minutes |
| The tables for the surface (`SHINE`, `HAZE` and so on, see below) | `optimise.sh` | four minutes |

A colour throws light on its neighbours, so strictly each new one needs all the light again. `--keep-light` takes the light that the
colours of the last run gave. That is right for a colour that was a little off, and wrong for a red wall that becomes white. It
stops if more than colours has changed.

## What is traced and what is worked out

| Part of a pixel | Where it comes from |
|---|---|
| Light on matt plastic, with shadows and light from neighbours | traced by Cycles, one value in each corner of the mesh |
| Shadows of the lamp while nothing moves | drawn by the page, one place of the lamp after the other, on top of the traced light |
| Shadow of crane and gripper once they move | drawn by the page from four pictures of the depth, one for each section of the lamp |
| Light on a thing that moves | read from a grid of places ("probes"), at each the light from six sides |
| Light of the small lamps of the light barriers | traced on what stands still; on belts and pucks worked out in each pixel, or a bright spot would travel with the belt |
| The lamp in glossy plastic and metal | worked out in each pixel; how much of the lamp can be seen from there was traced |
| Ceiling and walls in glossy plastic and metal | a picture of the room, blurred in steps for rougher surfaces |
| Neighbours in glossy plastic and metal | a walk along the mirror ray through a grid that knows how far the next surface is |

The page looks the same whether a thing stands still or moves: each moving corner keeps the ratio between its traced
light and that of the grid, so at rest the result is the traced one. Pucks are the exception: they are traced between the walls
of their container, and that shadow must not go with them, so they take the light of the grid alone.

## The room

`assets/factory_24v/light.json` describes it: one strip lamp under a low, dim ceiling, dim walls, and pieces of ground
around the case. Blender lights the model with this file and the page draws its mirror picture from it, so the two cannot
differ. Radiance 1 is white paper in the photos.

**One lamp, not panels.** The lamp is 7 cm wide and nearly 6 m long, 1.67 m above the underside of the case. The bright
spots on flat glossy faces point back to one straight line in all three photos. That also explains the shadows: sharp across
this line, long and soft along it.

The rest of the ceiling has one brightness. The left wall is four times as bright as the others: faces that look to the left
get 1.5 times the light in all three photos, and the wall there is white and near. The faces `ground*` are what lay around the
real factory. They send light and are seen in mirrors, but nobody sees them: the model stands alone, without desk and lab.

The small lamps of the light barriers come from the model: whatever has the colour `led_white` (`BEAM` in `light.py`). LEDs and
displays glow, but light nothing.

The strip lamp is cut into four sections with about the same light each (`cuts`). Each corner keeps how much of each section it
sees. With that the page knows where the lamp may shine in a mirror.

## From light to a picture

Everything in the scene is plain light, which adds up. The last step turns it into the colours of a screen with the curve
of the phone (`tone.js`): deep shadows, and highlights that run softly into white. The curve was fitted to photos 1 to 3
together with the colours. So **a colour of `kit.PALETTE` only looks right with this light and this curve**.

Two things that a phone does to its photos come on top (`picture.js`). Its lens spreads a thousandth of the light over a
few pixels (`GLOW`): one sees it only around the small lamps, which are a thousand times brighter than white paper. And it
makes its photos crisp (`CRISP`), a little.

## While nothing moves

The light in the corners cannot show the edge of a shadow: the corners are too far apart. So once the picture stands still
the page adds up 64 drawings (`picture.js`, `still_shadows.js`):

- Each drawing takes one of 64 parts of the lamp with the same light, and a picture of the depth as seen from there.
- It adds what this part gives here and now, and takes away what the corners say that it gives. The mean of all drawings
  is the traced light with true shadows. Where the traced value was off, the difference is off as well, and both cancel out.
- Each pixel looks to a place of its own in this part of the lamp, and follows the way up to it in the picture of the
  depth. Else 64 hard shadows would lie side by side.
- Each drawing is shifted by a part of a pixel. The shifts must have no step in common with the order of the lamp parts,
  or thin bright rods show dots.

A drawing takes longer than a frame may, so the still picture grows over a few seconds. It starts from the last frame of
the motion.

## While something moves

The graphics card decides how fast that is, not the script: the page makes few and large drawings, but each pixel is much
work. These things keep it fast, and none of them can be seen:

- **Depth first** (`picture.js`): the page draws the depth of everything, and then works out only what is in front.
- **Coarse meshes** (`coarse.js`): each mesh has a second set of triangles with half as many, up to 0.5 mm off. It is drawn
  where a pixel is larger than that. Lines shorter than 3 pixels are left out.
- **No waste** (`pack.mjs`): the light needs small triangles only until it is known where it bends. Then a third of them go.

If eight frames in a row still take longer than 50 ms, the page leaves out something that can be seen
(`effort.js`): first pixels, at last the neighbours in glossy surfaces. It takes it back when the computer has time again.
Under **Display** in the panel, "Always full" forbids that, and `quality=full` in the address does the same.

## How a surface looks

The list of colours that a material carries has more than a colour. All of it is set in `kit.py`:

| Value | Table | Meaning |
|---|---|---|
| roughness | `PALETTE` | how wide a surface spreads its mirror picture, as it came from the mould |
| `haze` | `HAZE` | share of the mirror picture that fine scratches spread very wide (roughness 0.65) |
| `shine` | `SHINE` | how much more or less than usual plastic (4 %) a surface mirrors |
| `scratches` | `SCRATCHES` | metal and the board: scratches that all run one way draw a lamp into a streak across them |
| `waves` | `WAVES` | soft dents of a few millimetres |
| `brushed` | `BRUSHED` | how much more of the lamp one line of the brushed board shows than the next |
| `grain` | `GRAIN` | how much one speck differs from the next: only on the foam |
| `fades` | `FADES` | 1 for a liquid crystal screen, which is pale from the side and nearly dark from behind |

No two bricks lie in quite the same plane: `bricks.py` finds which triangles are one brick, and the page gives each its own
small lean and gloss. An even wall of bricks would mirror the lamp like one plate. What is longer than 12 cm is no brick and
gets none: chance would change the look of the large plates from one bake to the next.

A moulded edge is round by about 0.3 mm. `edges.py` finds the edges, and the page draws them as lines: bright where
the rounding mirrors the lamp, dark in the groove between two bricks. Only bricks, bars and housings have them (`LINED` in
`light.py`): in the photos cables, boards and white housings show no such line. Belts and the frame of the case have none either:
their ribs and steps are so close together that the lines made them too dark.

**Plastic stays clean, although the numbers say otherwise.** Inside the faces of the photos, neighbouring pixels differ two to
five times as much as on the page. We tried to make up for it: with bumps of all sizes the bricks looked like felt, with fine
marks along each brick like brushed wood. Three judges who did not know what they compared gave the clean surfaces 64 points
of 100, the same with marks and grain 60, and with twice as much of both 53. So the bricks have none.

## The steps of `optimise.sh`

All of them are in `assets/factory_24v/light/`; `light.py` runs them.

1. **Fewer triangles** (`simplify.mjs`). A surface of the CAD may move by 0.1 mm.
2. **Few meshes** (`soup.py`). Everything that hangs on the same moving node becomes one mesh. The page addresses joints,
   belt links, containers, pucks, the camera and the ends of hoses; those nodes stay. A face that no eye can reach is
   left out, a sheet that is seen from both sides gets a back.
3. **Edges** (`edges.py`), while the faces are still whole.
4. **Finer where the light bends** (`refine` in `light.py`). A corner holds one value and the screen draws straight lines
   between corners. Large faces are cut until the straight lines are within one percent of white. The ground gets a net
   of its own, with lines along the sides of the case.
5. **Light** (`bake.py`, `charts.py`). Cycles gets the triangles as a picture: each has 1 to 10 pixels on it. It traces all
   light, the same without crane and gripper, each section of the lamp by itself, the small lamps, and how open each place is.
   Light goes through prints and films (`THIN`), or a dark seam would show around each.
6. **From points to corners** (`fit.py`). The corners get the values whose straight blend comes closest to the points.
   Neighbours are drawn to each other as far as the noise of the rays would explain the step between them.
7. **Grids** (`probes.py` with 25 mm steps, `near.py` with 5 mm cells).
8. **Bricks** (`bricks.py`): which triangles are one brick, and which way its long side runs. Two bricks in one plane share
   corners, so `soup.apart` gives each its own.
9. **Files** (`web.py`, `pack.mjs`). Triangles that the light does not need go, and each mesh gets its coarse set. Then
   `check.mjs` loads each file with three.js, compares the place of every node that the page or a timeline addresses, and
   looks whether `light.glb` is whole. Only a set that passes is copied to `parts_web/`.

The colours come from the part files, not from `kit.py`: after a change of `PALETTE`, run `build.py` first.

## What a web part holds

One mesh for all that moves together, positions in 16 bits, and three attributes of our own, four bytes each:

| Attribute | On what stands still | On what moves |
|---|---|---|
| `_LIGHT` | root of the light without crane and gripper / 2.5 (red, green, blue); how open the corner is within 8 mm | root of the light other than the lamp's, divided by that of the probes / 2.5; the same openness |
| `_LAMP` | share of each of the four sections of the lamp that is seen | root of the lamp's light divided by that of the probes / 2.5, four times |
| `_MORE` | row in the list of colours; 4 x the number of the brick + its axis (0 to 2, 3 for none); what crane and gripper leave of the light at rest / 1.25; what they leave of the light that is not the lamp's | row; brick and axis; 1 / 1.25; 1 |

A material carries its list of colours (`colours` in its extras): name, colour, metallic, roughness, own light, and the other
values above. `moves` says that the light is a ratio, `tint` that it is clear plastic. A second mesh of lines holds
the edges. In the extras of a primitive `whole` is the length of the list of all triangles, behind which the coarse ones
follow; `longer` says how many lines are longer than each of the lengths `than`.

`light.glb` holds the ground with its light, the two grids as attributes of points that nobody draws, and the room. A probe
has the light without the lamp's in red, green and blue, and the lamp's in the fourth number.

## Rules

- **Nothing but `optimise.sh` writes `parts_web/`.** A part without its light, or with the light of another build, looks
  broken. Without `light.glb` the page shows everything grey in flat light, and says so.
- **A new joint, hose or belt** needs nothing here: the nodes come from `joints.json` and from the `flex_points` of the parts.
- **A new thing that moves and is large** throws no shadow of its own unless its node is in `BIG` (`light.py`).
- **Do not change `light.json` or a file in `light/` while a run is going:** each step reads them again.
- `strip.py` and `surface.js` have the same formula for the light of a section. Change both or none.
