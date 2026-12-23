# 3D model of the camera station

Status: 2026-12-22. The camera station is a part of the model of the factory (`docs/factory_model/`).
Its shape comes from the CAD data of fischertechnik. Colours, lamps, lens glass and cables are drawn from photos of our station.

## Purpose

The model shows the camera station of the factory in three dimensions.
A viewer turns the model when the camera moves.
The viewer reads the position from the MQTT topic `i/ptu/pos`.
Thus the same model follows the real camera and the virtual camera.

## Files

| File | Content |
|---|---|
| `assets/factory_24v/stations/camera_station.py` | Gives the station of the CAD its joints and the extras of our station. A step of `assets/factory_24v/build.py`. |
| `factory_models/factory_24v/parts/ssc.glb` | The model in glTF format: the part SSC of the factory. The unit is the metre. Stored in Git LFS. |
| `factory_models/factory_24v/parts_web/ssc.glb` | The same part for the page, with the light of the lab in it (`docs/factory_model/light.md`). |

The photos of the real station are on the share (`uv run python -m datasets.fetch factory_photos`).

## How to make the model again

The camera station is made with the factory. Blender is necessary. It is not in the dev shell.

```
nix shell nixpkgs#blender -c blender -b -P assets/factory_24v/build.py
assets/factory_24v/optimise.sh
```

The first command writes all parts of the factory, `ssc.glb` among them. It takes about two minutes.
The second command writes the files for the page.
`docs/factory_model/README.md` describes the build.

## How to see the model move

```
uv run python -m factory_io.camera.viewer
```

The command serves a page at http://localhost:8137. The page shows the model at the position on `i/ptu/pos`.
The viewer reads the broker of `FACTORY_BROKER_URI`. It does not publish. Thus it is safe on the real factory.
With the local broker and the virtual camera, a command on `o/ptu` moves the model.
The position feed has no positions between two poses. The page turns the model at 90 degrees for each second to show a movement.
The numbers on the page are always the reported values. The model turns to the real angles (see `pan_tilt_unit.md`, "The degrees of the unit are not degrees").
Add `?pan=30&tilt=-20` (reported values) to the address to see a fixed pose without a feed.
The page uses three.js. The dev shell supplies it in `THREE_JS_DIR`.

http://localhost:8137/factory shows the whole factory with the same camera station, from the same feed.
It loads the parts that `assets/factory_24v/assembly.json` lists, from `factory_models/factory_24v/`, the light parts first.
The page of the station alone shows the part SSC of the same list.
A part file that is missing is listed as missing; the other parts are shown.
The box "Model, seen by the camera" shows the model from the node `optical_centre`, beside the latest frame.
That view has the measured field of view: 49.5 degrees wide and 38.1 degrees high (focal length 347.3 pixels at 320 x 240).
`virtual_camera --model-view` publishes this view as `i/cam` (`factory_io/README.md`).
The real lens also bends straight lines a little (k1 = -0.17). The view does not show this: near its corners, things are some pixels off.
Other options in the address: `?station=SSC` starts at a station, `?quality=full` always the whole picture, `?quality=fast` for a slow computer, `?lens=0` without the view of the camera, `?exposure=1.2`.

## Model from the CAD data of fischertechnik

The CAD model of the factory is on the Internet in some research repositories. It is the property of fischertechnik.
fischertechnik gives it to owners of a factory on request.

`assets/factory_24v/stations/camera_station.py` takes the camera station of such a model and gives it the nodes and axes of the section "Structure of the model".
The build of the factory reads `factory_models/sources/base/modular_gui/Gesamtmodell_5_18_09.fbx`.

The folder `factory_models/` is stored in Git LFS. Put a CAD model from the Internet in `factory_models/sources/base/` if a script reads it, each source in its own folder. If no script reads it, it goes on the share and not into git: `uv run python -m datasets.fetch cad_sources` gets those models.

| Folder | Content | Source in the references |
|---|---|---|
| `datasets/external/cad_sources/ref/imt_atlantique/` | Full factory, glTF binary | IMT Atlantique |
| `datasets/external/cad_sources/ref/smart_factory_digital_twin/` | Full factory, glTF with a `.bin` file of 400 MB | jonathangu0 |
| `factory_models/sources/base/modular_gui/` | Full factory, FBX, one object per piece; the build reads it | TomasSedlacek99 |
| `datasets/external/cad_sources/ref/sintef_sindit/` | Four stations, STEP. Blender cannot read STEP. | SINTEF |
| `datasets/external/cad_sources/ref/aws_lowpoly/` | Simple model made by hand | FabianBellgardt |
`camera_station.py` was made for the file `training_factory_industry_simplified.glb` of IMT Atlantique
(https://gitlab.imt-atlantique.fr/cexi-ha/godot/packages/fischertechnik-training-factory-industry, branch `dev`).
In that file the camera station is the node `MPOSensorUnit`.

Values from the CAD model that were different in the earlier model drawn by hand:

| Item | CAD model | Model drawn by hand |
|---|---|---|
| Tilt gear | outer diameter 47.6 mm (30 teeth) | 40 teeth, radius 30 mm |
| Height of the tilt axis above the pan joint | 67.3 mm | 72.5 mm |
| Lens | 20.6 mm to the right of the pan axis | on the pan axis |
| Pose in the file | pan -1.2 degrees, tilt -12.3 degrees | pan 0, tilt 0 |

The script turns the camera to pan 0 and tilt 0. It finds the two axes and the lens from round faces in the mesh.

## Structure of the model

The model has three levels. Each level is a named node in the glTF file.
The file has 50 nodes. The names that start with `MPO` are those of the CAD.

```
SSC                      the part: where the station stands in the factory
`-- camera_station       fixed; the frame of the rules below
    |-- MPOSensorUnit    structure, pan motor, gear, lamps, switch of the pan axis
    |-- lamp_wiring      leads of the lamps and the pan motor
    |-- usb_cable_fixed  USB cable below the turntable
    `-- pan              turns about the vertical axis
        |-- MPORotor         turntable, cheeks, tilt motor
        |-- m2_wiring, pan_back_wiring, usb_cable_pan
        `-- tilt             turns about the horizontal axis
            |-- MPOCameraRotor   tilt gear, camera, lens
            |-- lens_glass, usb_cable_tilt
            `-- optical_centre   the point where a virtual camera goes
```

Rules for a viewer:

- Set only the rotation of the node `pan` and the rotation of the node `tilt`.
- For a pan angle `p` in degrees, turn `pan` by `-p` about the glTF axis +Y.
- For a tilt angle `t` in degrees, turn `tilt` by `+t` about the glTF axis +X.
- At pan 0 and tilt 0, the camera points along the axis -Z of the node `camera_station`.
  In the factory this node is turned: there the camera points to the front of the factory.
- The file does not store the joints at 0. It stores them at the home pose of the unit:
  the property `rest` in the `extras` of each joint node (pan -12.3, tilt -10 degrees). Turn by the angle minus `rest`.
- Pan increases to the right. Tilt increases upward. This agrees with `i/ptu/pos`.
- The angles of the joints are real degrees. The values of `i/ptu/pos` are not: convert them first with `real_angles()`
  in `factory_io/camera/ptu_position.py`, or `realAngles()` in `factory_io/camera/page/camera_lens.js`.
- Each joint node has the properties `joint_axis_gltf`, `range` and `rest` in its `extras`.

Another model can replace this model. It must have the same node names and the same axes.

## Dimensions

The ranges and the camera body apply to our station. The other rows are the values of the earlier model drawn by hand.
The model from the CAD has the values of the CAD (see the table above).

| Item | Value | Source |
|---|---|---|
| Camera body | 45 x 30 x 30.5 mm | Datasheet of the USB camera, part 152522 |
| Grid of the building blocks | 15 mm | fischertechnik standard |
| Pan range | -88.1 to +49.7 real degrees (reported: -88.8 to +89.0) | Measured, `docs/camera/pan_tilt_unit.md` |
| Tilt range | -77.1 to +66.6 real degrees (reported: -88.8 to +88.4) | Measured, `docs/camera/pan_tilt_unit.md` |
| Field of view | 49.5 x 38.1 degrees | Solved on frames, `docs/camera/pan_tilt_unit.md` |
| Camera housing without the lens | 16 mm deep | Estimate from the drawing |
| Slewing ring | 58 teeth, radius 43.5 mm | Drawing. The radius assumes module 1.5. |
| Tilt gear | 40 teeth, radius 30 mm | Drawing. The radius assumes module 1.5. |
| Pinion of the tilt gear | 10 teeth, radius 7.5 mm | Drawing. The radius assumes module 1.5. |
| Height of the base plate above the table | 150 mm | Estimate. No photo shows it clearly. |
| Height of the pan joint above the base plate | 27 mm | Block count from the drawing |
| Height of the tilt axis above the pan joint | 72.5 mm | Block count from the drawing |
| Bottom of the camera above the tilt axis | 31 mm | The camera is on the rim of the tilt gear |
| All other parts | multiples of 15 mm | Block count from the drawing |

The drawing has no dimensions. A block count is correct only if we identified each block correctly.

The datasheet does not say which side of the camera is 30 mm and which side is 30.5 mm.
The model uses 30.5 mm as the depth of the housing and the lens together.

## Open points

1. Measure the height of the tilt axis above the base plate on site.
2. Measure the diameter of the slewing ring and the depth of the camera housing on site.
3. Solved: the field of view of the lens is 49.5 x 38.1 degrees.
4. Solved: at reported pan 0 the camera looks 19 degrees to the right of the front as you face the factory, and 5 degrees down.
   It looks straight to the front at reported pan 25. Zero is only the middle of the travel of each axis.
5. Ask the chair to request the CAD data from fischertechnik. Then the team can share the model.
6. The real station has more cables than the model. The cables in the model are drawn from photos; their routes are estimates.
7. The USB cable has a piece on each joint. The pieces meet on the axes and do not bend when the camera moves.
8. The green lamp is always on, the yellow one and the red one beside it always off. The red lamp "online" (output Q8) can be switched
   on the factory page, under Display or with `online=0` in the address. It is on in our photos and off in the frames.
9. What the camera of the model sees has the look of the frames, not that of our photos: black shadows and strong reds
   (`docs/factory_model/look.md`). The virtual camera sends these pictures.
10. The occupancy plan is not consistent about the motors. See the section below.

## What we found on the Internet

- The CAD model of the factory from fischertechnik is in four public repositories of research groups and students.
  Three of them contain the camera station. fischertechnik did not publish these files and gave no licence for them.
  See "CAD models of the factory" in the references.
- fischertechnik gives the CAD data to owners of a factory on request. One university signed a non-disclosure agreement for it.
- There is no separate CAD file of the camera station. It is a part of the models of the full factory.
- The free demonstration version of "fischertechnik designer" contains its part library as STL files.
  The library has approximately 1500 parts. The name of each file is the article number.
  It contains the USB camera, the slewing ring, the gears and the 9 V encoder motor.
- No model was found for the 24 V encoder motors (144643 and 168988), the TXT 4.0 controller and the 24 V adapter boards.
- The open part libraries contain building blocks and struts only. They do not contain gears, motors or the slewing ring.
- The official source code for the 9 V factory is public. It contains the calibration of the pan-tilt unit:
  centre at pan 925 and tilt 425, end at pan 1500 and tilt 700, position "HBW" at pan 1450 and tilt 290.
  The unit is the encoder step. The reference position is 0.
- The pan motor and the tilt motor are encoder motors. Each axis has a reference switch.
- The station has a green, a yellow and a red lamp and a second red lamp with the name "online".
- The table in the occupancy plan gives motor M1 to the "vertical" axis and motor M2 to the "horizontal" axis.
  The drawing on page 15 of the same plan shows M1 at the slewing ring (pan) and M2 at the tilt gear.
  The model follows the drawing. Do a test on site before you use the names M1 and M2 in code.
- Libraries of single fischertechnik parts exist for OpenSCAD and FreeCAD.
- The program "fischertechnik designer" exports VRML and X3D. It does not export STEP.
- Some sites did not let the search open their pages: Thingiverse, Printables, Cults3D, GrabCAD, 3D Warehouse, TurboSquid.
  The search covered them through search engines only.

## References

Dimensions and behaviour of the camera:

- Datasheet of the USB camera 152522: https://content.ugfischer.com/cbfiles/fischer/Zulassungen/ft/152522-USB-Camera.pdf
- Product page of the USB camera: https://www.fischertechnik.de/en/products/spare-parts/electronics/152522-usb-camera-black
- Entry of the USB camera in the community part database: https://ft-datenbank.de/ft-article/4407
- Measured behaviour of our unit: `docs/camera/pan_tilt_unit.md`
- Conversion and station poses in code: `factory_io/camera/ptu_position.py`

Official source code and interface (9 V factory):

- Repository: https://github.com/fischertechnik/txt_training_factory
- Pan-tilt unit: `TxtSmartFactoryLib/include/TxtPanTiltUnit.h`, `TxtSmartFactoryLib/src/TxtPanTiltUnit.cpp`, `TxtSmartFactoryLib/src/TxtPanTiltUnitCalibData.cpp` in that repository
- Pin assignment: https://github.com/fischertechnik/txt_training_factory/blob/master/TxtSmartFactoryLib/doc/PinAssignmentTXT.md
- MQTT interface: https://fischertechnik.github.io/txt_training_factory_doc/html/md_MqttInterface.html
- Library documentation: https://fischertechnik.github.io/txt_training_factory_doc/html/index.html

Factory, 24 V version:

- Product page, article 560840: https://www.fischertechnik.de/en/products/industry-and-universities/training-models/560840-training-factory-industry-4-0-24v-complete-set-with-plc-s7-1500
- Technical documents: https://www.fischertechnik.de/en/industry-and-universities/technical-documents/simulate/training-factory-industry-4,-d-,0-24v
- Occupancy plan in German: `TDB_Lernfabrik_40_24V-Belegungsplan-DE.pdf` in the same folder as the manuals below.
  Page 15 has the drawing of the camera station. This drawing is the primary source for the layout of the model.
  Page 17 has all inputs and outputs of the camera station.
- Kickoff slides of the course, 2026-10-12, page 21: an image of the camera station without the factory around it
- Manuals from fischertechnik (calibration, commissioning, components, occupancy plans, PLC tasks): the folder `FischerTechnikLearningFactory/` in the repository root, not tracked
- PLC program of another university for the 24 V factory: https://github.com/UALR-CORE-Center/plc_training_factory_24v
- Offer of CAD data on request: https://www.fischertechnikwebshop.com/en-gb/training-factory-industry-4-0-24v-simulation-554868-en-gb and https://www.fischertechnik.biz/fischertechnik-training-factory-4-0-24v

CAD models of the factory (property of fischertechnik):

- Full factory as glTF and Blender file, with a node for each station. The camera station is `MPO/MPOSensorUnit`: https://gitlab.imt-atlantique.fr/cexi-ha/godot/packages/fischertechnik-training-factory-industry (branch `dev`)
- Full 24 V factory as glTF, with a description of the moving axes of each station (`docs/STATIONS.md`): https://github.com/jonathangu0/Smart-Factory-Digital-Twin
- Full factory as FBX, one object per piece. The build of the factory uses this file: https://github.com/TomasSedlacek99/Modular_GUI
- STEP files of the high-bay warehouse, the multi-processing station, the vacuum gripper and the sorting line.
  No camera station. A note in the folder says that fischertechnik has the copyright: https://github.com/SINTEF-9012/SINDIT (folder `learning_factory_instance/binaries_import/`)
- A simple model of the factory made by hand, not from the CAD data: https://github.com/FabianBellgardt/Fischertechnik-Digital-Twin-and-Dashboard-Implementation-Using-AWS
- A model of the vacuum gripper made by a student, as STL and Blender files: https://gitlab.com/YBachmann/digitaler-zwilling-eines-fischertechnik-roboters
- How a student project converted the STEP files to GLB: https://github.com/Florent-JIA/Digital-twin-of-a-Fischertechnik-factory

How to get the CAD data from fischertechnik:

- Offer in the product description: https://www.fischertechnikwebshop.com/en-gb/training-factory-industry-4-0-24v-simulation-554868-en-gb
- Industry Solution Guide 2025, with the address of fischertechnik: https://apps.fischer.de/ecom/fischertechnik/ePaper/Industry-Solution-Guide-2025-EN/
- A thesis that quotes fischertechnik about the non-disclosure agreement: https://riunet.upv.es/server/api/core/bitstreams/97a2b9bf-96c8-450c-ab24-b0223b38cc93/content
- A laboratory that says who can get the models: https://www.edtlab.fr/en/use-cases/uc20-fischertechnik-manufacturing-mbdo-r0-3

Part libraries and tools:

- fischertechnik parts for OpenSCAD (MIT licence; blocks, angle blocks, hubs, axles, struts): https://github.com/tenbaht/fischertechnik
- A second OpenSCAD library (no licence; a generator of compatible parts): https://github.com/Karijn/FisherParts
- Printable copies of blocks, a gear and the mini switch (GPL-3.0): https://github.com/simoninns/Beeb-Bot
- Parametric parts for FreeCAD (page not opened): https://www.thingiverse.com/thing:86301
- fischertechnik designer: http://www.3dprofi.de/en/
- Demonstration version of the designer, with the part library as STL files: http://www.3dprofi.de/downloads/ftdesigner_1_8_2.exe
- Community part files for the designer: https://www.ftcommunity.de/knowhow/ftdesigner/
- Forum thread about the STL files of the designer: https://forum.ftcommunity.de/viewtopic.php?t=3914
- Community part database with article numbers and photos, no 3D files: https://ft-datenbank.de/
- CAD files from fischertechnik for microcontroller housings, the only official STEP files found: https://www.fischertechnik.de/en/maker

Dimensions of parts:

- Groove of the building blocks, with a drawing (ft:pedia 1/2016, pages 8 and 9): https://ftcommunity.de/ftpedia/2016/2016-1/ftpedia-2016-1.pdf
- Measured values of groove and pin: https://forum.ftcommunity.de/viewtopic.php?t=3709
- Measured values of the angle blocks: https://forum.ftcommunity.de/viewtopic.php?t=4087
- Dimensions of the mini switch, the phototransistor, the USB camera and the encoder motors: https://www.studica.com/Images/uploaded/Resources/FT/ft_sim_training_guidev2_6_2020.pdf
- Datasheet of the 24 V encoder motor 144643: https://fiproductmedia.azureedge.net/media/Certification%20Documents/Technical%20Datasheets/fischertechnik/TDB_144643-ENCODERMOTOR24V.pdf
- Official list of single parts with article numbers: https://fiproductmedia.azureedge.net/media/Marketing%20Materials/Part%20lists%20fischertechnik/MA_FISCHERTECHNIK_EINZELTEILLISTE.pdf
- Gears (module 1.5, not read by us): https://www.ftcommunity.de/ftpedia/2012/2012-1/ftpedia-2012-1.pdf
- glTF 2.0 specification (node hierarchy, extras, axes): https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
- three.js 0.170.0, used by the viewer page: https://threejs.org/

Other 3D work on fischertechnik factories:

- Unity simulation of fischertechnik training models (GPL-3.0, no mesh files, not the training factory): https://github.com/ENils1/FTsim-OpenPLC
- Virtual commissioning with Siemens NX from the CAD files, model not public: https://quality-automation.de/en/digital-twin-of-a-model-for-virtual-commissioning/
- NX model made from measurements of the factory, no download: https://ceur-ws.org/Vol-3506/shortpaper09.pdf
- Digital twin in Java, no 3D model: https://github.com/matteo-martinelli/fischertechnik-training-factory-digital-twin
- Case studies with Unity and TIA Portal: https://www.mdpi.com/1424-8220/23/10/4977
- Digital shadow of the factory in a university course: https://www.sciencedirect.com/science/article/pii/S1877050922023389
