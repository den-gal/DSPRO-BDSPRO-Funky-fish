# How the model looks: colours, roughness and light

The colours of the model are in `PALETTE` of `assets/factory_24v/kit.py`. The
light of the pictures is in `assets/factory_24v/studio.py`, the light of the web
page in `factory_io/camera/page/stage.js`. The three belong together: they were
fitted as one, on photos 1, 2 and 3. If you change one of them, check the others.

## A colour is not a pixel

A pixel of a photo is the colour of the material times the light on it, plus
what the surface reflects. So do not copy a pixel into the palette. The red of
the blocks is `#9c2320`; its median pixel is (139, 46, 43) in photo 1 and
(99, 34, 31) in photo 3, and black plastic with almost no colour of its
own (`#0a0a0c`) reads (26, 25, 27).

## How the values were found (2026-12-22)

1. The cameras of the photos are known (`verify/cameras/`). One render per photo
   says which material each pixel shows.
2. For each material we took the pixels of the photo that are 2 pixels or more
   from an edge and whose hue can belong to the material. The second rule drops
   the places where the model does not lie exactly on the photo.
3. One render per light gives the light on each pixel, split into diffuse and
   glossy. The light of the room was split into ceiling, four walls and desk.
4. A robust least squares fit gave one colour per material, one strength per
   light, and one exposure and white balance per photo. The photos differ by
   less than 15 percent (photo 2 is the brightest).
5. The tone of the phone needs no curve of its own: a fitted gamma was 0.93 and
   made the error no smaller. So pictures and page use plain sRGB. "PBR Neutral",
   which both used before, darkens the weakest channel of a dark colour. This
   made the red too pure and the black too deep.
6. The fit makes the light a little too even. The ceiling panels were made
   stronger by hand until the highlights on the black plates were like those of
   the photos. Then we corrected single colours by the rest of the error.

The page has the same room as an environment map. Two of the ceiling panels are
in the map, the key light stands for the other two. The page has no light that
bounces between parts, so its light has two factors of its own (key light 0.9,
environment 0.85), found by the same comparison.

The difference between photo and model (CIEDE2000 of the median colour, mean over
materials and photos 1 to 3, weighted by pixels) went from 7.9 to 4.5 for the
pictures and from 9.7 to 5.0 for the page.

## Clear plastic

The part files say that clear plastic (cylinder barrels, lamp caps) is glass that bends light. The pictures of Blender
show it so. The page draws it as its own surface plus what is behind it times its tint, without the bend
(`factory_io/camera/page/glass.js`). For real glass three.js draws the whole factory a second time in every picture.
Compare the lamps of the camera station and the cylinders of the sorting line if you change one of the two.

## How to choose or check a colour

- Find the material in photos 1, 2 and 3 on a face that looks up. Such a face
  is about 1.2 times as bright as its palette colour, in linear light.
- Give the colour a first value and render the views `front` (photo 1),
  `plc_side` (photo 2) and `delivery` (photo 3) with `build.py --renders`.
  Compare the median of the same small area in render and photo. Correct the
  palette by the ratio of the two in linear light, not in the hex values.
  `verify/overlay.py` is for shapes: it draws in another light.
- A difference (CIEDE2000) below 3 is hard to see side by side; 5 is good for
  a small part.
- Roughness: compare the bright end of the pixels (97th percentile over the
  median) in photo and render, on a flat face that shows a ceiling panel.

## How sure the values are

| Colours | Basis |
|---|---|
| `ft_red`, `ft_black`, `tray_laminate`, `ribbon_flat`, `compressor`, `puck_white`, `wire_white`, `case_foam`, `plc_*` | good: many pixels, two or three photos agree |
| `black_plate`, `aluminium_profile` | fair: mostly reflections, the photos do not agree |
| `puck_red`, `puck_blue`, `hose_blue`, `ft_yellow`, `router_*`, `adapter_pcb`, `solder_pad`, `logo_*`, `valve_frame`, other `wire_*` | thin: few pixels or one photo |
| `plug_green`, `ft_green` | fair: nine places in photos 1 and 3, small faces, single places differ by up to 1.6 times |
| `ft_blue`, `steel`, `brass`, `circuit_board`, `terminal*`, lamps and all others | not changed: too few safe pixels |

Roughness was changed only for `ft_black` and `black_plate` (glossier). For the
others the photos give no clear answer: the strongest highlights of the red are
on the curved lid of the oven, which the model draws flat, and small wires and
edges in the photos look like highlights too.
