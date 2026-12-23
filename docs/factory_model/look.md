# How the model looks: colours and gloss

The colours of the model are in `PALETTE` of `assets/factory_24v/kit.py`, with the tables for gloss below it. The light is in
`assets/factory_24v/light.json`, the curve of the phone in `factory_io/camera/page/tone.js`. The three belong together: they
were fitted as one, on photos 1, 2 and 3. If you change one of them, check the others. `light.md` says how the page draws a
surface, and what `haze`, `shine` and the other tables mean. The preview pictures of Blender (`studio.py`) take the same
light and the same curve.

## A colour is not a pixel

A pixel of a photo is the colour of the material times the light on it, plus what the surface mirrors, through the curve of
the phone. So do not copy a pixel into the palette. The red of the bricks is `#a43a30`, which is (164, 58, 48); in photo 3 its
median pixel is (189, 88, 77) on faces that look up and (76, 28, 27) on faces that look to the front. Black plastic is
`#161218`, and most of its light is a mirror picture: a black brick is as bright as what it mirrors, 47 on top and 17 in front.

## One plastic, several surfaces

The CAD knows one red and one black. The photos show more, and the difference is in the gloss:

| Colour | Where | Looks |
|---|---|---|
| `ft_red` | bricks | soft shine, matt from many fine scratches |
| `ft_red_plate` | thin plates, lids | smoother and darker |
| `ft_red_gloss` | the bent roof plates of the oven | mirrors the lamp as a white band |
| `ft_red_gear` | gears, worms | dull |
| `ft_black` | bricks | deep black where they mirror nothing, with a clear sheen |
| `ft_black_belt` | belts of the tracks | black grooves, and ridges that are worn bright |
| `ft_black_girder` | girders, struts | greyer, shines wide |
| `ft_black_motor` | motors | dull |
| `ft_plate` | base plates | mirrors twice as much as the bricks, with soft dents between the slots |

Which article gets which colour is in `BY_ARTICLE` of `assets/factory_24v/stations/cad.py`.

## How the values were found (2026-12-23)

1. The cameras of the photos are known (`verify/cameras/`). The page itself draws, through these cameras, which material each
   pixel shows, the light on a white matt surface there, and what a surface of each of seven roughnesses mirrors there. So the
   fit sees the same light as the page.
2. For each colour, photo and side that a face looks to, the pixels of the photo are sorted by brightness, and so are those of
   the model. The fit looks for the colour, the roughness, the haze and the shine that make the two rows of numbers agree, the
   middle one above all. It does not compare pixel by pixel: a sharp highlight that lies five pixels beside the real one would
   count twice, and the fit would ask for blur.
3. Judges who did not know which picture was which said what is still off, and chose between variants (`verify.md`). They saw
   that marks and grain on the plastics look wrong, where the numbers of the pixels had asked for them.
4. In between we looked at close-ups, photo beside page, and corrected what the numbers do not see. The ridges of the belts, for
   one, are a pixel wide: the fit saw only their mean with the grooves.
5. At last we measured only inside large faces, with each small piece of the photo moved to where its edges agree with those of the
   page. There photo and page differ by 5 to 10 steps of 255 for nearly all materials. Less cannot be had from three photos.

Trust a measurement inside a face more than your eyes. Two judges and we took the aluminium columns of photo 2 for brownish on the
page and silver in the photo. Inside the faces it is (123, 116, 110) in the photo and (120, 114, 108) on the page: the room
behind them made the difference.

The three photos have nearly the same exposure (0.95, 1.03 and 1.01). Their white balance differs: photo 1 is cooler, photo 3
is warmer in the corners. A colour stands between them; do not chase one photo.

## The look of the pan-tilt camera

The curve of the page is that of the phone. The pan-tilt camera shows the same factory otherwise: its shadows sink into black and its
reds are stronger. So what the camera of the model sees has a curve and a colour matrix of its own (`filmed` in `tone.js`). The window
"Model, seen by the camera" and the pictures of the virtual camera have this look; the big picture keeps that of the phone.

It was fitted to 19 frames: for red, neutral, blue and green things, dark and bright, the middle colour of the frame against the middle
light of the model. In ten other frames the colours came closer by an eighth (22.4 to 19.5 in CIE Lab, nearer in nine of them), and the
darkest tenth of a picture fell from 16 to 2 of 255 (9 in the frames).

The camera sets its exposure anew for each frame, by up to a factor of two, and no rule for that was found. So the page reads it off the
frame (`frame_exposure.js`): it compares frame and model in places of 4 x 4 pixels, only where the model is neither black nor white, and the
middle one of all the ratios is the exposure of the window. That brings the same ten frames from 19.6 to 17.8, each of them nearer. The
virtual camera has no frame to go by: its pictures all have the same exposure.

## How to choose or check a colour

- Find the material in photos 1, 2 and 3 and note which way its faces look. A face that looks up gets most of the light.
- Give the colour a first value and draw the part (`build.py --renders`, views `front`, `plc_side` and `delivery`).
  Compare the median of the same small area in picture and photo. Correct the palette by the ratio of the two in linear
  light, not in the hex values.
- Gloss: compare the brightest and the darkest places of the same faces. Too even means too rough.
- A difference (CIEDE2000) below 3 is hard to see side by side; 5 is good for a small part.
- A number is not a look: enlarge the place four times, photo beside page, before you keep a value.
