# Status of the 24 V factory model

State of 2026-12-18. What is done, what is half done, and what could be done next.

## Done

- **Pipeline**: `build.py` builds the stations from the 9 V CAD, applies the joints, then every
  module in `parts/`. It writes one GLB per part, `assembly.json` (where each part goes) and
  `joints.json` (what moves). `optimise.sh` makes the files for the web page (82.9 MB to 7.0 MB).
- **Stations**: the 9 V CAD with its materials repaired, clear cylinder barrels, cut piston rods.
- **Joints**: 21 joints with ranges and named poses from the PLC program ([joints.md](joints.md)).
- **PLC**: the official Siemens housings, two-tone fronts, wired terminals, connection board.
  Position and lean are measured from photo 2 and agree with photo 1.
- **Electronics**: TXT 4.0, five adapter boards, Raspberry Pi, router. Positions are measured
  from the photos; the page of the part says which ones are only partly seen.
- **Base**: tray, frame and black plates at the measured outline, screws at the measured spots.
- **Signs, 24 V valves, cylinder pistons, workpieces, pneumatic hoses** (three hoses follow
  their joints through control points in the glTF extras).
- **Studio**: plain backdrop, fixed exposure, the five photo views, a turntable.
- **Sources**: no public 24 V model exists; all local models are the same 9 V CAD
  ([sources.md](sources.md)). Vendor CAD found for Siemens, TE headers and a Pi 5 board.
- **Photo measurements**: cameras solved for the five photos; overlays of render and photo.

## Half done (not verified)

- **Cables**: the third pass stopped early. It builds, the ribbons follow the moved PLC and
  boards, and no wire flies or crosses bare tray any more (40 wires kept, 33 dropped, so the
  MPO, the gripper crane and the sorting motors have no wires). Not compared with the photos.
  Known defects: the grey ribbons to VGR and SLD cut through the MPO crane rail (x 20..110,
  y 70..100), ribbons touch the LAN cables between PLC and HBW plate. The video shows three
  rainbow ribbons side by side at x about -200, y 220..-25, where the model has the router:
  check the router. Details in [parts/cables.md](parts/cables.md).
- **Viewer and animation player**: the new files are committed (`factory_io/camera/factory.html`,
  `joint_player.js`, `station_pose.js`, `assets/factory_24v/timelines/`, `tests/test_timelines.py`,
  [animation.md](animation.md)). The routes they need are in `viewer.py`, `viewer.html`,
  `tests/test_camera_viewer.py` and `factory_io/README.md`. The tests pass (178 passed,
  5 skipped) and `/factory?timeline=demo` plays an 84 s order.
  Open: `vgr_lift` is 41 to 55 mm too low against the surfaces, pucks jump after the
  ejectors (no chute slope), belt links do not move, frame rate on a real GPU is unchecked.
- **Camera station**: since 2026-12-19 a step of the factory build (`assets/factory_24v/camera_station.py`);
  the page of the station alone shows the part `ssc.glb`. The hand-drawn model and the separate file are removed.
- **Studio second pass**: bevels on the CAD edges and a phone look, render only.
- **Exported model files**: `factory_models/factory_24v/` was built from the code of
  2026-12-18, `ssc.glb` and the merged file from that of 2026-12-19 (21 parts, the merged file, `parts_web/` with 1.66 M triangles and 1833 draw
  calls). Nothing checks that they follow the code: build and run `optimise.sh` again after
  a change. The Siemens housings the PLC needs are in `factory_models/sources/base/siemens/`.
- **Top-down video**: a 123 s video from above was given last. Its measurements, as far as
  they went, are at the end of [notes/from_photos.md](notes/from_photos.md).

## Open decisions (owner)

- Ask fischertechnik for the 24 V CAD (owners get it on request, see [sources.md](sources.md)).

## Could be done next

1. **Restructure**: done on 2026-12-19 as far as the owner wanted it. Downloads are in
   `factory_models/sources/base/` (read by the build) and `sources/ref/` (not read); the camera
   station is part of the factory build. The scripts stay in `assets/factory_24v/`.
   Still open: rename `detail_mpo_sld.py` to `cylinder_pistons.py`.
2. **Finish the video measurements**. Settled: the board size is the data sheet's 1140 x 740
   (the video gives a side ratio of 1.485 +-0.02 for the case; the 1195 x 757 from photo 1
   was lens distortion, so readings near the left edge of photo 1 are about 35 mm off).
   Not done: frame cameras (the pose solver took the mirror solution; take the other IPPE
   solution), orthophotos, the adapter boards hidden in the photos, the MPO board against
   the saw tower, the cable routes from above, a motion log as a reference timeline.
3. **Cables**: more and shorter wires that hug the frames; seven components have no wires.
4. **FBX as station source**: `factory_models/sources/ref/modular_gui/Gesamtmodell_5_18_09.fbx` has named
   parts and axis groups and 36 % fewer triangles. Try it behind a flag, switch only if
   nothing looks worse ([notes/local_models.md](notes/local_models.md)).
5. **Coincident CAD faces** (NFC controller, gripper turntable gear) flicker in the viewer.
6. **Camera simulation**: a `FrameSource` for `factory_io/sim/mock_camera.py` that draws the
   model at the pose of the camera (a panorama per time step, cut per pose), a geometric
   check of what a pose sees, and a comparison with the 49 recorded poses.
7. **Timeline from recorded MQTT runs**, so the model replays a real order.
8. **Photogrammetry on site** ([capture.md](capture.md)): a ruler, printed tags, a photo set.
9. **Clean-up**: `ruff check assets/factory_24v` has findings; the scripts in
   `assets/factory_24v/tools/` are scratch tools and still name `/dev/shm` paths.

## Where things are

- `notes/`: raw research notes of the agents (measurements, vendor CAD, raylib, local
  models). Not edited; they name scratch paths that may be gone.
- `/dev/shm/factory_24v_work/`: scratch (photos, video, manuals, vendor STEP files, renders).
  It does not survive a reboot. The photos and the video show people and stay out of the repo.
