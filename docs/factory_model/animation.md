# Animation of the factory model

The page `/factory` of `factory_io/camera/viewer.py` moves the model. Three plain files describe a movement:

| File | Says | Made by |
|---|---|---|
| `assets/factory_24v/assembly.json` | where the parts are | `build.py` |
| `assets/factory_24v/joints.json` | what can move, and the named poses | `joints.py` (rule: `joints.md`) |
| `assets/factory_24v/timelines/NAME.json` | what moves when | by hand, or a script such as `make_demo.py` |

The model files have no glTF animations.
One clock drives all joints. Thus all parts stay in step.
A live source (for example the camera position on MQTT) sets a joint in the same way as the timeline.

## How to see a timeline

```
uv run python -m factory_io.camera.viewer
```

Open http://localhost:8137/factory?timeline=demo.
The bar at the bottom has play and pause, a time slider, the speed and a loop switch.
More options in the address: `t=40` starts at 40 s; `play=0` starts paused.

## Timeline format

```json
{
  "name": "demo",
  "duration": 84.3,
  "tracks": {
    "hbw_travel": [[0.0, 23.1], [4.5, 290.7, "ease"]],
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
- Between two keys the value changes linearly. The flag `"ease"` on a key makes the change up to that key start and stop smoothly.
- Before the first key, a joint has the value of the first key. After the last key, it has the value of the last key.
  A joint without a track stays in its exported pose (`rest`).
- A continuous joint (belt roller, saw) also has angle keys, in degrees. A key with no `"ease"` gives a constant speed.
- `attach`: hand-overs `[t, node, new holder]` in time order. From time `t`, the node moves with its new holder.
  - The node keeps its place in the world at that moment.
  - With a fourth element `[x, y, z]` (mm, glTF axes of the world), the node jumps to that point first.
    Use it where the model has no motion for the way, for example a chute.
  - If the holder is a belt joint (a joint with `belt_mm_per_deg`), the node does not turn with the roller.
    It moves along the belt by `belt_mm_per_deg` mm for each degree that the roller turns after `t`.
  - A holder can be a joint node, a part (`SLD`, `DPS`, `WORKPIECES`), or another workpiece node.

The state at a time depends only on that time. The page computes each hand-over once, in time order, when it loads the timeline.
Thus a move of the time slider backwards gives the same picture as playing up to that time.

## The camera

The joints `pan` and `tilt` of the camera station follow the live position on `i/ptu/pos` while there is one,
or a fixed pose from the address (`?pan=30&tilt=-20`). Without these, the timeline moves the camera.
The demo turns the camera to each hand-over.

## Hoses

A hose node with the extras `flex_points` and `flex_radius_mm` is drawn as a tube through its control points
(centripetal Catmull-Rom curve). Each control point is `{"node": name, "mm": [x, y, z]}`: millimetres in the local frame of
the named node, in Blender axes (see the section "Flexible hoses" in `parts/pneumatics.md`).
The page hides the exported mesh of the hose. It builds the tube again when one of its points moves.
In the exported pose the tube and the exported mesh are the same curve.
Now: `hose_vgr_vacuum`, `hose_mpo_vacuum`, `hose_mpo_feeder_piston`.

## The demo

`assets/factory_24v/timelines/make_demo.py` writes `demo.json`: one order cycle with the puck of slot A1.

1. The HBW takes the container out of slot A1 and puts it on its conveyor. The belt brings it to the gripper.
2. The VGR takes the puck from the container and puts it on the oven feeder.
   Meanwhile the container goes back to slot A1.
3. The oven bakes. The crane of the MPO puts the puck on the turntable. The saw works.
4. The ejector of the turntable pushes the puck onto the conveyor. The conveyor and the sorting line carry it to the white ejector.
   The ejector pushes it to the chute. The puck then is in the white bin.
5. The VGR takes the puck to the output of the delivery station.

The horizontal positions come from the named poses (positions of the PLC).
The script finds on the part files how far a lift must go down to take or set down a puck, and how far a belt runs.
It needs part files that contain the joint nodes:

```
uv run python assets/factory_24v/timelines/make_demo.py --parts-dir DIR/parts --joints DIR/joints.json
```

The durations are plausible values. Nobody has measured them.

## Known limits

- The belts themselves do not move. Only the drive rollers turn. A workpiece on a belt moves as described above.
- The chutes of the sorting line have no slope in the model. After the ejector, the puck jumps into its bin.
  After the ejector of the turntable, the puck jumps about 2 cm to the middle of the conveyor.
- The lift heights of the VGR poses do not agree with the model. With the PLC value the cup is
  41 to 55 mm too low (oven feeder, white bin, delivery station). The demo calculates the lift itself.
  At the conveyor of the HBW, even the top position of the lift is about 30 mm too low.
  There the cup goes into the puck. Check the zero of `vgr_lift` in `joints.py`.
- The tool closes in, but there is no vacuum or contact. A hand-over happens at the time of the timeline, also if the tool is not there.
- In some poses of the grippers a hose passes 10 to 25 mm through the rotor or the vertical arm,
  and its length changes between 94 and 119 % of the length in the exported pose. A real hose keeps its length.
- The durations, the speeds of the belts (30 to 40 mm/s) and the baking time are estimates.
