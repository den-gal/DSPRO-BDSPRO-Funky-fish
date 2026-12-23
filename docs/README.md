# Docs

Findings about the factory and the figures that explain the project.
Code is documented next to the code (`factory_io/README.md`, `nes/README.md`,
`experiments/README.md`, `datasets/README.md`).

| Path | Content |
|---|---|
| `camera/pan_tilt_unit.md` | How the pan-tilt camera is controlled and how it behaves, measured on the real unit. |
| `camera/model.md` | The 3D model of the camera station and how to build it again. |
| `factory_model/` | The 3D model of the whole factory: how it is made, one page per part, rules for agents. |
| `order_run/observations_20261204.md` | What the order and delivery recordings of 2026-12-04 showed. |
| `node_red_dump/INDEX.md` | A map of the Node-RED flows of the factory. The export itself is on the share (`datasets.fetch node_red_dump`). |
| `diagrams/` | The figures below, and `project_diagram.drawio`. |
| `superpowers/` | Design notes and implementation plans of single changes. They record a decision, not the current state. |

## Figures

Every figure exists as `*_light.png` and `*_dark.png`. They were drawn for the
midterm presentation of work package 4 (2026-12-06).

### Project structure

![Project structure](diagrams/project_structure_light.png)

The factory publishes on MQTT. NES queries read it, and the camera control
query writes the move commands back to the broker. Python only wraps NES.

Two parts of the figure are the plan and not the code of today:

- `nes-repl-embedded`: `nes/worker.py` starts `nes-single-node-worker` and
  `nes-repl` as two processes.
- The dashed boxes and arrows: ML inference feeding the camera control, and
  the 3D models of the stations in the twin.

### Simulated setup

![Simulated setup](diagrams/simulated_setup_light.png)

How the loop runs without the factory: `factory_io/sim/replay.py` publishes a
recording on the local broker, and `factory_io/sim/virtual_camera.py` stands in
for the Node-RED flow, the PLC and the physical camera. Newer than the figure:
`factory_io/sim/virtual_factory.py` can take the place of the replay, and the feed of
the camera can be the 3D model instead of the room. The figure also has the old names: its
mock MQTT broker is the local broker, its mock camera the virtual camera.

### Camera range

![Camera range](diagrams/camera_range_light.png)

Pan and tilt limits and the pose of every station. The numbers are in
`camera/pan_tilt_unit.md` and `factory_io/camera/ptu_position.py`.

### Station poses

![Station poses](camera/img/station_poses_light.png)

One real frame per station pose, picked by hand from the recordings of
2026-12-04. The poses are `NAMED_POSITIONS` in
`factory_io/camera/ptu_position.py` and need further calibration: HOME and
VGR show nearly the same view, and the gripper robot moves through the views
of the other stations.

### Camera model in the viewer

![Camera model in the viewer](camera/img/viewer_with_room_view.png)

`factory_io/camera/viewer.py` turns the 3D model with the reported pose. The
small picture is the frame of the virtual camera: a room with one marker per
station.

### Evaluation plan

![Evaluation plan](diagrams/evaluation_plan_light.png)

The two measures planned for the tracking: the latency from "station active"
to the first frame that matches, and the accuracy of the match. Not
implemented yet.
