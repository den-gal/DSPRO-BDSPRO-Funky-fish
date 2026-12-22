# Sources: what the model is built from, and what does not exist

Searched on 2026-12-18. The question was: is there a 3D model of the 24 V factory
(Art. 560840) or of one of its 24 V stations that we can use instead of drawing
the 24 V parts ourselves?

## Result

**No public 3D model of the 24 V factory exists.** Not of the whole factory and
not of a single 24 V station (PLC wiring, adapter boards, 24 V encoder motors).
Every twin we found either has no meshes in its repository or is built from the
same fischertechnik CAD of the 9 V factory that we already use.

| What | Where | 24 V? | Use for us |
|---|---|---|---|
| fischertechnik CAD of the 9 V factory, one object per piece (FBX) | `factory_models/sources/base/modular_gui/Gesamtmodell_5_18_09.fbx`; from https://github.com/TomasSedlacek99/Modular_GUI | No, 9 V | **Our stations come from it** (`stations/cad.py`): named groups per axis, separate pieces, 36 % fewer triangles than the IMT file |
| fischertechnik CAD of the 24 V factory | Not published. Given to owners on request: the Industry Solutions Guide 2025 (p. 4) lists "CAD data for creation a Digital Twin" as included with the Training Factory. Contact: fischertechnik-technik@fischer.de | Covers the 24 V products; whether it has the adapter boards is unknown | **The only route to official 24 V geometry. Not requested yet.** |
| IMT Atlantique STEP, converted to glTF | `factory_models/sources/ref/imt_atlantique/`; workflow in https://github.com/Florent-JIA/Digital-twin-of-a-Fischertechnik-factory | The CAD is the 9 V layout, although their real factory is a 24 V one | No script reads it any more. The names and origins of our station nodes come from it: `stations/nodes.json` was made once with its help. It can move to `sources/ref/` |
| Siemens ET 200SP modules, STEP | Siemens image database, no login: `https://www.automation.siemens.com/bilddb/interfaces/searchbymlfb.aspx?source=CAX&mlfb=<article number>` | Yes, the real PLC parts | Geometry of the PLC modules |
| Unity twin of the gripper robot, about 100 single-part STL/X3D files | https://gitlab.com/YBachmann/digitaler-zwilling-eines-fischertechnik-roboters | No, 9 V parts | Not used: no licence stated |
| The other models in `factory_models/sources/ref/`: `smart_factory_digital_twin/` (glTF), `sintef_sindit/` (STEP) | Already in the repository | No. All are exports of the same fischertechnik SolidWorks CAD of the 9 V factory from 2018: old TXT controller at every station, no PLC, no adapter boards, 9 V motors | No 24 V geometry. They agree with the FBX within 1 mm |
| Low-poly factory glb | https://github.com/FabianBellgardt/Fischertechnik-Digital-Twin-and-Dashboard-Implementation-Using-AWS | No | Already in `factory_models/sources/ref/aws_lowpoly/`, not used for the model |
| HSLU thesis (Kilchenmann 2020), Fraunhofer IPT demonstrator, TU Liberec thesis (Hanzlik 2023) | Papers only | 9 V or not stated | Nothing published. They show that fischertechnik hands out the CAD |

Searched without a relevant hit: GitHub (about 200 repositories), GitLab, Zenodo,
Sketchfab, GrabCAD, NVIDIA Omniverse and Isaac, realvirtual.io, Factory I/O,
Visual Components, Tecnomatix, the fischertechnik product and eLearning pages.

## What the 24 V parts are built from instead

In order of trust:

1. **Vendor CAD and data sheets**: Siemens STEP and data sheets for the PLC,
   fischertechnik data sheets for the encoder motor (144643, 60 x 30 x 30 mm),
   TXT 4.0 (90 x 90 x 17.5 mm) and the valve, TP-Link for the router.
2. **fischertechnik manuals of the 24 V factory**: slot order of the PLC, the
   occupancy plans (connectors of the adapter boards, about 128 x 87 mm), the
   PLC connection board with its five ribbon headers (HBW, SSC, MPO, VGR, SLD).
3. **The official PLC program** (`fischertechnik/plc_training_factory_24v`,
   `PLC_SCL_sources/TP/Main.scl`): target positions of the warehouse crane,
   the gripper robot and the camera in encoder counts. One output revolution is
   244.8 counts; the spindles move about 0.0385 mm per count. The warehouse
   columns are 90 mm apart by this calculation and in the CAD.
4. **Our own photos** of the factory: positions of everything that no document
   gives (PLC carrier and its lean, boards, gateway, router, cables, hoses).

Each part page in `parts/` says which of these every dimension comes from.

## Reference photos

- The reference photos show a poster with faces. They are never copied into the
  repository.
