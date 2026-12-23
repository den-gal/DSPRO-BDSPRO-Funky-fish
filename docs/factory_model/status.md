# Status of the 24 V factory model

State of 2026-12-23, the third model: the second one with corrected shapes and colours, and on the page with traced
light. Git has the second one (last commit: `12c4de4`).

## How good it is

**Does it look like the photos?** Six judges (agents) compared three versions with 12 pictures to which nothing was fitted: photos 4
and 5 and ten frames of the pan-tilt camera. They did not know which version was which ([verify.md](verify.md)); 54 trials.

| Version | likeness, 0 to 100 | photos 4 and 5 | frames | first place in |
|---|---|---|---|---|
| model 3 | 63 | 69 | 56 | 85 % of the trials |
| the shapes of model 2 in the light and colours of model 3 | 55 | 57 | 54 | 15 % |
| model 2 | 39 | 39 | 39 | 0 % |

So two thirds of the gain come from light and colours, one third from shapes. In four of the ten frames the old shapes came
first: there the judges minded that racks and base plates were dark grey, where the frame shows them black.
On photos 1 to 3, to which light and colours were fitted, it is 74 against 54 and 38 (3 judges, 24 trials).

After that round a few things were changed, and no judge has seen them: the base plates are neutral black instead of slightly green, two
pairs of wires at the conveyor of the warehouse have other colours (photos 1 to 3 confirm both), the red lamp "online" can be off, and
the view of the pan-tilt camera has a look of its own. The ten frames helped with that, so they no longer count as held back.

Then came the small faults that the judges had named, checked one by one in photos 4 and 5: a second ribbon at the tower of the gripper, a
long pair of wires along the sorting line, the hoses of the ejectors, nine plugs, five clips, two screws, a hose that went the wrong way
through the tower, and too wide a haze round the small lamps. Notes that did not hold: the columns are not too dark (daylight falls on
them in photo 4), and the reds are called too warm in one photo and too cold in the next. Frames 30 and 36, in which nothing was
measured, show the new hose and ribbon in the same place. **So no picture is left that the model has not seen.** The next round needs
new photos (top of [visit_steps.md](visit_steps.md)).

**Does it stand where the pictures show it?** Measured with `verify/score.py` on the same pictures
([verify.md](verify.md)). "Found" is the share of the corners of the model that the picture shows near the same
place. It never gets near 100 %, because light, blur and noise hide most corners; use it to compare.

| Part | found, model 2 | found, model 3 | middle error, model 2 | model 3 |
|---|---|---|---|---|
| PLC | 47 % | 52 % | 1.1 mm | 1.0 mm |
| valves | 3 % | 48 % | 3.3 mm | 2.1 mm |
| TXT | 20 % | 48 % | 2.4 mm | 3.8 mm |
| sorting line | 29 % | 41 % | 3.1 mm | 2.1 mm |
| warehouse | 39 % | 39 % | 1.6 mm | 1.6 mm |
| oven station | 30 % | 34 % | 1.2 mm | 1.2 mm |
| gripper robot | 30 % | 33 % | 1.8 mm | 1.6 mm |
| delivery station | 25 % | 32 % | 1.6 mm | 1.5 mm |
| base and plates | 32 % | 31 % | 2.2 mm | 2.0 mm |
| struts | 25 % | 30 % | 1.1 mm | 1.1 mm |
| workpieces | 36 % | 30 % | 0.9 mm | 1.2 mm |
| camera station | 19 % | 18 % | 1.8 mm | 1.8 mm |
| cables | 12 % | 12 % | 2.5 mm | 2.1 mm |
| adapter boards | 9 % | 9 % | 1.3 mm | 1.5 mm |
| hoses | 10 % | 4 % | 1.3 mm | 1.7 mm |

The table is from the round, before the wires and hoses were corrected. In the ten frames the correction does not show in these numbers
(cables 10 % before and after): at 320 x 240 pixels a wire is too small for them.

The hoses lost: 4 of 110 corners instead of 9 of 87. The TXT is found twice as often, but 4 mm off in the middle. In photos 1 and 3,
which give its place, it is off by less than 1 mm, so either the cameras of the held-back pictures are wrong there or somebody
has moved it. Signs, router, sensor and the details of delivery station and warehouse have too few corners to say anything.

All eleven sizes of `verify/sizes.json` agree with the data sheets. The parts have 2.4 million triangles, the page loads 35 MB (10 MB
before).

**How fast is the page?** Frames per second at 1920 x 1080 on a laptop whose graphics are part of the processor (AMD Renoir):

| | the view turns | an order runs | both |
|---|---|---|---|
| model 2 | 17 | 19 | 24 |
| model 3 | 26 | 23 | 25 |
| model 3, "Always full" | 20 | 16 | 18 |
| model 3, "Fast" | 40 | 35 | 36 |

Model 2 waited for its 5,500 drawings a frame. Model 3 has 850, and the graphics card sets the pace: about 38 ms a frame, 55 ms with "Always
full". A better card makes it faster in proportion. By itself the page leaves out only what cannot be seen, unless eight frames in a row
take more than 50 ms. Loading takes 3 to 4.5 s as before.

## Done

- **Stations** from the CAD with one object per brick ([sources.md](sources.md)), changed where our factory
  differs: places, colours, missing and extra parts ([parts/stations.md](parts/stations.md)).
- **Drawn parts**: PLC with its carrier, boards, TXT, Pi, router, cables, hoses, valves, signs, workpieces.
- **Joints** with zeros measured in photos and frames ([joints.md](joints.md)).
- **Light** of the lab, traced once and stored in the parts for the page ([light.md](light.md)).
- **Colours and gloss** fitted together with that light on three photos ([look.md](look.md)).
- **Orders** from any slot of the warehouse, one after the other ([animation.md](animation.md)).
- **Camera**: the model looks where the real pan-tilt camera looks (`docs/camera/model.md`).

## What the pictures corrected

Things that an earlier model, or a document, had wrong. They matter for the twin too.

- Slot 1 of the warehouse is next to the conveyor, 3 at the back. The PLC program and four recorded runs agree.
- The degrees of the camera unit are not degrees: 0.78 of one in pan, 0.81 in tilt, and pan 0 is 19 degrees off.
- The PLC lies flat on a box; it does not lean.
- The turntable turns clockwise, over the oven side to the saw and on to the conveyor.
- The fork of the warehouse crane moves 39 mm, not 76. The gripper waits with its arm to the front, not at the
  position that the PLC calls "park".
- The saw tower is built mirrored, the oven compressor stands turned round.
- The gripper stands 1.5 s on a puck before it lifts it, and holds it 8 s over the NFC reader. An order takes 157 s with
  these waits, 143 s without them, 160 s in the recording.
- The rim of the transport case is 5.4 mm higher than the 30 mm of the product sheet, and the foam in it stands 2.8 mm above
  the board.
- The lens of photo 2 does not bend straight lines. The camera that said so had put parts beside the PLC several
  millimetres off.

## Weak points

- **Not judged**: nobody but us has compared the version of now with the photos.
- **Reflections** of the neighbours in a glossy face come from a grid of 5 mm (`near.py`), so they are soft shapes without detail, also on the
  smooth side of the Raspberry Pi case.
- **Edges of shadows** are exact only while nothing moves. In motion they are as soft as the corners of the triangles are apart.
- **Wires** at the saw and inside the oven are not drawn: no picture shows them. The leads at the head of the gripper
  differ from photo 1. Where only one picture shows a wire, its depth is an estimate.
- **Hoses** change their length by up to 14 % between poses, the ribbon of the gripper arm by half; real ones keep it.
- **Speeds** of the cylinders and the saw are estimates. Single moments of an order are up to 7 s apart from the recorded one
  (`animation.md`).
- **Encoder motors** have the size of the CAD (60 mm). The data sheet of ours says 65 mm, photo 3 fits 60.
- **Contacts** in an order: 5. Three are end switches that are really pressed, one is the saw in the puck, one is a graze of 1 mm for a
  tenth of a second. Hoses that the page redraws are not checked.
- **Live twin**: a stream can move the joints (`run()`, `idle()`), but it cannot hand over a workpiece yet.
- **`factory_24v.glb`**, all parts in one file, is still that of the second model: `assemble.py` makes it anew (65 MB in Git LFS).

## Could be done next

1. **The last blind round**, about an hour of work once there are 4 to 6 new photos ([visit_steps.md](visit_steps.md), top). It says whether
   the changes since the last round can be seen, and gives a number for the version of now. One agent judges, started by a command
   ([verify.md](verify.md), "Who judges").
2. On the next visit ([visit_steps.md](visit_steps.md)): height and depth of the PLC carrier, strokes of oven door and
   feeder, one known angle of the camera, which case the Raspberry Pi has. A photo of a grey card in the light of the lab
   would fix colours and light separately; now both come from the same fit.
3. Ask fischertechnik for the 24 V CAD: owners get it on request ([sources.md](sources.md)).
4. Hand-overs for the live twin.
5. Errors in the virtual factory (`factory_io/sim/virtual_factory.py`), copied from the recordings in `datasets/recorded/errors/`:
   today every order goes well.
6. A second recorded order as a timeline; the reader needs `all_topics.jsonl`.

## Where things are

- `notes/`: raw research notes. Not edited; they describe the first model and name scratch paths that may be gone.
- Photos, video, manuals, data sheets, web pictures and the CAD to compare with are not in the repository
  (`uv run python -m datasets.fetch`). The offline page and the comparison sheets of the second model are on the same share, in
  `derived/factory_model_2026-12-22/`; `tools/pack_page.py` makes the offline page of this one.
