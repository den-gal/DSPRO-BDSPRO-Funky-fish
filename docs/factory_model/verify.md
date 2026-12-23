# Check the model against documents and pictures

The scripts are in `assets/factory_24v/verify/`. Three questions: has a part the
size of its data sheet, does it stand where our pictures show it, and does the
page look like the photos?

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

## Does it look like the photos? Blind rounds

No formula says how close a picture comes to a photo: a highlight that lies five
pixels beside the real one counts as two errors, and a grey blur as none. So
judges look. A judge is a person or an agent who sees a photo and the same view
of each candidate, and does not know which candidate is which.

1. Start a page for each candidate (`uv run python -m factory_io.camera.viewer
   --port ...`), also one of an older version from a worktree of its own.
2. `judge/pictures.py` draws each page through the cameras of the photos.
3. `judge/rounds.py WORK make ROUND` cuts the pictures into trials by a rule and
   deals the letters anew for each. Everything around the model is even grey, in
   the photo too.
4. `judge/rounds.py WORK judge ROUND --notes` starts one agent, lets it judge every
   trial and prints the table with its notes. If it stops half way, the same command
   asks for the rest only.
5. `judge/rounds.py WORK sheet OUT.jpg` makes the picture that shows all side by
   side, `judge/rounds.py WORK score ROUND` prints the table once more.

`WORK` lies outside the repository. The photos show a room and people: `--below
REF=ROW` leaves out the upper rows of a photo. Judge with pictures that are held
back (see below). A photo to which the colours were fitted flatters the
candidate that was fitted.

### Who judges

`judge/judge.toml` names the program and the model, now `claude -p` with Opus 5.6. For another model change `model`. For another
program add a table like `[claude]` and name it in `use`. The program is started in a folder with `JUDGE.md` and the trials. It has
to open pictures and to write `scores.json` there; how it is allowed to do that is part of its `command`.

- **It must not know what it judges.** The folder is a new one outside `WORK`, where the key to the letters lies. A plain `claude -p`
  also brings the `CLAUDE.md`, the plugins and the mail and drive connectors of whoever starts it. `--safe-mode --restricted` keeps
  them out and holds it in its folder (tried: it cannot read the key). Another program needs the like.
- **The company that runs the model gets the photos.** The room and the people are grey in them, the factory is not. Another program can
  mean another company: ask the team first.
- **One judge is good for the order, not for the height.** Of the six judges of 2026-12-23, two who saw the same picture were 4 points
  apart on average and 12 at most, and the marks of one judge lay as a whole up to 8 points above or 6 below those of the others. But
  they put two versions in the same order in 99 % of 135 cases. So take the version that was judged last into the next round too, and
  compare the two there, not with the number of the old round. `make --judges 3` deals to three, who are started one after the other.

The first judge started this way got the pictures of that round: 23 trials, 3.5 minutes, 2.23 dollars at list price.

| Version | one judge from `judge.toml` | six judges, same pictures |
|---|---|---|
| model 3 | 64 | 62 |
| the shapes of model 2 in the light and colours of model 3 | 57 | 55 |
| model 2 | 40 | 39 |

All 63 pairs came in the order of the six. A second judge on the same pictures, dealt anew, gave 57, 51 and 37, with 62 of 63 pairs in
that order: once more the order held and the height did not.

**A small model mixes things up.** Claude Haiku 5.5 judged drawn shapes in rounds of 48 trials. In 5 of 336 trials its verdict was upside
down: three times it had described both pictures right and swapped their letters, twice its notes did not fit the pictures of that trial
at all. Writing the letter into each picture did not help (2 of 144 with it, 3 of 192 without). The notes of the two Opus judges fit their
pictures (eight compared), and in none of their 46 trials did the old model leave the last place. Look at a trial again in which a
candidate that is always last comes first.

A person can judge as well: give them their folder `judge_N` and `JUDGE.md`, nothing else, and run `score` when `scores.json` is there.

### What to do with the answer

Read the notes of the judges, not only the numbers: they name what to do next. But check each note with a
measurement or a close-up first. Of the notes of one round, half named a real fault (hard white streaks, a dull
frame, pale lettering). The others were wrong: black and red that are as dark in the photo, inside the same faces.

## What accuracy to expect

| Way | Error |
|---|---|
| camera of a photo | 1 to 2 pixels |
| a point in two or three of photos 1, 2 and 3 | 1 to 3 mm |
| a point in frames of the pan-tilt camera (320 x 240) | about 3 mm |
| official picture from above | shape only: it shows another factory |

An overlay does not show an error along the view. Look from two sides.

## Pictures that are held back

A picture to which a part was fitted agrees with that part, right or wrong, so it cannot judge. No part and no colour may be fitted to a
picture that is held back; `score.py` and the blind rounds judge with those.

**At the moment none is left.** `photo_04` and `photo_05` were held back until the round of 2026-12-23. After it wires, hoses and plugs were
measured in them, because no other picture shows those. The ten frames in `held_back` of `pan_tilt.json` served to check the look of that
camera and the red lamp. No part was measured in them, so `score.py` still takes them, but the judges need new pictures: the photos
at the top of [visit_steps.md](visit_steps.md).

## The list of the pictures

Each file in `verify/cameras/` is one picture: its path (`picture`), whether it is
held back (`held_back`), its camera, the pose of the axes, and which puck lies in
which slot (`pucks`; null is an empty box), and `online`: false if the red lamp
of the camera station is off. The scripts and the photo views of `studio.py` read these
files; there is no other list. `pan_tilt.json` is for all frames of the pan-tilt
camera, and its `held_back` is a list of frame numbers.
