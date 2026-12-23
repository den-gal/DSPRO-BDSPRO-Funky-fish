"""Drawing helpers shared by the parts of the factory model.

Every length a caller gives is in millimetres, in the frame of the parent
object. Blender data is in metres; the helpers convert. A helper that a second
module needs moves here; one with a single user stays with it. The smooth
curves are in curves.py, the places of the parts in layout.py.

Colours are names of PALETTE. A part that needs a new colour adds it there,
so that one plastic has one colour in the whole model.
"""

import itertools
import math
from collections.abc import Callable, Sequence
from pathlib import Path

import bmesh
import bpy
import curves
import numpy as np
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]

MM = 0.001

# Height of a capital of the font as a share of its size in Blender, and the distance of two lines in heights of a capital.
FONT_CAPITAL, LINE_CAPITALS = 0.509, 1.39

FROM_CAD = "fischertechnik CAD of the 9 V factory"
FROM_PHOTOS = "drawn from photos of our factory; shape simplified, position good to a few centimetres"
FROM_DATA_SHEET = "drawn from the data sheet of the part; position from photos of our factory"

Point = Sequence[float]

# Faces that meet at less than this go on smoothly; those round a tube of six or eight sides, and the two strips of a bevel,
# meet at more.
SMOOTH_DEG, SMOOTH_TUBE_DEG, SMOOTH_BEVEL_DEG = 40.0, 75.0, 50.0

# name: (sRGB hex, metallic, roughness, emission strength). A hex value is the
# colour of the material, not of a pixel: it is fitted on photos 1, 2 and 3
# together with the light that light/ traces and the curve of the phone
# (docs/factory_model/light.md).
PALETTE: dict[str, tuple[str, float, float, float]] = {
    # One red plastic, four surfaces: bricks, the thin plates of the CAD, the clear bent roof plates, and gears.
    "ft_red": ("#a43a30", 0.0, 0.5, 0.0),
    "ft_red_plate": ("#97342c", 0.0, 0.2, 0.0),
    "ft_red_gloss": ("#942c14", 0.0, 0.13, 0.0),
    "ft_red_gear": ("#8c2a1c", 0.0, 0.46, 0.0),
    # Black bricks; the girders and struts, which are greyer and shine wide; the motors.
    "ft_black": ("#161218", 0.0, 0.33, 0.0),
    "ft_black_girder": ("#202328", 0.0, 0.16, 0.0),
    "ft_black_belt": ("#131312", 0.0, 0.4, 0.0),
    "ft_black_motor": ("#13161b", 0.0, 0.45, 0.0),
    # The base plates dip around every slot, so they show the lamps from everywhere, unlike the bricks on them (photos 1 to 3).
    "ft_plate": ("#1e2427", 0.0, 0.38, 0.0),
    "ft_yellow": ("#dea433", 0.0, 0.2, 0.0),
    "ft_green": ("#426e52", 0.0, 0.21, 0.0),
    "ft_blue": ("#1653a1", 0.0, 0.18, 0.0),
    "ft_white": ("#b3b2ae", 0.0, 0.21, 0.0),
    "steel": ("#b0a8a1", 1.0, 0.12, 0.0),
    "brass": ("#b08d3c", 1.0, 0.3, 0.0),
    "rubber": ("#121213", 0.0, 0.85, 0.0),
    "black_plate": ("#17181a", 0.0, 0.25, 0.0),
    # Grained front of the Siemens housings, half a metal because its sheen is broad and strong. Between photo 1 (138, 157, 178) and
    # photo 2 (175, 182, 191): no roughness gives both in the light of the lab.
    "plc_front": ("#828b96", 0.5, 0.46, 0.0),
    "plc_label": ("#b9bcbf", 0.0, 0.6, 0.0),
    "terminal": ("#bcbab1", 0.0, 0.6, 0.0),
    "plc_flap": ("#767f88", 0.0, 0.45, 0.0),
    "plc_dark": ("#3a3f45", 0.0, 0.55, 0.0),
    # Openings of the PLC. As a metal it mirrors nothing, and a deep hole does not either.
    "plc_hole": ("#060607", 1.0, 0.9, 0.0),
    "terminal_grey": ("#808385", 0.0, 0.6, 0.0),
    "siemens_petrol": ("#218189", 0.0, 0.5, 0.0),
    "plc_code_blue": ("#3f74c7", 0.0, 0.4, 0.0),
    "plc_anthracite": ("#343a41", 0.0, 0.4, 0.0),
    # End walls and sides of the Siemens housings: smoother and darker than their fronts in photo 2, and a little darker than the
    # colour in the Siemens files (89, 101, 112). The shallow panels between the openings look darker still.
    "plc_blue_grey": ("#67727e", 0.0, 0.35, 0.0),
    "plc_panel": ("#5b5f66", 0.0, 0.3, 0.0),
    # Blue single wires of the PLC in photo 2, lighter than the blue of the flat cables.
    "plc_wire_blue": ("#417dbd", 0.0, 0.3, 0.0),
    # Light BaseUnits in photo 2: the wire entries are shaded grey, not black; the lower end is matt and darker than the terminals.
    "terminal_hole": ("#666661", 0.0, 0.8, 0.0),
    "terminal_side": ("#b5b5a9", 0.0, 0.7, 0.0),
    # Their upper end is a light blue grey: (134, 160, 178) in the Siemens file, lighter still in photo 1.
    "plc_slide": ("#8b9eab", 0.0, 0.5, 0.0),
    # Zinc-plated mounting rail: beige grey at its open end in photo 2.
    "rail_zinc": ("#969288", 0.7, 0.35, 0.0),
    # Single wires of the PLC in photo 2: a light orange brown and a brick red.
    "plc_wire_brown": ("#a27147", 0.0, 0.3, 0.0),
    "plc_wire_red": ("#a14d37", 0.0, 0.3, 0.0),
    "wire_orange": ("#9f5b20", 0.0, 0.3, 0.0),
    "wire_white": ("#d4d5d0", 0.0, 0.3, 0.0),
    "wire_red": ("#a92121", 0.0, 0.3, 0.0),
    "wire_blue": ("#1f4e9b", 0.0, 0.3, 0.0),
    "wire_brown": ("#794b2f", 0.0, 0.3, 0.0),
    "wire_black": ("#18181a", 0.0, 0.3, 0.0),
    # Flat cable as cables.py draws it: PVC with a slight gloss, a little cream in photo 2 and neutral in photo 1; the line between two
    # conductors, about half as light; conductor 1, a dull pink brown line on the edge (photo 2).
    "ribbon_flat": ("#afb0a9", 0.0, 0.22, 0.0),
    "ribbon_groove": ("#7a7a74", 0.0, 0.4, 0.0),
    "ribbon_mark": ("#8c7172", 0.0, 0.24, 0.0),
    # Wires and strands of the stations: paler and warmer than the PLC wiring. Peaks across the packs at the warehouse and
    # the sorting line in photos 1 and 3.
    "coded_brown": ("#854e35", 0.0, 0.27, 0.0),
    "coded_red": ("#b85d49", 0.0, 0.27, 0.0),
    "coded_orange": ("#be7c3e", 0.0, 0.27, 0.0),
    "coded_yellow": ("#dfc363", 0.0, 0.27, 0.0),
    "coded_green": ("#6d954e", 0.0, 0.27, 0.0),
    "coded_blue": ("#3b5985", 0.0, 0.27, 0.0),
    "coded_violet": ("#574f6a", 0.0, 0.27, 0.0),
    "coded_grey": ("#928e8a", 0.0, 0.27, 0.0),
    "coded_white": ("#dad5c9", 0.0, 0.27, 0.0),
    "coded_black": ("#2a2420", 0.0, 0.27, 0.0),
    # Strands of the colour coded flat cables: strand by strand on the pack between the struts in photo 1 and on the band at the foot of
    # the crane in photo 3, against renders of the same views; the valleys between the wires are drawn (ribbon_gap). PVC with a gloss.
    "strand_brown": ("#936447", 0.0, 0.18, 0.0),
    "strand_red": ("#b66544", 0.0, 0.18, 0.0),
    "strand_orange": ("#da935a", 0.0, 0.18, 0.0),
    "strand_yellow": ("#e7be6b", 0.0, 0.18, 0.0),
    "strand_green": ("#809858", 0.0, 0.18, 0.0),
    "strand_blue": ("#405570", 0.0, 0.18, 0.0),
    "strand_violet": ("#414152", 0.0, 0.18, 0.0),
    "strand_grey": ("#9d9d9f", 0.0, 0.18, 0.0),
    "strand_white": ("#f2ede3", 0.0, 0.18, 0.0),
    "strand_black": ("#26201e", 0.0, 0.18, 0.0),
    # Plugs of the stations, the same plastic as ft_green: median of nine places in photos 1 and 3 against renders of the
    # same views (look.md), and darker than that, because faces in shade are darker in the photos than in the renders.
    "plug_green": ("#4c7257", 0.0, 0.16, 0.0),
    # Print on the grey cables: dark grey, not black (photos 2 and 3).
    "ribbon_print": ("#3a3a3e", 0.0, 0.5, 0.0),
    "hose_blue": ("#3a66ac", 0.0, 0.2, 0.0),
    "circuit_board": ("#2d8e63", 0.0, 0.45, 0.0),
    "chip": ("#1d1d20", 0.0, 0.5, 0.0),
    "connector": ("#34383b", 0.0, 0.5, 0.0),
    "led_yellow": ("#dca921", 0.0, 0.3, 6.0),
    # Lamps on the camera station (photos 1 to 3): two caps lit by the bulb inside, clear amber and clear red dark. A cap takes
    # most of the light of its bulb, so the bulb is stronger than an LED.
    "lamp_bulb": ("#dcd0bc", 0.0, 0.3, 25.0),
    "lamp_green_lit": ("#4fc872", 0.0, 0.08, 0.55),
    "lamp_red_lit": ("#a81716", 0.0, 0.08, 0.35),
    "lamp_amber": ("#ce892d", 0.0, 0.08, 0.0),
    "lamp_red": ("#a82637", 0.0, 0.08, 0.0),
    "led_off": ("#59635a", 0.0, 0.4, 0.0),
    "compressor": ("#2262b0", 0.0, 0.45, 0.0),
    "router_white": ("#d6d6d1", 0.0, 0.2, 0.0),
    "print_black": ("#121214", 0.0, 0.6, 0.0),
    "print_white": ("#e4daca", 0.0, 0.75, 0.0),
    "logo_red": ("#842014", 0.0, 0.18, 0.0),
    "logo_blue": ("#004074", 0.0, 0.18, 0.0),
    # Screen of the TXT: (66, 127, 242) in photo 1 and (133, 172, 224) in photo 3, which looks at it from further below; nearer to the
    # first. Its print is thin and still reads pale blue in photo 1.
    "screen_light_blue": ("#266cff", 0.0, 0.3, 0.3),
    "screen_ink": ("#86b8ff", 0.0, 0.2, 0.5),
    "glass_black": ("#070709", 0.0, 0.06, 0.0),
    "tray_laminate": ("#b1b1aa", 0.05, 0.15, 0.0),
    # Clear film on the board: in photos 1 and 2 only its gloss tells it from the laminate.
    "sticker_film": ("#a4a49c", 0.05, 0.4, 0.0),
    # Hard foam of the case: dark grey, lighter than the black plates in photos 1, 2 and 5.
    "case_foam": ("#383838", 0.0, 0.65, 0.0),
    # Adapter boards: dark blue-green between the pads in photos 1 and 2, not the lawn green of "circuit_board".
    "adapter_pcb": ("#1a604d", 0.0, 0.45, 0.0),
    # Tinned pads and vias: near white in photos 1, 2 and 3 (208 to 250). Half metal: a mirror would turn them dark, paint dull.
    "solder_pad": ("#ced6d0", 0.2, 0.3, 0.0),
    # Glossy front of the travel router in photos 1 and 3, away from reflections: warm grey, (100, 88, 86) and (112, 106, 102),
    # on a face that gets little light there.
    "router_front": ("#eae5e0", 0.25, 0.75, 0.0),
    "puck_white": ("#fbfcf9", 0.0, 0.29, 0.0),
    "puck_red": ("#8c140b", 0.0, 0.45, 0.0),
    "puck_blue": ("#0d80f4", 0.0, 0.33, 0.0),
    "ft_dark_grey": ("#37383b", 0.0, 0.12, 0.0),
    # Rim of the light of a light barrier: photos 1 and 3 show it blue white, the light itself burnt out, bright enough to light the red
    # bricks and the belt before it and to glow in the lens; and the line of light that leaks out at its side.
    "lamp_mirror": ("#8d9ddc", 0.0, 0.2, 1.6),
    "led_white": ("#cdd6da", 0.0, 0.3, 1500.0),
    "led_leak": ("#e6ecee", 0.0, 0.3, 2.0),
    "sensor_green": ("#8cbc65", 0.0, 0.12, 0.0),
    "clear_plastic": ("#f7f8f8", 0.0, 0.06, 0.0),
    # The two cords of the warehouse conveyor: dark red brown rubber (photo 2, web still 9xes 2:55).
    "belt_cord": ("#3b1915", 0.0, 0.55, 0.0),
    # Anodised profiles read as light satin silver in every photo.
    "aluminium_profile": ("#d2cbc2", 0.6, 0.33, 0.0),
    # Cores in the motor leads of the gripper: a mid grey between the frames of the camera and the web picture.
    "ferrite": ("#5a5f62", 0.0, 0.28, 0.0),
    # Plated steel frame of the 24 V solenoid valves: grey with bright edges round the white label (photo 3).
    "valve_frame": ("#a9aeab", 0.5, 0.35, 0.0),
    # Adapter boards, photos 1, 2 and 3: dull gold of the bare relay places, beige fuses, the cut edge of the glass fibre, and the
    # smooth lids of the terminal blocks, black but blue grey where they mirror the ceiling.
    "pad_gold": ("#cfc88c", 1.0, 0.25, 0.0),
    "via_tin": ("#ced3cb", 1.0, 0.2, 0.0),
    "fuse_case": ("#a5a39d", 0.0, 0.4, 0.0),
    "pcb_edge": ("#959d89", 0.0, 0.5, 0.0),
    "terminal_black": ("#3d4046", 0.0, 0.25, 0.0),
    # Case and face of the TXT mirror like glass, unlike the bricks (photos 1 and 3).
    "txt_black": ("#222326", 0.0, 0.08, 0.0),
    # TXT, photos 1 and 3: gold sockets with a brown ground, the two darker bars of the screen, and the lit button with the light
    # that it throws on the face round it.
    "socket_gold": ("#cfc39c", 0.5, 0.3, 0.0),
    "socket_hole": ("#8a6d33", 0.0, 0.5, 0.0),
    "screen_band": ("#3c68e6", 0.0, 0.3, 0.25),
    "power_core": ("#74c7d8", 0.0, 0.3, 1.2),
    "power_blue": ("#1e82dc", 0.0, 0.3, 1.2),
    "power_glow_near": ("#0c3e93", 0.0, 0.08, 0.6),
    "power_glow_far": ("#081e43", 0.0, 0.08, 0.3),
    # Lamps of the router: yellow green, whitish in the middle (photos 1 and 3).
    "led_lime": ("#4c7a10", 0.0, 0.3, 0.45),
    "led_lime_core": ("#c3d687", 0.0, 0.3, 0.8),
    # Lid of the Raspberry Pi: grained satin plastic, twice as light as the black plates in photo 2.
    "pi_plastic": ("#131517", 0.0, 0.46, 0.0),
    # NFC sticker on the delivery station: silver foil, print in white, grey and near black (photo 3, where the white is burnt out).
    "print_silver": ("#888a85", 0.2, 0.4, 0.0),
    "print_bright": ("#d3d4d0", 0.0, 0.4, 0.0),
    "print_mid": ("#60635f", 0.0, 0.5, 0.0),
    "print_shade": ("#1e221f", 0.0, 0.5, 0.0),
    # Cut edge of the sheet on the face of the TXT: a light line in photos 1 and 3.
    "face_edge": ("#7d7d7a", 0.0, 0.4, 0.0),
    # Inside of a hole, from which no light comes back: a black metal mirrors nothing, any black plastic still mirrors the room.
    "hole_black": ("#000000", 1.0, 1.0, 0.0),
    # Single wires of the PLC in photo 2: more saturated than the wires of the stations, with the gloss of new PVC.
    "plc_wire_orange": ("#bf7731", 0.0, 0.3, 0.0),
    "plc_wire_yellow": ("#dfc05d", 0.0, 0.3, 0.0),
    "plc_wire_green": ("#84b571", 0.0, 0.3, 0.0),
    "plc_wire_violet": ("#776eac", 0.0, 0.3, 0.0),
    "plc_wire_grey": ("#9d9bb0", 0.0, 0.3, 0.0),
    "plc_wire_white": ("#e8dfce", 0.0, 0.3, 0.0),
    # Print on the housings of the PLC: 210 on a front of 175 in photo 2, far from white. The windows of dark lamps are greyer. Levers
    # of the terminals, blue grey in photo 2.
    "plc_print": ("#a9aeb2", 0.0, 0.5, 0.0),
    "plc_lamp": ("#919599", 0.0, 0.5, 0.0),
    "plc_lever": ("#5d6367", 0.0, 0.45, 0.0),
    # Lit lamps on the PLC: pale yellow green windows, no glare (photo 2).
    "plc_led_on": ("#b4c98e", 0.0, 0.5, 0.41),
    # Film over the label strip of the CPU, and its memory card (photos 1 and 2).
    "plc_film": ("#686c77", 0.0, 0.5, 0.0),
    "plc_card": ("#3f3c39", 0.0, 0.4, 0.0),
    # Black box under the PLC, photo 2: more matt than the plate it stands on; the sawn edge of its wall is a matt grey, the broken
    # edge of its lid a fine line. The screws are bright zinc (not a full metal: a mirror would turn them dark), the handle is a satin
    # black.
    "plc_box": ("#1d1f1f", 0.0, 0.34, 0.0),
    "plc_strip": ("#595959", 0.0, 0.42, 0.0),
    "plc_rim": ("#3a3a3b", 0.0, 0.5, 0.0),
    "plc_screw": ("#cfd3d5", 0.7, 0.22, 0.0),
    "plc_handle": ("#312f2b", 0.0, 0.35, 0.0),
    # Frame of the transport case: bare bright aluminium. Its ribs mirror the lamps in photos 1, 2 and 3, as bright as white paper.
    "case_profile": ("#dcdcd8", 1.0, 0.2, 0.0),
    "case_groove": ("#c2c3c4", 1.0, 0.45, 0.0),
    # Paper of the type label: twice as bright as the board beside it in photo 1.
    "case_label": ("#efefdb", 0.0, 0.65, 0.0),
    # Dust on the black plate (photo 2).
    "case_dust": ("#4e4c49", 0.0, 0.9, 0.0),
    # Caps over the screws of the black plate: satin, with a soft light spot in the middle in photo 1.
    "case_cap": ("#323234", 0.0, 0.5, 0.0),
    # Badge behind the word fischertechnik, printed on the same glossy film.
    "logo_black": ("#0e0e0f", 0.0, 0.25, 0.0),
    "logo_white": ("#bab7b2", 0.0, 0.25, 0.0),
    # Lit lamps of the stations (photos 1 to 3): the black cap that a light barrier shines at looks silver; the burnt out spots of the
    # bulb in the red lamp, and the red front of the motor before it.
    "lamp_lit_cap": ("#656c6d", 0.0, 0.3, 0.0),
    "lamp_red_hot": ("#dcb489", 0.0, 0.3, 4.0),
    "lamp_red_near": ("#a82822", 0.0, 0.25, 0.2),
    # Suction cups: cream silicone, and the dull wheels under the belt of the warehouse; the lens tube of the pan-tilt camera
    # (photos 2 and 3). Mirrors of the colour sensor of the delivery station: old gold (photo 3).
    "silicone": ("#c9c2a5", 0.0, 0.3, 0.0),
    "wheel_rubber": ("#555255", 0.0, 0.5, 0.0),
    "lens_tube": ("#1d1e1f", 0.0, 0.42, 0.0),
    "camera_housing": ("#333638", 0.0, 0.3, 0.0),
    "sensor_mirror": ("#d2b880", 0.2, 0.3, 0.12),
    # The valley between two strands of a colour coded flat cable (photos 1 and 3: the darkest tenth of the pack).
    "ribbon_gap": ("#2d2722", 0.0, 0.4, 0.0),
    # Dark rim round the screen of the TXT, which its light turns navy (photo 1).
    "screen_rim": ("#0a1840", 0.0, 0.1, 0.1),
    # Light of a lamp on red bricks a centimetre before it, from the edge of the patch to its middle (photo 1: (255, 75, 45) on a brick
    # of (180, 50, 45); photo 3: nearly white in the middle).
    "glow_red_near": ("#dc4c28", 0.0, 0.35, 0.45),
    "glow_red_core": ("#ffac68", 0.0, 0.35, 0.65),
    # Ends of black bricks, rough from the mould: (165, 170, 170) in photo 3 beside sides of (60, 60, 62).
    "brick_end": ("#4a4d4e", 0.0, 0.42, 0.0),
    # Lit and dark lamps of the camera station, seen through their caps (photos 1 to 3): the green one from its walls to the burnt out
    # middle; the dome of the motor that the red one shines at, and the recess round it; bulb and edges of the amber one.
    "lamp_green_mid": ("#6fdc8e", 0.0, 0.2, 0.6),
    "lamp_green_light": ("#a0f3b6", 0.0, 0.2, 0.75),
    "lamp_green_foot": ("#98d23c", 0.0, 0.2, 0.55),
    "lamp_green_pale": ("#cfffda", 0.0, 0.2, 1.0),
    "lamp_white_hot": ("#fafff4", 0.0, 0.2, 2.5),
    "lamp_red_rim": ("#5c1212", 0.0, 0.3, 0.1),
    "lamp_red_dome": ("#b22420", 0.0, 0.2, 0.4),
    "lamp_amber_bulb": ("#efb53c", 0.0, 0.2, 0.25),
    "lamp_amber_edge": ("#e0b45c", 0.0, 0.2, 0.05),
    # Plates of the name signs: more lemon than the bricks (photos 1 to 3, share of green to red 1.3 times as high).
    "sign_yellow": ("#daa13c", 0.0, 0.2, 0.0),
    # Inside of the frame of the transport case, bright grey between black foam in photo 1. Half a metal: a full one would mirror the
    # foam and turn black.
    "case_channel": ("#f0f4f0", 0.4, 0.55, 0.0),
    # White specks of dust on the black plate (photo 2).
    "case_speck": ("#b9b6ae", 0.0, 0.9, 0.0),
    # Network cables of the PLC (photo 2): whiter than the wires of the stations, the boots of the plugs a little creamier, their metal
    # shell, the print on the cable.
    "patch_cable": ("#b5b5b1", 0.0, 0.3, 0.0),
    "patch_boot": ("#c5c1b1", 0.0, 0.4, 0.0),
    "patch_shell": ("#5f5c56", 0.8, 0.35, 0.0),
    "patch_print": ("#8a877f", 0.0, 0.6, 0.0),
    # Connection board of the PLC, photo 2: its print, and the fuses that look like push buttons.
    "board_print": ("#9fd8bd", 0.0, 0.6, 0.0),
    "fuse_base": ("#2b241e", 0.0, 0.5, 0.0),
    "fuse_cover": ("#6e6052", 0.3, 0.45, 0.0),
    "fuse_button": ("#d3bd9b", 0.0, 0.45, 0.0),
    # Its LEDs: green, and so strong that they burn out to white; their light on the black wall beside them from the middle outwards, and
    # on the green board.
    "led_core": ("#7dff92", 0.0, 0.3, 6.0),
    "led_glow_1": ("#3fc436", 0.0, 1.0, 1.2),
    "led_glow_2": ("#279a22", 0.0, 1.0, 0.7),
    "led_glow_3": ("#166b12", 0.0, 1.0, 0.6),
    "led_glow_4": ("#0b4308", 0.0, 1.0, 0.5),
    "board_glow_near": ("#4fc06a", 0.0, 0.8, 0.3),
    "board_glow_far": ("#3a9f66", 0.0, 0.8, 0.1),
    # Its 24 V plug: half clear nylon, pale at the top and cream where it lies deep, tarnished pins, a rubber boot (photo 2).
    "power_plug": ("#94918e", 0.0, 0.3, 0.0),
    "power_plug_deep": ("#aaa08a", 0.0, 0.35, 0.0),
    "power_pin": ("#8f8770", 0.6, 0.35, 0.0),
    "power_boot": ("#414342", 0.0, 0.6, 0.0),
    # The hole of a lit lamp round its white spot: (80, 85, 170) in photo 1.
    "lamp_glow": ("#8f9fb4", 0.0, 0.3, 0.4),
    # Suction cups: lets some light through, so it is lighter and less yellow than other silicone (photo 3: 1.3 to 1.5 times).
    "silicone_cup": ("#ded8c6", 0.0, 0.3, 0.0),
    # Ferrite core in the leads of the crane: nearly black, its cut ends light grey (photo 1). Joints of the conveyor roof.
    "ferrite_dark": ("#363c40", 0.0, 0.32, 0.0),
    "ferrite_end": ("#8a9396", 0.0, 0.5, 0.0),
    "roof_joint": ("#74200f", 0.0, 0.7, 0.0),
}

# Fine scratches: how wide they spread a lamp across them. Above 0 they run along the longest side (drawn or brushed bars), below 0
# around it (turned bars, and the board, which is brushed from front to back). Only the page draws them
# (factory_io/camera/page/surface.js).
SCRATCHES = {
    "aluminium_profile": 0.4, "steel": -0.12, "case_profile": 0.12, "tray_laminate": -0.3, "sticker_film": -0.3,
}  # fmt: skip
# Soft dents a few millimetres wide, which the base plates have between their slots (photo 1), and the pucks: how far they lean the surface,
# in radians (the spread).
WAVES = {"ft_plate": 0.012, "puck_red": 0.02, "puck_blue": 0.02, "puck_white": 0.02}
# Plastic that was handled for years mirrors in two ways at once: as it came from the mould, and wide around that where fine
# scratches cross it. This is the share of the second (photos 1 to 3, article by article); the roughness above is the first.
HAZE = {
    "aluminium_profile": 0.6, "ft_red": 0.3, "ft_red_gear": 0.5, "ft_black_girder": 0.5, "ft_plate": 0.1, "black_plate": 0.05,
    "plc_front": 0.15, "puck_blue": 0.4, "tray_laminate": 0.6, "ft_black_belt": 0.4, "plc_strip": 0.1, "case_channel": 0.7,
    "case_profile": 0.3, "plc_handle": 0.3,
}  # fmt: skip
# How much more or less than usual plastic, which gives back 4 % of what it faces, these surfaces mirror (photos 1 to 3). Also only for the page.
SHINE = {
    "ft_black_belt": 1.6, "ft_black_girder": 1.4, "ft_plate": 2.0, "plc_handle": 1.4, "plc_strip": 1.7, "pi_plastic": 1.2,
    "txt_black": 0.4, "ft_red": 0.85, "ft_red_gloss": 0.6, "ft_red_plate": 0.5, "tray_laminate": 0.7, "plc_front": 0.35,
    "sticker_film": 1.6, "patch_cable": 1.5, "hose_blue": 1.5, "case_channel": 0.35, "black_plate": 1.15,
}  # fmt: skip
# How much more of the lamp one line of the brushing shows than the next, as a share (the spread). That of the board goes from front to back
# (photo 3).
BRUSHED = {"tray_laminate": 0.6}
# How much lighter a surface is at one speck than at the next, as a share (the spread). Only the foam: judges who saw grain and marks of
# wear on the plastics took them for brushed wood and sandpaper, although neighbouring pixels of the photos differ as much (light.md).
GRAIN = {"case_foam": 0.12}
# A liquid crystal screen seen from the side is pale, whatever it shows (photo 3; from above, in photo 1, it is deep blue).
FADES = {"screen_light_blue": 1.0, "screen_ink": 1.0, "screen_band": 1.0}
# How a material carries them to light/soup.py.
FINISHES = {"scratches": SCRATCHES, "waves": WAVES, "brushed": BRUSHED, "haze": HAZE, "shine": SHINE, "fades": FADES, "grain": GRAIN}


def _linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def material(name: str) -> bpy.types.Material:
    found = bpy.data.materials.get(name)
    if found is not None:
        return found
    colour, metallic, roughness, emission = PALETTE[name]
    red, green, blue = (_linear(int(colour[index : index + 2], 16) / 255.0) for index in (1, 3, 5))
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = made.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (red, green, blue, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    if emission > 0.0:
        shader.inputs["Emission Color"].default_value = (red, green, blue, 1.0)
        shader.inputs["Emission Strength"].default_value = emission
    for finish, values in FINISHES.items():
        if name in values:
            made[finish] = values[name]
    return made


def group(
    name: str,
    parent: bpy.types.Object,
    source: str,
    at: Point = (0.0, 0.0, 0.0),
    turn_deg: float = 0.0,
) -> bpy.types.Object:
    """An empty at a point of the frame of parent, turned about Z. Its children are drawn in its frame."""
    node = bpy.data.objects.new(name, None)
    node.empty_display_size = 0.02
    bpy.context.scene.collection.objects.link(node)
    node.parent = parent
    node.location = Vector(at) * MM
    node.rotation_euler = (0.0, 0.0, math.radians(turn_deg))
    node["source"] = source
    bpy.context.view_layer.update()
    return node


def corner_normals(mesh: bpy.types.Mesh, smooth_deg: float, narrow: np.ndarray | None = None) -> np.ndarray:
    """A normal for each corner of each face: the mean of the faces round its vertex that go on smoothly, large ones first, so
    that a round edge does not bend the light on the flat face beside it. A narrow face takes the normals of the large faces
    beside it: then one flat strip looks like a round edge."""
    count = len(mesh.polygons)
    narrow = np.zeros(count, bool) if narrow is None else narrow
    index, size, area, flat = np.empty(len(mesh.loops), np.int64), np.empty(count, np.int64), np.empty(count), np.empty(3 * count)
    mesh.loops.foreach_get("vertex_index", index)
    mesh.polygons.foreach_get("loop_total", size)
    mesh.polygons.foreach_get("area", area)
    mesh.polygons.foreach_get("normal", flat)
    flat, face = flat.reshape(-1, 3), np.repeat(np.arange(count), size)
    order = np.argsort(index, kind="stable")
    shared = np.bincount(index)
    first = np.concatenate([[0], np.cumsum(shared)[:-1]])
    # Every pair of corners at one vertex.
    many = shared[index]
    one = np.repeat(np.arange(len(index)), many)
    other = order[np.repeat(first[index], many) + np.arange(len(one)) - np.repeat(np.cumsum(many) - many, many)]
    close = np.einsum("ij,ij->i", flat[face[one]], flat[face[other]])
    # A narrow face stands at 45 degrees between two faces, and at 55 at the corner of three.
    limit = np.where(narrow[face[one]], math.cos(math.radians(60.0)), math.cos(math.radians(smooth_deg)))
    use = (close > limit) & ~narrow[face[other]]
    mean = np.zeros((len(index), 3))
    np.add.at(mean, one[use], area[face[other[use]], None] * flat[face[other[use]]])
    long = np.linalg.norm(mean, axis=1, keepdims=True)
    return np.where(long > 0.0, mean / np.maximum(long, 1e-30), flat[face])


def shade(mesh: bpy.types.Mesh, sharp_above_deg: float = SMOOTH_DEG) -> None:
    """Round faces look round, flat ones flat, and edges stay edges."""
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.normals_split_custom_set(corner_normals(mesh, sharp_above_deg))


# How foreach_get() and foreach_set() call the numbers of an attribute, how many each place has, and their kind.
ATTRIBUTES = {
    "FLOAT": ("value", 1, np.float32), "FLOAT2": ("vector", 2, np.float32), "FLOAT_VECTOR": ("vector", 3, np.float32), "INT": ("value", 1, np.int32),
    "BOOLEAN": ("value", 1, bool), "FLOAT_COLOR": ("color", 4, np.float32),
}  # fmt: skip


def put_in_order(mesh: bpy.types.Mesh) -> None:
    """Sorts the faces of a mesh without normals by their vertices, and lets each begin with its first one. Some operations of bmesh return
    them in the order in which they lie in memory: each build would write other files, and Git LFS would store the same parts again."""
    count, corners = len(mesh.polygons), len(mesh.loops)
    vertex, edge, start, size = np.empty(corners, np.int32), np.empty(corners, np.int32), np.empty(count, np.int32), np.empty(count, np.int32)
    mesh.loops.foreach_get("vertex_index", vertex)
    mesh.loops.foreach_get("edge_index", edge)
    mesh.polygons.foreach_get("loop_start", start)
    mesh.polygons.foreach_get("loop_total", size)
    face = np.repeat(np.arange(count), size)
    first = np.lexsort((vertex, face))[start] - start
    turned = start[face] + (np.arange(corners) - start[face] + first[face]) % size[face]
    of = vertex[turned]
    faces = np.lexsort((size, of[start + 2], of[start + 1], of[start]))
    begin = np.cumsum(size[faces]) - size[faces]
    order = turned[np.repeat(start[faces] - begin, size[faces]) + np.arange(corners)]
    # Names that begin with a dot are Blender's own; the two that matter are set below.
    kept = [(attribute.name, attribute.domain, attribute.data_type) for attribute in mesh.attributes if attribute.domain in ("CORNER", "FACE") and not attribute.name.startswith(".")]
    for name, domain, kind in kept:
        field, width, dtype = ATTRIBUTES[kind]
        values = np.empty((corners if domain == "CORNER" else count) * width, dtype)
        mesh.attributes[name].data.foreach_get(field, values)
        mesh.attributes[name].data.foreach_set(field, values.reshape(-1, width)[order if domain == "CORNER" else faces].ravel())
    mesh.loops.foreach_set("vertex_index", vertex[order])
    mesh.loops.foreach_set("edge_index", edge[order])
    mesh.polygons.foreach_set("loop_start", begin)
    mesh.update()


def add(
    name: str,
    parent: bpy.types.Object,
    mesh: bpy.types.Mesh,
    colours: str | Sequence[str],
) -> bpy.types.Object:
    """Put a mesh in the scene below parent. Faces pick a colour by their material_index."""
    if not mesh.polygons:
        # The exporter leaves such a node out of the file with no more than a warning.
        raise ValueError(f"{name}, below {parent.name}: the mesh has no faces")
    for colour in (colours,) if isinstance(colours, str) else colours:
        mesh.materials.append(material(colour))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def from_bmesh(name: str, built: bmesh.types.BMesh, smooth: bool = False, sharp_above_deg: float = SMOOTH_DEG) -> bpy.types.Mesh:
    """Take a bmesh drawn in millimetres into a mesh in metres."""
    bmesh.ops.scale(built, vec=(MM, MM, MM), verts=built.verts)
    mesh = bpy.data.meshes.new(name)
    built.to_mesh(mesh)
    built.free()
    put_in_order(mesh)
    if smooth:
        shade(mesh, sharp_above_deg)
    return mesh


def box(
    name: str,
    parent: bpy.types.Object,
    low: Point,
    high: Point,
    colour: str,
    bevel: float = 0.0,
) -> bpy.types.Object:
    """A box between two corners. A bevel of half a millimetre is what makes plastic catch the light."""
    size = Vector(high) - Vector(low)
    built = bmesh.new()
    bmesh.ops.create_cube(built, size=1.0)
    bmesh.ops.scale(built, vec=size, verts=built.verts)
    bmesh.ops.translate(built, vec=(Vector(low) + Vector(high)) / 2, verts=built.verts)
    bevel = min(bevel, 0.45 * min(abs(value) for value in size))
    if bevel > 0.0:
        bmesh.ops.bevel(built, geom=built.edges[:], offset=bevel, segments=2, affect="EDGES", profile=0.5)
    return add(name, parent, from_bmesh(name, built, smooth=bevel > 0.0, sharp_above_deg=SMOOTH_BEVEL_DEG), colour)


def boxes(name: str, parent: bpy.types.Object, corners: Sequence[tuple[Point, Point]], colour: str) -> bpy.types.Object:
    """Many small boxes, given by two corners each, as one mesh; a node per solder pad would bloat the glTF."""
    built = bmesh.new()
    for low, high in corners:
        made = bmesh.ops.create_cube(built, size=1.0)["verts"]
        bmesh.ops.scale(built, vec=Vector(high) - Vector(low), verts=made)
        bmesh.ops.translate(built, vec=(Vector(low) + Vector(high)) / 2, verts=made)
    return add(name, parent, from_bmesh(name, built), colour)


def rounded_rectangle(low: Point, high: Point, radius: float, steps: int = 4, start_deg: int = 0) -> list[tuple[float, float]]:
    """Counter-clockwise outline between two corners. Every corner has steps + 1 points, so two outlines with equal
    steps pair up. It starts at the corner whose arc begins at start_deg: 0 is the one at high, -90 the one before it."""
    corners = {
        0: (high[0] - radius, high[1] - radius),
        90: (low[0] + radius, high[1] - radius),
        180: (low[0] + radius, low[1] + radius),
        270: (high[0] - radius, low[1] + radius),
    }
    outline = []
    for quarter in range(4):
        start = start_deg + 90 * quarter
        x, y = corners[start % 360]
        for step in range(steps + 1):
            angle = math.radians(start + 90.0 * step / steps)
            outline.append((x + radius * math.cos(angle), y + radius * math.sin(angle)))
    return outline


def cylinder(
    name: str,
    parent: bpy.types.Object,
    start: Point,
    end: Point,
    radius: float,
    colour: str,
    segments: int = 32,
    end_radius: float | None = None,
) -> bpy.types.Object:
    """A cylinder, or a cone when end_radius differs, between two points on its axis."""
    axis = Vector(end) - Vector(start)
    built = bmesh.new()
    bmesh.ops.create_cone(
        built,
        cap_ends=True,
        segments=segments,
        radius1=radius,
        radius2=radius if end_radius is None else end_radius,
        depth=axis.length,
    )
    turn = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(
        built,
        matrix=Matrix.Translation((Vector(start) + Vector(end)) / 2) @ turn,
        verts=built.verts,
    )
    return add(name, parent, from_bmesh(name, built, smooth=True), colour)


def prism(
    name: str,
    parent: bpy.types.Object,
    outline: Sequence[Point],
    z_low: float,
    z_high: float,
    colour: str,
) -> bpy.types.Object:
    """A flat outline in XY, given counter-clockwise, pulled up from z_low to z_high."""
    built = bmesh.new()
    face = built.faces.new([built.verts.new((x, y, z_low)) for x, y in outline])
    pulled = bmesh.ops.extrude_face_region(built, geom=[face])
    bmesh.ops.translate(
        built,
        vec=(0.0, 0.0, z_high - z_low),
        verts=[item for item in pulled["geom"] if isinstance(item, bmesh.types.BMVert)],
    )
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    return add(name, parent, from_bmesh(name, built), colour)


def tube(
    name: str,
    parent: bpy.types.Object,
    points: Sequence[Point],
    radius: float,
    colour: str,
    sides: int = 8,
    step: float | None = None,
) -> bpy.types.Object:
    """A round cable or hose on a smooth curve through the points."""
    path, _ = curves.uniform(points, step or max(2.0, 2.0 * radius))
    tangents = curves.tangents(path)
    # The ring is carried along the path without twist; a fixed "up" would flip where the cable runs straight up.
    across = tangents[0].orthogonal().normalized()
    built = bmesh.new()
    rings = []
    for centre, tangent in zip(path, tangents):
        across = (across - across.dot(tangent) * tangent).normalized()
        other = tangent.cross(across)
        rings.append(
            [
                built.verts.new(
                    centre
                    + radius * (math.cos(2 * math.pi * side / sides) * across + math.sin(2 * math.pi * side / sides) * other)
                )
                for side in range(sides)
            ]
        )
    for before, after in itertools.pairwise(rings):
        for side in range(sides):
            built.faces.new((before[side], before[(side + 1) % sides], after[(side + 1) % sides], after[side]))
    built.faces.new(reversed(rings[0]))
    built.faces.new(rings[-1])
    return add(name, parent, from_bmesh(name, built, smooth=True, sharp_above_deg=SMOOTH_TUBE_DEG), colour)


def flex_tube(
    name: str,
    parent: bpy.types.Object,
    points: Sequence[Point],
    riding: Sequence[tuple[str, Point]],
    radius: float,
    colour: str,
    sides: int = 8,
    step: float | None = None,
) -> bpy.types.Object:
    """A tube that bends when the joints move (docs/factory_model/parts/pneumatics.md).

    points: its course in the pose of the part file, in the frame of parent. riding: the control points from which a
    viewer draws it again in every pose, each as (node that it moves with, its place in the frame of that node).
    """
    made = tube(name, parent, points, radius, colour, sides, step)
    made["flex_radius_mm"] = radius
    # ID properties take no mixed lists, so each point is a small record.
    made["flex_points"] = [{"node": node, "mm": [round(value, 2) for value in place]} for node, place in riding]
    return made


def ribbon(
    name: str,
    parent: bpy.types.Object,
    points: Sequence[Point],
    width: float,
    colours: str | Sequence[str],
    normals: Sequence[Point] | None = None,
    thickness: float = 1.0,
    step: float = 4.0,
) -> bpy.types.Object:
    """A flat cable on a smooth curve through the points.

    normals says, for every given point, which way the flat side faces
    there (default: up). Between two points the cable turns evenly from one
    to the other, which is how a twist or a fold is drawn. With several
    colours the cable has that many strands side by side.
    """
    strands = (colours,) if isinstance(colours, str) else tuple(colours)
    hints = [Vector(normal).normalized() for normal in (normals or [(0.0, 0.0, 1.0)] * len(points))]
    if len(hints) != len(points):
        raise ValueError("ribbon: one normal for every point")
    path, where = curves.uniform(points, step)
    tangents = curves.tangents(path)
    built = bmesh.new()
    rows = []
    for centre, tangent, at in zip(path, tangents, where):
        span = min(int(at), len(hints) - 2)
        facing = hints[span].lerp(hints[span + 1], at - span)
        facing = facing - facing.dot(tangent) * tangent
        # A cable that runs along its own normal has no side to face; it keeps the last one.
        facing = facing.normalized() if facing.length > 1e-6 else rows[-1][1]
        side = tangent.cross(facing).normalized()
        rows.append((centre, facing, side))
    half = thickness / 2
    for strand in range(len(strands)):
        left = -width / 2 + width * strand / len(strands)
        right = -width / 2 + width * (strand + 1) / len(strands)
        rings = [
            [
                built.verts.new(centre + left * side - half * facing),
                built.verts.new(centre + right * side - half * facing),
                built.verts.new(centre + right * side + half * facing),
                built.verts.new(centre + left * side + half * facing),
            ]
            for centre, facing, side in rows
        ]
        for before, after in itertools.pairwise(rings):
            for corner in range(4):
                face = built.faces.new(
                    (before[corner], before[(corner + 1) % 4], after[(corner + 1) % 4], after[corner])
                )
                face.material_index = strand
        built.faces.new(reversed(rings[0])).material_index = strand
        built.faces.new(rings[-1]).material_index = strand
    return add(name, parent, from_bmesh(name, built, smooth=True), strands)


def text(
    name: str,
    parent: bpy.types.Object,
    body: str,
    at: Point,
    size: float,
    colour: str,
    turn_deg: Point = (0.0, 0.0, 0.0),
    align: str = "CENTER",
    depth: float = 0.15,
    shear: float = 0.0,
    bold: float = 0.0,
    resolution: int | None = None,
) -> bpy.types.Object:
    """Raised lettering, or a flat print with depth 0. Unturned it lies in XY and reads from +Z.

    size is the height of a capital. bold thickens the strokes by that many mm on each side: above 0.045 of the size the
    letters e and G run into themselves. resolution: pieces of each curve of a letter, by default as many as can be seen.
    """
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    # Inter, which comes with Blender: the signs, the controllers and the labels have a type like Helvetica, the built-in font has not.
    curve.font = bpy.data.fonts.load(str(Path(bpy.utils.system_resource("DATAFILES", path="fonts")) / "Inter.woff2"), check_existing=True)
    curve.size = size / FONT_CAPITAL * MM
    curve.space_line = LINE_CAPITALS * FONT_CAPITAL
    curve.align_x = align
    curve.align_y = "CENTER"
    curve.extrude = depth * MM / 2
    curve.shear = shear
    curve.offset = bold * MM
    # Thickened strokes would run into each other; the gap between letters grows with them.
    curve.space_character = 1.0 + 2.5 * bold / size
    # Blender cuts each curve of a letter into 12 pieces; nobody sees that on a print of a few millimetres.
    curve.resolution_u = resolution or (2 if size < 4.0 else 4)
    drawn = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(drawn)
    mesh = bpy.data.meshes.new_from_object(drawn.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(drawn)
    bpy.data.curves.remove(curve)
    mesh.materials.clear()
    obj = add(name, parent, mesh, colour)
    obj.location = Vector(at) * MM
    obj.rotation_euler = tuple(math.radians(angle) for angle in turn_deg)
    return obj


def patches(built: bmesh.types.BMesh, joined: Callable[[bmesh.types.BMFace, bmesh.types.BMFace], bool]) -> list[list[bmesh.types.BMFace]]:
    """The faces in groups: two faces with a common edge are in one group where joined says so."""
    seen: set[int] = set()
    found = []
    for first in built.faces:
        if first.index in seen:
            continue
        seen.add(first.index)
        patch, stack = [], [first]
        while stack:
            face = stack.pop()
            patch.append(face)
            for edge in face.edges:
                for other in edge.link_faces:
                    if other.index not in seen and joined(face, other):
                        seen.add(other.index)
                        stack.append(other)
        found.append(patch)
    return found


def world_points(obj: bpy.types.Object) -> np.ndarray:
    return np.array([obj.matrix_world @ vertex.co for vertex in obj.data.vertices])


def move(obj: bpy.types.Object, transform: Matrix) -> None:
    obj.matrix_world = transform @ obj.matrix_world
    bpy.context.view_layer.update()


def adopt(child: bpy.types.Object, parent: bpy.types.Object) -> None:
    """Make parent the parent of child without moving child."""
    world = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_world = world
    bpy.context.view_layer.update()


def empty(name: str, parent: bpy.types.Object | None, location: Vector) -> bpy.types.Object:
    """An empty at a point of the world; with a parent, adopted by it."""
    node = bpy.data.objects.new(name, None)
    node.empty_display_size = 0.02
    bpy.context.scene.collection.objects.link(node)
    node.location = location
    bpy.context.view_layer.update()
    if parent is not None:
        adopt(node, parent)
    return node
