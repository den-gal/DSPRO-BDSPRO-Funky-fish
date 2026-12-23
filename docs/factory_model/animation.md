# Animation of the factory model

The page `/factory` of `factory_io/camera/viewer.py` moves the model. Three plain files describe a movement:

| File | Says | Made by |
|---|---|---|
| `assets/factory_24v/assembly.json` | where the parts are | `build.py` |
| `assets/factory_24v/joints.json` | what can move, how fast, and the named poses | `joints.py` (rule: `joints.md`) |
| `assets/factory_24v/timelines/NAME.json` | what moves when | `make_orders.py`, or by hand |

The model files have no glTF animations.
One clock drives all joints of a timeline. Thus all parts stay in step.

## How to see it

```
uv run python -m factory_io.camera.viewer
```

Open http://localhost:8137/factory. The panel "Order from the rack" shows the nine slots as you see them from the crane:
row A is at the top, column 1 is at the right, next to the conveyor.

- Click a slot. The factory makes the whole order: crane, conveyor, gripper, oven, turntable, saw, belts, the bin of the colour,
  NFC reader and delivery. The empty container goes back to its slot.
- A click always plays: also while the queue is paused, after its end, and after you went back in it.
- Click more slots to make a queue. A slot shows its number in the queue, then `out`, `empty` and `delivered`.
- The rack remembers: a slot can be ordered once. **Reset** ends all orders and fills the rack.
- Move the time slider back, and the rack fills again.
- **Swap colours** changes which puck lies where. The order then uses the new colour. A slot that is ordered keeps its colour.
  **As it was** needs a rack without orders: use Reset first.

The same list of slots and colours always gives the same animation.

The bar at the bottom has play and pause, a time slider, the speed and, for a single timeline, a loop switch.

Options in the address:

| Option | Effect |
|---|---|
| `orders=B2,A1` | makes these orders |
| `timeline=demo` | plays `timelines/demo.json`; an order from the panel then takes its place |
| `t=40` | starts at 40 s |
| `play=0` | starts paused |

## A factory in Python

With `factory_io.sim.mock_factory` the page decides nothing. The factory in Python (`factory_state/`) has the orders and the
time. It tells the page 20 times a second which orders there are, how far the movement is and how fast it goes on, together
with the position of the camera (`view()` in `mock_factory.py`). The page puts the same orders of `orders.json` one after the
other and shows them at that place (`live_factory.js`). The real factory is slower than the model, so each part of the movement
is stretched to its measured time (`factory_state/pace.py`).
A click on a slot is a request to the factory. The time slider, the moves by hand and the change of colours are hidden then.
The state of each station comes from Python too. A page without such a factory works as before.

`moments` in `orders.json` says when each thing of an order happens. `factory_state/order_plan.py` ties the states of the
stations to these moments.

## Timeline or targets

`Motion` (`factory_io/camera/page/motion.js`) decides what moves the joints. It has two ways:

- **Timeline**: `play()`, `pause()`, `seek(t)`. Every joint is where the timeline has it at that time.
- **Targets**: `run(move)` and `idle()`. A move is a short list of steps for one station (`moves.js`).
  A step gives joints their targets. The joints go there with a limited speed and acceleration (`drive.js`).

A target can come at any time. The joint goes on from its position and its speed, so there is no jump.
`run(move, { wait: true })` does the move after the one before it. While moves wait, the station works faster.
`play()` brings the joints back to the timeline first. A workpiece stays where the timeline last put it.

A live source only has to call `run()` and `idle()`. `followCamera()` does this already for the camera.
`run()` checks all steps of a move first. A move with a mistake throws an error, and nothing moves.
`setPlayer()` changes the timeline while the page runs.

The page has no build step. `factory_io/camera/page/check.sh` checks the types,
`node --test tests/js/*.test.mjs` tests the motion and the queue. pytest runs these tests; the dev shell has node.
`assets/factory_24v/tools/pack_page.py` packs the page, the model, one timeline and all orders into one HTML file.

## Views of one station

The factory is in the scene once and is moved once. Each view is one more camera on it.

- Each station is a layer of three.js (`stations.js`). A camera draws only the layers that it has.
- Hoses, cables, valves, boards and signs belong to the station that their node name ends in.
  `station_names.js` has the list of the stations.
  The grey ribbons from the PLC belong to no station.
- A workpiece is seen at each station that it is at now.
- The widgets (`widgets.js`) are small cameras. A click gives the layer of that station to the large picture.
- A widget is drawn again only when something at its station moved, and one widget for each frame.

## Timeline format

```json
{
  "name": "demo",
  "duration": 84.3,
  "made_from": "3f0c...",
  "tracks": {
    "hbw_travel": [[0.0, 23.1], [15.1, 290.7, 0.2]],
    "sld_belt": [[59.4, 0.0], [65.1, 872.3]]
  },
  "attach": [
    [7.5, "container_A1", "hbw_fork"],
    [56.6, "workpiece_A1_white", "mpo_belt", [346.2, 72.8, -189.3]]
  ]
}
```

- `duration`: seconds.
- `tracks`: one list of keys `[t, value]` for each joint of `joints.json`.
  Times are seconds and increase. Values are in the unit of the joint (mm or degrees) and stay in its range.
- Between two keys `[t, value]` the speed is constant.
- A key `[t, value, ramp]` is a move of a motor: on the way to this key the joint speeds up for `ramp` seconds,
  runs at a constant speed, and brakes for `ramp` seconds.
- Before the first key, a joint has the value of the first key. After the last key, it has the value of the last key.
  A joint without a track is in its exported pose (`rest`).
- A continuous joint (belt roller, saw) also has angle keys, in degrees.
- `attach`: hand-overs `[t, node, new holder]` in time order. From time `t`, the node moves with its new holder.
  - The node keeps its place in the world at that moment.
  - With a fourth element `[x, y, z]` (mm, glTF axes of the world), the node jumps to that point first.
    Use it where the model has no motion for the way, for example a chute.
  - A fifth element is the time in seconds that the node takes to slide to that point. Use it for a chute.
  - If the holder is a belt joint (a joint with `belt_mm_per_deg`), the node does not turn with the roller.
    It moves along the belt by `belt_mm_per_deg` mm for each degree that the roller turns after `t`.
  - A holder can be a joint node, a part (`SLD`, `DPS`, `WORKPIECES`), or another workpiece node.
- `slot_changes`: what an order does to the slots of the warehouse, `[t, slot, state]`. The page shows the state.
- `output`: `[t, node]`, the piece that stands at the output from time `t`. It goes away when the next order begins.
- `made_from`: a hash of `joints.json` and of all part files. A test fails when a file is older than the parts.
  Another test makes all files again and compares them.

`assets/factory_24v/timelines/playback.py` has the same rules in Python, for the tools and the tests.

The state at a time depends only on that time. The page computes each hand-over once, in time order, when it loads the timeline.
Thus a move of the time slider backwards gives the same picture as playing up to that time.

## The camera

The joints `pan` and `tilt` of the camera station follow the live position on `i/ptu/pos` while there is one,
or a fixed pose from the address (`?pan=30&tilt=-20`, in the degrees that the unit reports). Without these, the timeline moves the camera.
The degrees of the unit are not real degrees (`docs/camera/pan_tilt_unit.md`). The joints and the timelines use the real ones.
An order turns the camera to each hand-over. It cannot turn as far as columns 2 and 3 of the warehouse and stops at its limit there.

## Hoses

A hose node with the extras `flex_points` and `flex_radius_mm` is drawn as a tube through its control points
(centripetal Catmull-Rom curve). Each control point is `{"node": name, "mm": [x, y, z]}`: millimetres in the local frame of
the named node, in Blender axes (see the section "Flexible hoses" in `parts/pneumatics.md`).
The page hides the exported mesh of the hose and draws a tube of its own (`factory_io/camera/page/tube.js`). When one of
the points moves, it writes the new places into the same tube. Do not make a new geometry in each frame: that is slow.
In the exported pose the tube and the exported mesh are the same curve.
Now: `hose_vgr_vacuum`, `hose_mpo_vacuum`, `hose_mpo_ejector`, `hose_mpo_lower`, and wires that ride with an axis.
The renderers in Blender do the same: `assets/factory_24v/posing.py`.

## The orders

One command makes all timelines again. Run it after each build of the parts:

```
uv run python assets/factory_24v/timelines/make_orders.py
```

| File | Content |
|---|---|
| `orders.json` | 27 orders: each of the 9 slots with each of the 3 colours, one line for each |
| `demo.json` | the order of slot A1 alone |
| `order_white_20261130.json` | the recorded order (see below) |

`order.py` makes one order. It has one function for each step:

1. `fetch_container`: the crane of the warehouse puts the container of the slot on the conveyor. The belt brings it to the gripper.
2. `take_puck`: the gripper takes the puck out. `return_container`: the empty container goes back to its slot.
3. `load_oven`: the gripper puts the puck on the feeder of the oven.
4. `bake_and_cross`: the oven bakes. The crane of the oven puts the puck on the turntable.
5. `saw` and `eject_to_belt`: the turntable brings the puck to the saw and to the belt, and then turns back.
6. `sort_puck`: the ejector of the colour pushes the puck into its bin.
7. `deliver`: the gripper holds the puck on the NFC reader and then takes it to the output of the delivery station.

The positions come from the named poses (positions of the PLC). Where these are not exact enough, `order.py` measures on the
part files: how far a lift goes down, how far a belt runs. All stations end where they began: the arm of the gripper to
the front (pose `VGR.idle`), the crane of the oven over the turntable (`MPO.idle`), the crane of the warehouse at its switches (`HBW.idle`).

**Speeds.** Each `Joint` in `joints.py` has its speed, its acceleration and the source of these numbers. The order
and the page both read them from `joints.json`. A move of 100 mm at 18 mm/s needs 5.8 s, so slot A1 is faster than A3. The camera
frames show about half the speed of the data sheet, which is for a motor without load.

| Move | Order | Recording |
|---|---|---|
| Start until the container of A1 is at the gripper | 24 s | 26 s |
| The same for B3 | 44 s | 46 s (`errors/color_recognition_failure`) |
| Gripper turns from the front to the conveyor | 17.7 s | 16.8 s |
| Gripper from the conveyor to the oven | 14.7 s | 14.0 s |
| Puck in the oven until the crane is there | 16.8 s | 15.2 s |
| Turntable: from the puck on it until it is back | 11 s | 9 s (`errors/color_recognition_failure`) |
| Whole order, A1, white | 157 s | 160 s |

**Waits.** A cup stands 1.5 s on a puck before it lifts it, because the vacuum has to build up, and 1 s after it has set it
down. The gripper holds the puck 8.3 s over the NFC reader. The first and the last are read off the recording; the second
is an estimate. With them no moment of the order is more than 7 s away from the recorded one.
The time for baking (4 s) is not measured. The turntable stands 4 s at the saw, as in the frames.

**The queue.** `order_queue.js` in the page says what a click and Reset do. `orders.js` puts the orders one after the other.
The slots and the colours come from `orders.json`. An order must begin where the one before it ended, or the page
stops with an error. Belts and the saw go on from the angle they have. When the next order begins, the last puck moves from the output
to a row on the grey board beside the delivery station, three pucks on each place (`shelf` in `orders.json`).
`make_orders.py` stops with an error if a place of this row is not free.

## A recorded order

`assets/factory_24v/timelines/from_recording.py` makes a timeline from a recording with `all_topics.jsonl`:

```
uv run python assets/factory_24v/timelines/from_recording.py datasets/recorded/order_white_20261130
```

- The moves are those of `order.py`. The recording says when they happen.
- `make_orders.py` runs this script for each file in `observed/`. The file names the slot that the order took.
- Each station has its own clock. The clock goes through the moments that the recording shows:
  the station states, the stock, the order state and the NFC reader.
- `observed/NAME.json` beside the script has moments that a person or a script read off the camera frames, with
  the two frames that show each. They win over the messages: the station states come every 2 s, and
  `active` says that a station has the workpiece, not that it moves.
- `pan` and `tilt` are the recorded positions of the camera, converted to real degrees.
- The recording has no axis positions. Between two moments, the moves are a model and not a measurement.
- The section `recorded` of the file lists all moments, and which of them come from the messages (`from_recording`) or the frames (`from_frames`).

## Known limits

- The belts of the MPO and of the sorting line run link by link (`links` in `joints.json`). The belt of the HBW is two smooth cords:
  its drum and wheels turn, the cords do not.
- A hand-over does not tilt a piece. The puck slides down the chute without leaning, and cuts about 1 mm into
  the ramp behind the turntable.
- `assets/factory_24v/tools/check_motion.py` lists what passes through what in a timeline. What is left is
  mostly geometry of the 9 V CAD, for example the switches beside the turntable.
- The PLC heights of `vgr_lift` agree with the model within 8 mm (the reject bin does not: 25 mm).
  `order.py` calculates the lift itself.
- The plate of the fork goes into the channel in the underside of the container. Row C needs this: below the container
  the lift would pass its soft limit.
- The tool closes in, but there is no vacuum or contact. A hand-over happens at the time of the timeline, also if the tool is not there.
- In some poses of the grippers a hose passes 10 to 25 mm through the rotor or the vertical arm,
  and its length changes between 94 and 119 % of the length in the exported pose. A real hose keeps its length.
- The speeds of the cylinders and the saw are estimates.
- `check_motion.py` finds these contacts of the machines in an order:
  - the feeder and the crane of the oven press their end switches. This is real;
  - the saw is 3 mm in the puck while it works;
  - on its way onto the belt the puck grazes the roof of the conveyor by 1 mm, for 0.1 s;
  - the gripper grazes a lead at the roof of the warehouse conveyor by 1.5 mm, for less than 0.1 s.
