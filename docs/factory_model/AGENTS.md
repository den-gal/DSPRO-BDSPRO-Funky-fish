# Work on the 3D model of the factory: rules for coding agents

Read `README.md` in this folder first. This page has what you must know
before you change the model.

## Contract of a part

- A part is one top-level node below the root `factory_24v` and one file
  `factory_models/factory_24v/parts/<name>.glb` (name in lower case).
- A part file is in the frame of the finished model: metres, glTF axes
  (Y up), the underside of the tray at Y = 0. Loading all files at their
  own coordinates gives the factory.
- `assets/factory_24v/assembly.json` lists the parts. `build.py` adds an
  entry for a new part and never changes an entry that exists. A part with
  `"locked": true` was changed by hand: do not rebuild it, do not unlock it.
- Node names are an interface. The twin and the viewer address `pan`,
  `tilt`, `optical_centre`, the joint nodes of `joints.md` and the
  workpiece nodes. Do not rename them.

## Frame and units in the scripts

- Part scripts draw in the frame of the 9 V CAD, in millimetres: X to the
  sorting line, Y to the back (multi-processing station), Z up. The board
  top is Z = 63 (`kit.TRAY_TOP`), the top of the station plates Z = 71.
- Only `kit.py` converts to metres. `build.py` shifts the model down so
  that it stands on Z = 0; `parts/base.py` gives the height (`UNDERSIDE_Z`).
- Blender (x, y, z) is glTF (x, z, -y).

## How to add or change a part

1. One file `assets/factory_24v/parts/<module>.py` with `build(factory)`.
   `build.py` finds every module in `parts/`. Each `kit.group` directly
   below `factory` becomes a part.
2. Draw with the helpers of `kit.py` (box, cylinder, prism, tube, ribbon,
   text). Colours are names of `kit.PALETTE`; add a colour there, do not
   make a material in the module.
3. A part script does not read the objects of the CAD. It uses
   coordinates, with a comment that names the CAD node they were measured
   on. Only the modules of `stations/` and `joints.py` change the CAD.
   A part of the CAD that our factory does not have, or that a part script
   draws anew, is left out in one of two places: its `node` is `null` in
   `stations/nodes.json`, or its station module leaves it out. A part
   script never deletes CAD geometry. A part that must move with an axis
   hangs its objects on the joint node of `joints.py`. Give its points in
   the frame of the factory at the pose of the CAD and convert them when
   you build: a joint node can be turned (`turned` in `joints.py`).
4. Say where each number comes from: data sheet (file, page), photo
   (number), or estimate. Put it in a comment and in the page of the part.
5. Look at the result. Render the part alone, then in the factory, from a
   viewpoint of a reference photo, and compare:

   ```
   blender -b -P assets/factory_24v/build.py -- --no-cad --no-export \
       --parts base,<module> --renders /tmp/look --views plc_side --samples 16
   blender -b -P assets/factory_24v/build.py -- --no-export \
       --renders /tmp/look --views front
   ```

   `--view NAME=EX,EY,EZ/TX,TY,TZ/LENS` gives a viewpoint of your own
   (metres, lens in mm). `studio.py` has the named views.
6. Update `docs/factory_model/parts/<name>.md`. Keep the outline of the
   other pages.

## Limits

- The model is loaded in a browser. A part that we draw has about 150 000
  triangles at most. Bevel only what is large enough to see.
- Use no image files as textures. Lettering is `kit.text`.
- Use no random numbers without a fixed seed. Two builds give the same files.
- Only ASCII in code. A comment says why, not what.
- The reference photos are not in the repository. One of them shows faces.
  Do not add them.
- `factory_models/` is in Git LFS.

## Several agents at a time

- One writer for each file. A second agent gets a module of its own.
- `kit.py`: add entries to `PALETTE` only. A helper that only one module
  needs stays in that module.
- A render uses all processor cores. On a shared machine, limit Blender
  with `-t 8` and run few renders at a time.
