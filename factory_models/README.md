# factory_models

3D models of the factory. 

`docs/camera/model.md` has the full list of references and what we know
about each source.

## Structure

```
factory_models/
  factory_24v/                    built here   our 24 V factory, the camera station among its parts
  sources/
    base/                         downloads that the build reads
      modular_gui/                             9 V factory, FBX, one object per piece: our stations
      siemens/                                 housings of the PLC, converted from Siemens STEP
    ref/                          downloads that no code reads; to compare and to look things up
      imt_atlantique/                          9 V factory, glTF, named station nodes
      siemens/                                 the STEP files that base/siemens/ was converted from
      smart_factory_digital_twin/              factory as glTF, most detail
      sintef_sindit/                           four single stations, STEP
      aws_lowpoly/                             simple factory made by hand
```

A download moves from `ref/` to `base/` when a script starts to read it.

## Model built here

Made from `sources/base/` and can be made again at any time. Blender is not in the dev shell;
`nix shell nixpkgs#blender -c blender ...` runs it.

| File | Made by | What it is |
|---|---|---|
| `factory_24v/parts/*.glb`, `factory_24v/factory_24v.glb` | `blender -b -P assets/factory_24v/build.py`, then `blender -b -P assets/factory_24v/assemble.py` | Our factory (Art. 560840) as one file per part and as one file. Stations from the 9 V CAD; tray, PLC, controller, boards, cables, hoses and workpieces drawn from photos and data sheets. Every node has a `source` property. See `docs/factory_model/`. |
| `factory_24v/parts/ssc.glb` | the same build (`assets/factory_24v/stations/camera_station.py`) | The camera station, with the nodes `pan`, `tilt` and `optical_centre`. The viewer (`factory_io.camera.viewer`) shows this part alone on its first page. See `docs/camera/model.md`. |
| `factory_24v/parts_web/*.glb` | `assets/factory_24v/optimise.sh` | The parts again, quantized and compressed, for the page. |

## Downloads (`sources/`)

| Folder | File | Source | Notes |
|---|---|---|---|
| `ref/imt_atlantique/` | `training_factory_industry_simplified.glb` | https://gitlab.imt-atlantique.fr/cexi-ha/godot/packages/fischertechnik-training-factory-industry (branch `dev`) | 9 V factory with TXT controllers. Every station and part is a named node (`HBW`, `MPO`, `MPOSensorUnit`, ...). The names and origins of our nodes come from it (`assets/factory_24v/stations/nodes.json`, made once). |
| `base/siemens/` | `G_ST70_XX_*.glb` (12 files) | https://www.automation.siemens.com/bilddb/ (search by article number; no login) | Housings of the ET 200SP modules, CPU, BaseUnits, BusAdapter and server module, converted with `assets/factory_24v/step_to_glb.py`. `parts/plc.py` reads them. `docs/factory_model/notes/vendor_cad.md` has the article of each file. |
| `ref/siemens/` | `G_ST70_XX_*.stp` (13 files), one `.dxf` | same as `base/siemens/` | The originals of the housings, as downloaded. Convert again with `uv run --no-project --with cadquery python assets/factory_24v/step_to_glb.py IN.stp OUT.glb --colour-by-face` for another level of detail. The rail (`95551V`) is not converted; `parts/plc.py` draws it. The DXF is the only drawing Siemens has of our exact CPU (F-1 PN). |
| `ref/smart_factory_digital_twin/` | `training_factory_official.gltf`, `training_factory_official.bin` | https://github.com/jonathangu0/Smart-Factory-Digital-Twin | 4.7 million triangles. The repository speaks of the 24 V factory, but the geometry shows the layout without PLC. The file requires the extension `NV_materials_mdl`, so Blender imports it only after `extensionsRequired` is removed, and then without colours. `docs/STATIONS.md` in the repository describes the moving axes. |
| `base/modular_gui/` | `Gesamtmodell_5_18_09.fbx` | https://github.com/TomasSedlacek99/Modular_GUI | Whole 9 V factory, one object per piece. Comes into Blender lying on its side. The stations of our model come from it (`assets/factory_24v/stations/cad.py`). |
| `ref/sintef_sindit/` | `hbw.step`, `mpo.step`, `sld.step`, `vgr.step` | https://github.com/SINTEF-9012/SINDIT (folder `learning_factory_instance/binaries_import/`) | Single stations, no input station and no camera station. A note in that folder says fischertechnik has the copyright. Blender cannot read STEP; FreeCAD can. |
| `ref/aws_lowpoly/` | `factory_modell_elements_named.glb` | https://github.com/FabianBellgardt/Fischertechnik-Digital-Twin-and-Dashboard-Implementation-Using-AWS | Made by hand, not from CAD. Blocks only. |

## Not downloaded

- No CAD of the 24 V factory is public. fischertechnik gives it on request
  and under a non-disclosure agreement:
  https://apps.fischer.de/ecom/fischertechnik/ePaper/Industry-Solution-Guide-2025-EN/
  and
  https://riunet.upv.es/server/api/core/bitstreams/97a2b9bf-96c8-450c-ab24-b0223b38cc93/content
- Hand-made FreeCAD models of 24 V parts (encoder motor 144643, mini motor,
  switch, valve, compressor, an adapter board), shapes simplified:
  https://github.com/soham10i/stf-hw
- List of the PLC modules of our factory:
  https://fiproductmedia.azureedge.net/media/Marketing%20Materials/Operating%20instructions/BA_BAUGRUPPEN_SIEMENS_S7_1500_LERNFABRIK_4_0_24V_EN.pdf
- Vacuum gripper as STL and Blender files, 9 V parts:
  https://gitlab.com/YBachmann/digitaler-zwilling-eines-fischertechnik-roboters
