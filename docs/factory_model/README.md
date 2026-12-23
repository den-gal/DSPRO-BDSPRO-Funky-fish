# 3D model of the factory

A model of our factory (Training Factory Industry 4.0 24V with PLC S7-1500,
Art. 560840) for the digital twin and for pictures. Status: 2026-12-23.

The model is a set of parts. Each part is one glTF file. A list says which
parts belong to the model, and one command puts them together.

```
assets/factory_24v/            how the model is made (Blender scripts)
  build.py                     makes the part files and joints.json
  assemble.py                  puts the part files together into one file
  optimise.sh                  makes the part files for the page, with the light of the room traced into them
  light/, light.json           what optimise.sh runs, and the room (light.md)
  assembly.json                the list of the parts
  layout.py                    where things stand that more than one script needs, with sources
  joints.py                    the moving axes: ranges, speeds, named poses (data only)
  joint_nodes.py               puts the axes into the model and moves them
  kit.py, curves.py            drawing helpers and colours; smooth curves for cables and hoses
  stations/                    one script per station: what differs from the CAD
    cad.py, nodes.json         reads the CAD; which piece of it belongs to which node
  parts/                       one script per part that we draw ourselves
  cabling/                     helpers of parts/cables.py
  verify/                      compares the model with data sheets and pictures; judge/ for blind rounds (verify.md)
  studio.py                    views and render settings for preview pictures, in the light of light.json
  glb.py, posing.py            read the part files; set them to a pose (posing.py in Blender)
  timelines/                   recorded and generated orders (animation.md)
  tools/                       video of a timeline, collisions, page in one file, tags for the visit
factory_models/factory_24v/    the result (Git LFS)
  parts/NAME.glb               one file per part
  parts_web/NAME.glb           the same parts with traced light, and light.glb, for the page (optimise.sh)
  factory_24v.glb              all parts in one file; may be older than the parts (status.md)
factory_models/sources/        downloads (Git LFS)
  base/                        what the build reads: the 9 V CAD, the Siemens housings
datasets/external/             pictures, manuals, data sheets, other CAD: `uv run python -m datasets.fetch` (not in git)
docs/factory_model/
  parts/NAME.md                one page per part: sources, dimensions, open points
  joints.md                    the moving axes
  animation.md                 how the model plays an order
  look.md                      colours and gloss, and how they were found
  light.md                     the light on the page: what is traced, what the page works out
  verify.md                    how to check the model against documents and pictures
  sources.md                   what the model is built from; no public 24 V model exists
  capture.md                   what to photograph and measure at the factory on the next visit
  visit_steps.md               the visit step by step, with pictures (img/visit/)
  status.md                    what is done, what is half done, what could be done next
  notes/                       raw research notes of the agents (measurements, vendor CAD)
  AGENTS.md                    the rules for work on the model, for coding agents
```

## Where the parts come from

- The stations (HBW, VGR, DPS, MPO, SLD, SSC, ENV) are fischertechnik's CAD
  of the 9 V factory. No CAD of the 24 V factory is public. The scripts in
  `stations/` say what stands elsewhere, has another colour or is missing on ours.
- What only the 24 V factory has is drawn by scripts, from photos of our
  factory and from data sheets: the tray, the PLC, the TXT 4.0 controller,
  the adapter boards, the cables, the hoses, the workpieces.
- Every part says in its `source` property where it comes from. The page of
  the part says which dimensions are measured and which are estimates.

## How to make the model

Blender 5 is necessary. It is not in the dev shell.

```
nix shell nixpkgs#blender -c blender -b -P assets/factory_24v/build.py
nix shell nixpkgs#blender -c blender -b -P assets/factory_24v/assemble.py -- --renders /tmp/pictures
```

The first command writes the part files and `joints.json` and takes about three
minutes. The second one writes `factory_24v.glb` and five pictures: four from
the places where our photos were taken, one from above.

The page reads its own part files. After a build, make the timelines and these files again:

```
uv run python assets/factory_24v/timelines/make_orders.py
assets/factory_24v/optimise.sh            # --draft for a first look
```

`optimise.sh` traces the light of the whole factory anew, because each part throws light and shadow on the others. That takes one
and a half hours in the background. After a small change of colours only, `--keep-light` does it in minutes ([light.md](light.md)).

To change one part, change its script and look at that part alone. This is
faster and writes no part files:

```
blender -b -P assets/factory_24v/build.py -- --no-cad --parts base,plc --renders /tmp/look --views plc_side
```

Then write its file. Everything is built, but only this part is written:

```
blender -b -P assets/factory_24v/build.py -- --parts plc
```

At last compare it with our photos ([verify.md](verify.md)).

## How to change a part by hand

Open `factory_models/factory_24v/parts/NAME.glb` in Blender, change it, and
export it to the same file. Then set `"locked": true` for the part in
`assembly.json`. `build.py` does not write a locked part again.

To move a part, set its `translation` (metres) or `rotation` (quaternion)
in `assembly.json`. The axes are those of glTF: Y is up.

## How to see the model

```
uv run python -m factory_io.camera.viewer
```

The page of the viewer loads the parts from `assembly.json`.
