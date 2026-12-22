# Check the model against documents and pictures

The scripts are in `assets/factory_24v/verify/`. Two questions: has a part the
size of its data sheet, and does it stand where our pictures show it?

The commands run from the root of the repository. All but `sizes.py` need the
pictures (`uv run python -m datasets.fetch`) and the group `model` of
`pyproject.toml`. All but `sizes.py` and `locate.py` draw the model with
Blender. Say where Blender is:

```
export BLENDER=$(nix build --no-link --print-out-paths nixpkgs#blender)/bin/blender
```

## The scripts

**`sizes.py`** compares the part files with `sizes.json`. The numbers in
`sizes.json` come from documents only. Never copy one from the model. The tests
do the same comparison.

```
uv run python assets/factory_24v/verify/sizes.py
```

**`overlay.py`** lays the model over a picture, seen by the same camera. For each
picture it writes one image with four fields: photo, model, both mixed, photo
with the outlines of the parts. Use it after every change of a place or shape.
`--crop` shows one part of the picture, `--set JOINT=VALUE` moves an axis.

```
uv run --group model python assets/factory_24v/verify/overlay.py /tmp/look --refs photo_01,frame_17
```

**`locate.py`** turns pixels into millimetres. Give the same point in two or more
pictures. `gap` says how far the rays miss each other: above 3 mm a pick is
wrong. `--around=X,Y,Z --out look.jpg` shows one place in every picture, to
pick the pixels.

```
uv run --group model python assets/factory_24v/verify/locate.py photo_01:647,631 photo_02:629,987
```

**`solve.py`** finds the camera of a picture from the model itself. You need it for
a new picture only.

```
uv run --group model python assets/factory_24v/verify/solve.py photo_01 --work /tmp/solve
```

**`score.py`** gives a number for each part: how many corners of the model are
found in the pictures, and how far off they are. Use it to compare two builds.
`DIR` holds `parts/` and `joints.json`.

```
uv run --group model python assets/factory_24v/verify/score.py /tmp/score --model old=DIR1 --model new=DIR2
```

## What accuracy to expect

| Way | Error |
|---|---|
| camera of a photo | 1 to 2 pixels |
| a point in two or three of photos 1, 2 and 3 | 1 to 3 mm |
| a point in frames of the pan-tilt camera (320 x 240) | about 3 mm |
| official picture from above | shape only: it shows another factory |

An overlay does not show an error along the view. Look from two sides.

## Pictures that are held back

`photo_05` and ten frames of the pan-tilt camera are held back: no part may be
fitted to them. `score.py` judges with them. A picture to which a part was
fitted agrees with that part, right or wrong, so it cannot judge.

## The list of the pictures

Each file in `verify/cameras/` is one picture: its path (`picture`), whether it is
held back (`held_back`), its camera and the pose of the axes. The scripts and the
photo views of `studio.py` read these files; there is no other list.
`pan_tilt.json` is for all frames of the pan-tilt camera, and its `held_back` is a
list of frame numbers. Photo 4 has no file: its camera was never solved.
