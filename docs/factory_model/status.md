# Status of the 24 V factory model

State of 2026-12-22, the second model. It was built beside the first one, compared with it by one
rule, and took its place completely. Git has the first one (last commit: `3f3495a`).

## How good it is

Measured with `verify/score.py` on eleven pictures that no part was fitted to: photo 5 and ten frames of the
pan-tilt camera ([verify.md](verify.md)). "Found" is the share of the corners of the model that the picture shows
near the same place. It never gets near 100 %, because light, blur and noise hide most corners; use it to compare.

| Part | found, model 1 | found, model 2 | middle error, model 1 | model 2 |
|---|---|---|---|---|
| PLC | 8 % | 61 % | 3.2 mm | 1.1 mm |
| warehouse | 20 % | 35 % | 2.3 | 2.0 |
| base and plates | 17 % | 32 % | 7.1 | 2.6 |
| sorting line | 23 % | 30 % | 3.7 | 3.3 |
| workpieces | 12 % | 30 % | 1.8 | 1.6 |
| oven station | 22 % | 27 % | 1.9 | 1.6 |
| gripper robot | 21 % | 24 % | 2.4 | 2.4 |
| TXT | 3 % | 21 % | 14.4 | 2.4 |
| struts | 11 % | 21 % | 3.3 | 1.5 |
| delivery station | 22 % | 19 % | 2.8 | 2.7 |
| camera station | 9 % | 17 % | 0.6 | 1.4 |
| cables | 3 % | 12 % | 6.2 | 2.5 |
| hoses | 0 % | 8 % | - | 4.6 |
| adapter boards | 1 % | 7 % | - | 1.4 |
| valves | 11 % | 3 % | 2.5 | 3.3 |

The delivery station is level. For the valves the score is lower: 2 of 60 corners instead of 6 of 57. In the pictures
the new ones look closer to ours (housing, label, black elbows), but they are small and shiny. Signs, router and
sensor have less than 10 corners and are left out. A judge who did not know which model was which chose model 2 in 18 of
18 pictures, before the last round of details.

All eleven sizes of `verify/sizes.json` agree with the data sheets (7 of 10 before). The model has 2.1 million
triangles (3.2 million before); the page loads 10.3 MB.

## Done

- **Stations** from the CAD with one object per brick ([sources.md](sources.md)), changed where our factory
  differs: places, colours, missing and extra parts ([parts/stations.md](parts/stations.md)).
- **Drawn parts**: PLC with its carrier, boards, TXT, Pi, router, cables, hoses, valves, signs, workpieces.
- **Joints** with zeros measured in photos and frames ([joints.md](joints.md)).
- **Colours and light** fitted on three photos ([look.md](look.md)).
- **Orders** from any slot of the warehouse, one after the other ([animation.md](animation.md)).
- **Camera**: the model looks where the real pan-tilt camera looks (`docs/camera/model.md`).

## What the pictures corrected

Things that the first model, or a document, had wrong. They matter for the twin too.

- Slot 1 of the warehouse is next to the conveyor, 3 at the back. The PLC program and four recorded runs agree.
- The degrees of the camera unit are not degrees: 0.78 of one in pan, 0.81 in tilt, and pan 0 is 19 degrees off.
- The PLC lies flat on a box; it does not lean.
- The turntable turns clockwise, over the oven side to the saw and on to the conveyor.
- The fork of the warehouse crane moves 39 mm, not 76. The gripper waits with its arm to the front, not at the
  position that the PLC calls "park".
- The saw tower is built mirrored, the oven compressor stands turned round.

## Weak points

- **Wires** at the saw and inside the oven are not drawn: no picture shows them. The leads at the head of the gripper
  differ from photo 1. Where only one picture shows a wire, its depth is an estimate.
- **Hoses** change their length by up to 10 % between poses; a real hose keeps it.
- **Speeds** of the cylinders and the saw are estimates. An order from A1 takes 145 s in the model; the recorded one took
  159 s, mostly because the real gripper waits 8 s at the NFC reader. At the bin the arm of the replayed order comes
  down about a second late.
- **Encoder motors** have the size of the CAD (60 mm). The data sheet of ours says 65 mm, photo 3 fits 60.
- **Contacts** in an order: 6, all at the oven station. Three are end switches that are really pressed, one is the saw
  in the puck, two are the lip of the turntable, over which the puck cannot tilt. Hanging wires and hoses are not checked.
- **Live twin**: a stream can move the joints (`run()`, `idle()`), but it cannot hand over a workpiece yet.
- **Frame rate**: only seen on a server without a GPU. There the script of the page takes about 40 ms per frame while an
  order runs (Xeon Gold 6126, drawing cut out) and 22 ms while only the view turns. The shadows are the dearest switch:
  almost half of the draw calls while something moves.
- **Triangle order**: two builds of the same code draw the same model, but in 8 parts Blender writes the triangles in
  another order. So the files differ, Git LFS stores them again, and `make_orders.py` must run again.

## Could be done next

1. On the next visit ([visit_steps.md](visit_steps.md)): height and depth of the PLC carrier, strokes of oven door and
   feeder, one known angle of the camera, which case the Raspberry Pi has.
2. Ask fischertechnik for the 24 V CAD: owners get it on request ([sources.md](sources.md)).
3. Hand-overs for the live twin.
4. A simulated camera: draw the model at the pose of the camera as a frame source for
   `factory_io/sim/mock_camera.py`. The camera is solved, so a drawn frame can be compared with a real one.
5. A second recorded order as a timeline; the reader needs `all_topics.jsonl`.

## Where things are

- `notes/`: raw research notes. Not edited; they describe the first model and name scratch paths that may be gone.
- Photos, video, manuals, data sheets, web pictures and the CAD to compare with are not in the repository
  (`uv run python -m datasets.fetch`). The offline page and the comparison sheets are on the same share, in
  `derived/factory_model_2026-12-22/`.
