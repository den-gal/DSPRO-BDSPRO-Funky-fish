# 3D model of the factory

A model of our factory (Training Factory Industry 4.0 24V with PLC S7-1500,
Art. 560840) for the digital twin and for pictures. Status: 2026-12-19.

The model is a set of parts. Each part is one glTF file. A list says which
parts belong to the model, and one command puts them together.

```
assets/factory_24v/            how the model is made (Blender scripts)
  build.py                     makes the part files
  assemble.py                  puts the part files together into one file
  assembly.json                the list of the parts
  parts/                       one script per part that we draw ourselves
  camera_station.py            the camera station: joints and what only our station has
factory_models/factory_24v/    the result (Git LFS)
  parts/NAME.glb               one file per part
  parts_web/NAME.glb           the same parts, light, for the page (optimise.sh)
  factory_24v.glb              all parts in one file; may be older than the parts (status.md)
factory_models/sources/        downloads (Git LFS)
  base/                        what the build reads: the 9 V CAD, the Siemens housings
  ref/                         other models of the factory, to compare; no script reads them
docs/factory_model/
  parts/NAME.md                one page per part: sources, dimensions, open points
  joints.md                    the moving axes
  sources.md                   what the model is built from; no public 24 V model exists
  capture.md                   what to photograph and measure at the factory on the next visit
  visit_steps.md               the visit step by step, with pictures (img/visit/)
  status.md                    what is done, what is half done, what could be done next
  notes/                       raw research notes of the agents (measurements, vendor CAD)
  AGENTS.md                    the rules for work on the model, for coding agents
```

## Where the parts come from

- The stations (HBW, VGR, DPS, MPO, SLD, SSC, ENV) are fischertechnik's CAD
  of the 9 V factory. No CAD of the 24 V factory is public.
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

The first command writes the part files and takes about half a minute. The
second command writes `factory_24v.glb` and five pictures from the places
where our reference photos were taken.

To change one part, change its script and build that part only:

```
blender -b -P assets/factory_24v/build.py -- --no-cad --parts plc
```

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
