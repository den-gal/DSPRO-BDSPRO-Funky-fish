"""PLC: the Siemens ET 200SP station that controls the factory, on its black carrier, and the cover beside it.

The station lies flat on its back: CPU at the back end of the row, module fronts up, terminals to -X. The wires hang
from the terminals into slots of the carrier, which holds the PLC connection board. The board reaches out behind the
carrier under a low cover; there are its fuses, the 24 V input and the headers of the five grey cables.
"""

import bisect
import itertools
import math
import random
from collections.abc import Callable, Sequence

import bmesh
import bpy
import curves
import kit
import layout
import numpy as np
from kit import FROM_DATA_SHEET, FROM_PHOTOS, MM, Point
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# --- Station -----------------------------------------------------------------------------------------------------

# Frame of the station: X along the rail from the outer end of the CPU, Z up the modules from the terminal end, -Y out
# of the fronts; the module fronts are at Y = 0. Siemens, mm: CPU 1512SP F-1 PN 100 x 117 x 75 (data sheet
# 6ES7512-1SK01-0AB0 p8), BaseUnit 15 x 117 x 35 (6ES7193-6BP00-0DA0 p1-2), I/O module 15 x 73 x 58 (DI 16 manual
# p16), server module 7 x 117 x 36 (its manual p18).
CPU_WIDTH, MODULE_WIDTH, SERVER_MODULE_WIDTH = 100.0, 15.0, 7.0
# Left edge of the front block of the CPU, right of the BusAdapter.
BLOCK_X = 43.5
HEIGHT = 117.0
# Everything is mounted on one plane: 67 from the rail front to the module fronts and 7 behind the rail front (CPU
# manual Fig. A-1, BaseUnit manual Fig. A-2, server module manual Fig. A-1).
RAIL_FACE, BACK = 67.0, 74.0
# TH 35-15: the open end of the rail in knobloch/sps-01 is 0.43 times as deep as wide.
RAIL_WIDTH, RAIL_DEPTH, RAIL_SHEET = 35.0, 15.0, 1.5
RAIL_MIDDLE = 59.0
# The module covers the BaseUnit from here up (Fig. A-2, scaled; photo 2 gives 44.6 +-1.5).
MODULE_BOTTOM = 44.0
# Measured on the Siemens BaseUnit: terminal face 31.8 off the back; entries at x 5.0 and 9.5, nine rows from 41.3
# down at 4.48 mm; levers beside them.
TERMINAL_FACE = BACK - 31.8
ENTRY_X, ENTRY_TOP, ENTRY_PITCH = (5.0, 9.5), 41.3, 4.48
LEVER_X = (1.8, 12.9)
STATION = Matrix.Translation(Vector((layout.PLC_UPPER_END_X - HEIGHT, layout.PLC_SEAM_Y + CPU_WIDTH, layout.PLC_FRONT_Z))) @ Matrix(
    ((0.0, 0.0, 1.0, 0.0), (-1.0, 0.0, 0.0, 0.0), (0.0, -1.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))
)
TO_STATION = STATION.inverted()

# Slot order after the CPU: fischertechnik module list (BA_BAUGRUPPEN p1) and the TIA device view of
# github.com/fischertechnik/plc_training_factory_24v; the colour patches of photo 2 agree.
# (type, channels, class, patch, light BaseUnit, article printed on it). Light BaseUnits (+2D, new load group)
# on slots 2-9 and 14, dark (+2B) on 10-13 (photo 2).
MODULES = (
    ("DQ", "16x24VDC/0.5A", "ST", "print_black", True, "6ES7132-6BH01-0BA0"),
    ("DQ", "16x24VDC/0.5A", "ST", "print_black", True, "6ES7132-6BH01-0BA0"),
    ("DQ", "8x24VDC/0.5A", "HF", "print_black", True, "6ES7132-6BF01-0CA0"),
    ("DQ", "8x24VDC/0.5A", "HF", "print_black", True, "6ES7132-6BF01-0CA0"),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, "6ES7132-6BD20-0DA0"),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, "6ES7132-6BD20-0DA0"),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, "6ES7132-6BD20-0DA0"),
    ("DI", "16x24VDC", "ST", "print_white", True, "6ES7131-6BH01-0BA0"),
    ("DI", "8x24VDC", "HF", "print_white", False, "6ES7131-6BF00-0CA0"),
    ("DI", "8x24VDC", "HF", "print_white", False, "6ES7131-6BF00-0CA0"),
    ("DI", "8x24VDC", "HS", "print_white", False, "6ES7131-6BF00-0DA0"),
    ("DI", "8x24VDC", "HS", "print_white", False, "6ES7131-6BF00-0DA0"),
    ("AI", "2xU", "ST", "plc_code_blue", True, "6ES7134-6FB00-0BA1"),
)
STATION_LENGTH = CPU_WIDTH + len(MODULES) * MODULE_WIDTH + SERVER_MODULE_WIDTH

# Siemens CAx models: STEP from
# https://www.automation.siemens.com/bilddb/interfaces/searchbymlfb.aspx?source=CAX&mlfb=<article number>,
# converted by step_to_glb.py. Siemens names the files by drawing number; the article numbers are in the STEP headers.
# Where Siemens had no file for our article, a part with the same housing stands in.
VENDOR_DIR = kit.REPO_ROOT / "factory_models" / "sources" / "base" / "siemens"
VENDOR_CPU = "6ES7512-1DK01-0AB0"  # CPU 1512SP-1 PN for our F-1 PN
VENDOR_BUS_ADAPTER = "6AG2193-6AR00-4AA0"  # SIPLUS variant of the BA 2xRJ45
VENDOR_SERVER = "6AG1193-6PA00-7AA0"  # SIPLUS variant
VENDOR_FILES = {
    VENDOR_CPU: "G_ST70_XX_93813V",
    VENDOR_BUS_ADAPTER: "G_ST70_XX_10266V",
    VENDOR_SERVER: "G_ST70_XX_10246V",
    "6ES7132-6BH01-0BA0": "G_ST70_XX_02124V",
    "6ES7132-6BF01-0CA0": "G_ST70_XX_05619V",
    "6ES7132-6BD20-0DA0": "G_ST70_XX_93607V",
    "6ES7131-6BH01-0BA0": "G_ST70_XX_02119V",
    "6ES7131-6BF00-0CA0": "G_ST70_XX_98309V",  # DI 8x24VDC ST for the HF
    "6ES7131-6BF00-0DA0": "G_ST70_XX_93606V",
    "6ES7134-6FB00-0BA1": "G_ST70_XX_91819V",
}
# Two files have their zero elsewhere: moved by this (x, up, out of the back), their end walls and fronts lie where those of the
# other modules are. Only the recess of the AI stays 0.28 mm shallower.
VENDOR_SHIFT = {"6ES7132-6BF01-0CA0": (0.0, -0.45, 0.0), "6ES7134-6FB00-0BA1": (-0.09, 0.0, -0.4)}
# The printed text has 20 to 40 thousand triangles for every part; the prints that can be read are drawn here.
VENDOR_PRINTS = ("labeling", "A5E36679882A", "A5E30911136A")
# Siemens ships a server module inside the CPU file. The same drawing number is the server module in its own file.
SERVER_IN_CPU_FILE = "A5E30911135A"
# The supply plug of the CPU sits elsewhere in photo 2 and is drawn in _cpu.
SUPPLY_PLUG = "A5E30584982A"
# Siemens colours (linear RGB) to palette.
VENDOR_COLOURS = (
    ((0.10, 0.13, 0.16), "plc_blue_grey"),
    ((0.0, 0.01, 0.01), "plc_hole"),
    ((0.05, 0.05, 0.05), "connector"),
    ((0.58, 0.59, 0.58), "plc_flap"),
    ((0.82, 0.83, 0.81), "plc_label"),
    ((1.0, 1.0, 1.0), "print_white"),
    ((0.0, 0.0, 0.0), "plc_hole"),
    ((0.0, 0.34, 0.07), "led_off"),
    ((0.0, 0.8, 0.61), "siemens_petrol"),
)

# --- Carrier -----------------------------------------------------------------------------------------------------

LID_TOP, LID_THICKNESS = layout.CARRIER_LID_TOP, 10.0
LID_BOTTOM = LID_TOP - LID_THICKNESS
# Photo 2: the lid stands 3 mm over the walls all round. Along the outer edge it is cut out; the wall reaches up into
# the cut-out and ends in a strip a little below the lid (knobloch/sps-01).
OVERHANG, STRIP_DROP, STRIP_JOINT = 3.0, 0.5, -39.9
CUT_BACK_X, CUT_Y = -614.7, (-74.0, 143.5)
# Wire slots, photo 2 cut with the lid: ends along Y and the notch through which the wires were laid in. +-2.
SLOT_X = (-608.0, -602.3)
SLOTS = (((129.0, 141.2), 130.8), ((42.0, 82.0), 63.0), ((-21.0, 28.0), 2.6), ((-92.5, -40.6), -67.5))
SLOT_NOTCH = 4.0
# Dust on the lid, photo 2: threads as many to the area and as large as on the plate below (parts/base.py), and white specks.
DUST_PER_CM2, DUST_LENGTH, DUST_WIDTH = 5.0, (0.2, 1.0), (0.1, 0.25)
SPECK_SHARE, SPECK_SIZE = 0.22, (0.15, 0.38)
# Photos 1 and 2 and the video, cut with the lid. +-2.
LID_SCREWS = ((-608.6, 179.5), (-608.6, 34.5), (-608.3, -111.5), (-459.5, 179.7), (-459.8, 34.0), (-460.0, -112.0))
# On the outer wall, y from photo 2; the height is where their ray meets the wall.
WALL_SCREWS = ((154.5, 93.5), (-87.0, 92.0))

# Carry handle: a bow with a groove along its outside. Rims in photos 1 and 2: top at z 125, x -668 and -654. +-2.
HANDLE_X, HANDLE_Y, HANDLE_TOP = (-668.0, -653.0), (-39.9, 88.1), 125.0
HANDLE_CORNER, HANDLE_BAR = 27.0, 11.5

# --- Cover of the connection board -------------------------------------------------------------------------------

COVER_TOP = layout.COVER_TOP
# Top of the board: its LEDs are at z 81 (photos 1 and 2); photo 2 looks 8 mm down to it.
BOARD_TOP = 77.0
# The window over the fuses and the one over LED1/LED2 (+-1.5; end of the first towards the carrier from the official picture of
# another unit).
FUSE_WINDOW, SIGNAL_WINDOW = ((-529.0, 264.5), (-468.5, 297.7)), ((-558.0, 264.0), (-533.0, 297.7))
WINDOW_CORNER = 1.4
FUSES = tuple((-474.2 - 9.75 * index, 286.4) for index in range(6))
FUSE_LED_Y = 295.0
FUSE_NAMES = ("PLC", "HBW", "SSC", "MPO", "VGR", "SLD")
SIGNAL_LEDS = ((-537.5, 295.0), (-543.5, 295.0))
SIGNAL_SWITCHES = ((-553.0, 286.5), (-553.0, 273.0))
# The roll of a grey cable round its plug, strand by strand: 34 light ones with a dark valley beside each, the first one red (photo 2). Only
# the plug at the front end is seen.
SEEN_STRANDS = ("ribbon_mark", "ribbon_groove") + ("patch_cable", "ribbon_groove") * 33
COVER_SCREWS = ((-538.0, 325.3), (-619.0, 263.5), (-460.5, 262.5))
# 24 V input: a 2 x 3 plug that lies flat in a cut-out at the back edge of the cover, and the place where its boot begins (both photos).
POWER_X, POWER_NOTCH_Y, POWER_BOOT_Y = (-585.0, -566.5), 296.5, 330.5
# Its cable goes over the frame of the case, where a ferrite lies, down to the desk and over its edge: photo 1, on these heights.
POWER_FERRITE = ((-655.0, 408.0, 78.5), (-621.0, 409.5, 79.0))
POWER_CABLE_ON_DESK = ((-678.0, 416.0, 69.0), (-709.0, 429.0, 54.0), (-733.0, 437.0, 43.0), (-747.0, 429.0, 39.6), (-757.0, 411.0, 39.6), (-785.0, 406.0, 39.6), (-815.0, 398.0, 39.6), (-827.0, 382.0, 39.6), (-824.0, 366.0, 39.6))

# --- Wires and cables --------------------------------------------------------------------------------------------

# 4.6 px wide where a module is 48 px (photo 2): 1.4 mm.
WIRE_RADIUS = 0.7
# Three supply wires of the CPU beside each other are 9 px wide.
SUPPLY_RADIUS = 0.55
# Photo 2: the colour goes by the row of the terminal, top to bottom, in the order of the resistor code; the lowest
# row, L+ and M, is white. A module with fewer channels starts at the top as well.
ROW_COLOURS = ("plc_wire_brown", "plc_wire_red", "plc_wire_orange", "plc_wire_yellow", "plc_wire_green", "plc_wire_blue", "plc_wire_violet", "plc_wire_grey", "plc_wire_white")
# These come out of their terminals behind the wires that hang from the rows above, and climb to their place in the pile: photo 1
# looks over the row and sees the arcs of the upper rows only. The lowest row does so only where all nine rows are wired (photo 2).
COVERED_ROWS = range(4, 8)
# Which modules go down through which slot of the lid (photo 2).
BUNDLES = ((0, 1, 2), (3, 4, 5, 6, 7), (8, 9, 10, 11, 12))
# Side view of a bundle, (z, y) of the station for the wires next to the BaseUnits and for the outermost ones, at six stations from
# the top terminals to the lid. The outer line is the outline in photo 1, the inner one lies on the housing; at the lid both are in the slot.
WIRE_COURSE = (((30.0, 37.6), (30.0, 31.6)), ((17.0, 37.2), (17.0, 30.6)), ((4.0, 37.6), (4.0, 31.0)), ((-4.6, 47.0), (-12.4, 43.5)), ((-7.0, 63.0), (-13.0, 62.0)), ((-8.0, 82.0), (-12.0, 82.0)))
# Every wire of the three bundles, traced in photo 2: module, column of terminals, and for each wire (row, place in the pile from
# the back, how far it has moved along the rail at the stations of WIRE_COURSE, in 0.1 mm). A wire from a lower row starts at a
# later station. The numbers are fitted: drawn by _bundle, the wires cover their lines in the photo within 0.7 px rms.
WIRES = (
    (0, 0, ((0, 26, (41, 80, 101, 117, 125, 112)), (1, 8, (37, 75, 96, 103, 97, 78)), (2, 18, (65, 90, 106, 111, 108)), (3, 28, (50, 77, 87, 99, 95)), (4, 15, (34, 62, 75, 88, 82)), (5, 25, (38, 59, 71, 68)), (6, 12, (26, 38, 47, 65)), (7, 10, (13, 50, 64, 65)), (8, 30, (19, 30, 40)))),
    (0, 1, ((0, 9, (41, 75, 103, 123, 115, 94)), (1, 14, (30, 71, 102, 138, 136, 119)), (2, 13, (60, 98, 135, 138, 123)), (3, 20, (42, 84, 139, 142, 115)), (4, 17, (58, 76, 122, 134, 133)), (5, 19, (64, 100, 118, 105)), (6, 24, (73, 102, 136, 137)), (7, 23, (78, 83, 89, 77)), (8, 16, (85, 98, 94)))),
    (1, 0, ((0, 25, (22, 53, 75, 100, 101, 82)), (1, 23, (21, 45, 62, 89, 98, 74)), (2, 22, (45, 70, 90, 97, 88)), (3, 21, (33, 61, 82, 91, 85)), (4, 27, (16, 37, 67, 75, 68)), (5, 29, (8, 52, 60, 51)), (6, 11, (23, 51, 61, 59)), (7, 31, (14, 44, 49, 42)), (8, 6, (47, 68, 71)))),
    (1, 1, ((0, 12, (19, 53, 82, 98, 102, 90)), (1, 22, (28, 68, 93, 121, 134, 127)), (2, 23, (76, 105, 135, 147, 135)), (3, 26, (37, 68, 91, 100, 75)), (4, 24, (23, 51, 61, 68, 61)), (5, 32, (38, 75, 72, 26)), (6, 33, (91, 128, 130, 76)), (7, 34, (92, 118, 114, 57)), (8, 33, (143, 153, 107)))),
    (2, 0, ((0, 24, (27, 48, 59, 78, 84, 69)), (1, 17, (10, 40, 63, 82, 88, 75)), (2, 25, (9, 34, 69, 81, 59)), (3, 27, (22, 43, 69, 60, 27)), (8, 36, (77, 87, 34)))),
    (2, 1, ((0, 28, (42, 78, 91, 91, 77, 49)), (1, 23, (36, 66, 77, 79, 71, 45)), (2, 22, (51, 65, 71, 67, 40)), (3, 26, (33, 53, 68, 59, 22)), (8, 35, (59, 48, 3)))),
    (3, 0, ((0, 10, (64, 108, 140, 166, 180, 176)), (1, 15, (51, 110, 163, 197, 211, 207)), (2, 20, (101, 159, 210, 222, 215)), (3, 30, (71, 136, 212, 228, 220)), (8, 40, (206, 277, 279)))),
    (3, 1, ((0, 23, (55, 96, 131, 198, 224, 212)), (1, 19, (7, 90, 136, 186, 213, 207)), (2, 24, (48, 108, 189, 201, 189)), (3, 21, (43, 103, 197, 213, 195)), (8, 38, (185, 252, 254)))),
    (4, 0, ((0, 14, (25, 47, 76, 115, 148, 156)), (1, 26, (10, 36, 67, 122, 157, 164)), (8, 36, (137, 172, 165)))),
    (4, 1, ((0, 18, (24, 51, 79, 112, 130, 134)), (1, 27, (9, 46, 81, 122, 136, 140)), (8, 37, (110, 140, 130)))),
    (5, 0, ((0, 16, (8, 22, 31, 41, 49, 56)), (1, 28, (15, 37, 41, 50, 54, 49)), (8, 39, (37, 48, 49)))),
    (5, 1, ((0, 22, (25, 40, 51, 58, 48, 34)), (1, 27, (7, 21, 29, 36, 33, 24)), (8, 38, (17, 19, 16)))),
    (6, 0, ((0, 21, (16, 17, 14, 2, -5, -25)), (1, 25, (7, 3, 2, -12, -24, -43)), (8, 36, (-34, -54, -64)))),
    (6, 1, ((0, 12, (16, 40, 57, 36, -5, -59)), (1, 29, (-2, 1, 6, 0, -26, -72)), (8, 41, (-57, -96, -131)))),
    (7, 0, ((0, 17, (21, 38, 39, 17, -12, -67)), (1, 16, (1, 15, 24, 10, -26, -88)), (2, 18, (18, 31, 10, -29, -90)), (3, 19, (-1, 4, -7, -45, -108)), (4, 8, (-4, -4, -21, -57, -113)), (5, 22, (-16, -26, -62, -119)), (6, 23, (-24, -40, -63, -128)), (7, 33, (-25, -71, -105, -153)), (8, 34, (-67, -103, -143)))),
    (7, 1, ((0, 20, (59, 92, 92, 56, 10, -45)), (1, 31, (50, 81, 87, 45, -8, -53)), (2, 24, (77, 77, 42, -6, -60)), (3, 28, (44, 52, 29, -13, -61)), (4, 30, (27, 35, 13, -38, -96)), (5, 26, (23, 5, -43, -117)), (6, 27, (11, -21, -68, -129)), (7, 32, (7, -54, -108, -173)), (8, 35, (-42, -98, -166)))),
    (8, 0, ((0, 26, (14, 43, 59, 95, 120, 149)), (1, 15, (12, 49, 67, 88, 103, 100)), (2, 27, (16, 13, 9, 23, 59)), (3, 28, (28, 32, 38, 59, 103)), (8, 36, (71, 103, 120)))),
    (8, 1, ((0, 23, (24, 44, 46, 59, 90, 112)), (1, 35, (8, 21, 67, 95, 108, 126)), (2, 20, (16, 19, 27, 48, 79)), (3, 22, (20, 39, 57, 88, 107)), (8, 30, (87, 118, 141)))),
    (9, 0, ((0, 24, (22, 35, 42, 53, 74, 99)), (1, 27, (6, 22, 33, 48, 67, 80)), (2, 29, (2, 10, 41, 73, 99)), (3, 26, (14, 21, 31, 40, 57)), (8, 37, (21, 45, 69)))),
    (9, 1, ((0, 25, (33, 50, 52, 54, 68, 84)), (1, 19, (12, 41, 49, 54, 68, 88)), (2, 28, (27, 37, 45, 64, 88)), (3, 33, (11, 22, 32, 60, 96)), (8, 34, (19, 42, 63)))),
    (10, 0, ((0, 29, (21, 36, 70, 56, 46, 50)), (1, 31, (0, 15, 31, 37, 28, 22)), (2, 28, (6, 20, 27, 28, 15)), (3, 27, (35, 54, 50, 44, 20)), (8, 38, (11, 15, 0)))),
    (10, 1, ((0, 22, (21, 53, 62, 56, 48, 37)), (1, 23, (5, 40, 55, 56, 48, 43)), (2, 30, (29, 54, 55, 50, 45)), (3, 32, (19, 37, 38, 31, 24)), (8, 26, (6, 16, -22)))),
    (11, 0, ((0, 28, (29, 43, 39, 16, 4, -11)), (1, 25, (5, 14, 21, 18, 8, -12)), (2, 26, (-8, 1, 4, -6, -26)), (3, 24, (10, 16, 17, 5, -23)), (8, 37, (-19, -24, -40)))),
    (11, 1, ((0, 23, (52, 69, 63, 47, 33, 9)), (1, 31, (14, 48, 50, 22, 1, -30)), (2, 30, (10, 28, 11, -39, -59)), (3, 29, (13, 24, 22, 10, -21)), (8, 38, (-34, -61, -84)))),
    (12, 0, ((0, 24, (9, 4, -4, -20, -29, -54)), (1, 30, (-11, -16, -17, -36, -51, -71)), (8, 37, (-59, -75, -102)))),
    (12, 1, ((0, 23, (-4, -18, -35, -52, -60, -89)), (1, 29, (-13, -28, -39, -69, -85, -114)), (8, 40, (-75, -110, -135)))),
)
# Network cables, CAT 5e: 17 px wide where photo 2 has 3.2 px to the mm.
PATCH_RADIUS = 2.75
# The boot of each plug, where the cable leaves it, and the way the plug points: port P3 of the CPU, the upper and the lower port of the
# BusAdapter. The upper one is solved from its corners in photo 2 (off by 1 to 2 px); the lower one lies in parallel, half hidden.
PATCH_ENDS = ((-497.0, 175.0, 185.5), (-576.1, 151.0, 186.9), (-576.5, 152.3, 168.0))
PATCH_WAYS = ((0.03, 0.04, -1.0), (1.0, 0.07, 0.0), (1.0, 0.04, 0.0))
# The three hang in loops and are held together by a tie. Their courses from the boots to the tie, and that of the two that go on
# behind the CPU: elastic rods fitted to the lines of the cables in photos 1 and 2 (off them by 1 px in the middle, 6 px at most).
TIE = (-595.0, 226.5, 145.5)
PATCH_LOOPS = (
    ((-497.4, 175.8, 191.5), (-509.2, 179.4, 197.1), (-523.2, 182.9, 201.7), (-537.3, 185.7, 206.3), (-551.5, 187.2, 211.1), (-565.9, 188.0, 215.7), (-580.6, 190.0, 218.0), (-593.5, 196.1, 213.8), (-602.2, 204.3, 204.6), (-608.7, 212.7, 193.9), (-611.9, 220.7, 181.6), (-609.9, 226.4, 167.8), (-604.5, 230.0, 154.1)),
    ((-587.0, 153.0, 187.8), (-596.5, 155.6, 188.8), (-607.3, 161.2, 190.1), (-619.9, 168.3, 194.5), (-630.8, 178.2, 197.1), (-635.0, 192.3, 195.4), (-633.3, 206.0, 189.5), (-626.6, 214.8, 179.5), (-616.7, 220.4, 169.5), (-607.7, 225.7, 158.7), (-599.1, 226.6, 147.5)),
    ((-586.5, 154.8, 168.6), (-595.0, 159.0, 170.2), (-605.6, 171.0, 168.9), (-608.9, 182.9, 163.5), (-610.7, 195.3, 158.4), (-609.4, 207.8, 153.4), (-604.0, 219.0, 148.2)),
)
PATCH_BEHIND_CPU = ((-580.8, 230.4, 141.8), (-565.8, 235.1, 133.4), (-549.4, 237.6, 127.5), (-532.2, 234.1, 129.0), (-516.5, 227.1, 133.5), (-500.7, 219.9, 137.2), (-484.1, 213.8, 138.4), (-466.9, 209.8, 136.8), (-449.6, 208.1, 133.0), (-432.6, 207.4, 128.1), (-415.3, 206.4, 124.0), (-397.8, 204.1, 122.5), (-380.6, 200.5, 124.6), (-356.0, 196.5, 130.5))
# The second one of these: how far it lies to the back of the first and below it, along X. Seen from both photos it hides behind the first
# from x -500 to -390.
SECOND_ASIDE = ((-535.0, 6.0), (-508.0, 4.8), (-484.0, 3.2), (-440.0, 3.2), (-393.0, 1.0), (-377.0, -2.0), (-356.0, -6.0))
SECOND_BELOW = ((-535.0, 0.8), (-508.0, -2.4), (-484.0, -4.6), (-440.0, -4.6), (-393.0, -5.5), (-377.0, -5.2), (-356.0, -3.0))
# The third one, to the Raspberry Pi. Photo 1 never shows it before (-428, 256, 82), where the lines of both photos meet, so it is laid
# behind the first as seen from there.
PATCH_TO_PI = ((-569.0, 239.5, 131.0), (-552.6, 242.8, 123.2), (-535.1, 239.3, 124.7), (-519.5, 232.4, 129.1), (-503.6, 225.2, 132.8), (-487.2, 219.8, 133.3), (-471.7, 219.0, 129.0), (-459.0, 227.3, 116.5), (-447.8, 240.2, 99.6), (-436.0, 253.0, 83.5), (-428.0, 264.0, 82.0), (-426.0, 280.0, 84.5))


# --- Shapes ------------------------------------------------------------------------------------------------------


def _merge(name: str, parent: bpy.types.Object, parts: list[bpy.types.Object]) -> bpy.types.Object:
    """One mesh for many small pieces: a browser draws one node faster than hundreds."""
    combined = bmesh.new()
    colours: list[bpy.types.Material] = []
    for part in parts:
        mesh = part.data
        mesh.transform(part.matrix_basis)
        remap = []
        for material in mesh.materials:
            if material not in colours:
                colours.append(material)
            remap.append(colours.index(material))
        for polygon in mesh.polygons:
            polygon.material_index = remap[polygon.material_index]
        combined.from_mesh(mesh)
        bpy.data.objects.remove(part)
        bpy.data.meshes.remove(mesh)
    mesh = bpy.data.meshes.new(name)
    combined.to_mesh(mesh)
    combined.free()
    for material in colours:
        mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def _rectangle(low: Sequence[float], high: Sequence[float]) -> list[tuple[float, float]]:
    return [(low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1])]


def _plate(name: str, parent: bpy.types.Object, outline: Sequence[Sequence[float]], holes: Sequence[Sequence[Sequence[float]]], z_low: float, z_high: float) -> bpy.types.Object:
    """A black plate in XY with holes cut through it."""
    built = bmesh.new()
    edges = []
    for loop in (outline, *holes):
        corners = [built.verts.new((x, y, z_low)) for x, y in loop]
        edges += [built.edges.new(pair) for pair in zip(corners, corners[1:] + corners[:1])]
    filled = bmesh.ops.triangle_fill(built, edges=edges, use_beauty=True, use_dissolve=False)
    faces = [item for item in filled["geom"] if isinstance(item, bmesh.types.BMFace)]
    pulled = bmesh.ops.extrude_face_region(built, geom=faces, use_keep_orig=True)
    bmesh.ops.translate(built, vec=(0.0, 0.0, z_high - z_low), verts=[item for item in pulled["geom"] if isinstance(item, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    # The broken upper edge is a light line (photo 2).
    rim = [edge for edge in built.edges if all(vert.co.z == z_high for vert in edge.verts) and any(abs(face.normal.z) < 0.1 for face in edge.link_faces)]
    bmesh.ops.bevel(built, geom=rim, offset=0.4, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=True, material=1)
    return kit.add(name, parent, kit.from_bmesh(name, built), ("plc_box", "plc_rim"))


def _sweep(name: str, parent: bpy.types.Object, rings: Sequence[Sequence[Point]], colour: str, crests: Sequence[int] = ()) -> bpy.types.Object:
    """A closed cross-section carried along a path: every ring is the section at one place. crests are the sides of the section that
    have the grey of a worn edge."""
    built = bmesh.new()
    loops = [[built.verts.new(point) for point in ring] for ring in rings]
    for before, after in itertools.pairwise(loops):
        for index in range(len(before)):
            following = (index + 1) % len(before)
            built.faces.new((before[index], before[following], after[following], after[index])).material_index = int(index in crests)
    built.faces.new(loops[0])
    built.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), (colour, "plc_strip") if crests else colour)


def _screw(name: str, parent: bpy.types.Object, at: Point, outward: Point = (0.0, 0.0, 1.0), radius: float = 3.6, around: float = 0.7) -> bpy.types.Object:
    """A zinc-plated screw in its dark hole: a low dome, which always has a side that catches a lamp, and a recess with six lobes."""
    axis = Vector(outward)
    side = axis.orthogonal().normalized()
    other = axis.cross(side)
    # (radius, height over the plate, how far the lobes stand out, colour of the face to the next ring), from the outside inwards.
    rings = ((radius + around, 0.05, 0.0, 0), (radius, 0.05, 0.0, 1), (0.96 * radius, 0.35, 0.0, 1), (0.78 * radius, 0.7, 0.0, 1), (0.54 * radius, 0.85, 0.0, 1), (0.5 * radius, 0.85, 0.16, 2), (0.36 * radius, 0.3, 0.16, 1))
    built = bmesh.new()
    loops = []
    for size, height, lobes, _ in rings:
        turns = [math.radians(15.0 * step) for step in range(24)]
        loops.append([built.verts.new(Vector(at) + height * axis + size * (1.0 + lobes * math.cos(6 * turn)) * (math.cos(turn) * side + math.sin(turn) * other)) for turn in turns])
    for (before, after), (*_, colour) in zip(itertools.pairwise(loops), rings):
        for (a, b), (c, d) in zip(zip(before, before[1:] + before[:1]), zip(after, after[1:] + after[:1])):
            built.faces.new((a, b, d, c)).material_index = colour
    built.faces.new(loops[-1]).material_index = 1
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), ("plc_hole", "plc_screw", "plc_dark"))


def _print(parent: bpy.types.Object, body: str, at: Point, size: float, turn_deg: Point = (90.0, 0.0, 0.0), align: str = "LEFT", colour: str = "print_white", width: float | None = None) -> bpy.types.Object:
    """Flat lettering with few triangles; it has no edge, which nobody sees at 1 to 3 mm. width squeezes the line to that length:
    Siemens prints with a narrower font."""
    line = kit.text(body, parent, body, at, size, colour, turn_deg, align, depth=0.0, resolution=1 if size < 2.0 else 2)
    if width is not None:
        across = [vert.co.x for vert in line.data.vertices]
        line.scale.x = width * MM / (max(across) - min(across))
    return line


def _quads(name: str, parent: bpy.types.Object, quads: Sequence[Sequence[Point]], colour: str) -> bpy.types.Object:
    """Flat prints and dark fields, four corners each."""
    built = bmesh.new()
    for corners in quads:
        built.faces.new([built.verts.new(corner) for corner in corners])
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def _along(profile: Sequence[Sequence[float]], place: float) -> float:
    """The second value of a profile at a place between its points."""
    places, values = zip(*profile)
    return float(np.interp(place, places, values))


def _on(profile: Sequence[tuple[float, float]], bottom: float = 0.0) -> Callable[[float], float]:
    """Where a print lies on a front of this profile: a hair in front of it."""
    return lambda z: _along(profile, z - bottom) - 0.08


def _tiles(name: str, parent: bpy.types.Object, spots: Sequence[tuple[float, float, float, float]], front: Callable[[float], float], colour: str) -> bpy.types.Object:
    """Flat prints (x0, z0, x1, z1) on a front of the station, which looks to -Y."""
    return _quads(name, parent, [((x0, front(z0), z0), (x1, front(z0), z0), (x1, front(z1), z1), (x0, front(z1), z1)) for x0, z0, x1, z1 in spots], colour)


def _code(parent: bpy.types.Object, low: tuple[float, float], high: tuple[float, float], front: Callable[[float], float], seed: int) -> bpy.types.Object:
    """A printed 2D code between two corners (x, z): a frame whose lower right corner is filled, and in it a scatter of light
    cells, neighbours in one piece (photo 2; its cells are too small to read)."""
    rng, line, cells = random.Random(seed), 0.3, 24
    (x0, z0), (x1, z1) = low, high
    spots = [(x0, z0, x1, z0 + line), (x0, z1 - line, x1, z1), (x0, z0, x0 + line, z1), (x1 - line, z0, x1, z1)]
    spots += [(x1 - 0.13 * step * (x1 - x0), z0 + 0.05 * (3 - step) * (z1 - z0), x1, z0 + 0.05 * (4 - step) * (z1 - z0)) for step in (1, 2, 3)]
    wide, tall = 0.77 * (x1 - x0) / cells, 0.79 * (z1 - z0) / cells
    left, bottom = x0 + 0.08 * (x1 - x0), z0 + 0.11 * (z1 - z0)
    for row in range(cells):
        at = 0
        for light, run in itertools.groupby(row in (0, cells - 1) and column % 2 == 0 or rng.random() < 0.56 for column in range(cells)):
            length = len(list(run))
            if light:
                spots.append((left + wide * at, bottom + tall * row, left + wide * (at + length), bottom + tall * (row + 1)))
            at += length
    return _tiles("code", parent, spots, front, "plc_print")


# --- Siemens housings --------------------------------------------------------------------------------------------


def _palette_for(material: bpy.types.Material) -> str:
    colour = Vector(material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3])
    return min(VENDOR_COLOURS, key=lambda entry: (Vector(entry[0]) - colour).length)[1]


def _seen(built: bmesh.types.BMesh, beside: Sequence[float]) -> None:
    """Take away the faces that no eye in front of the station can reach: the inside, and the sides that touch the
    same housing standing at the given distances along the rail. It leaves a fifth of a module, in full detail."""
    corners, faces = [], []
    built.verts.index_update()
    for offset in (0.0, *beside):
        first = len(corners)
        corners += [vert.co + Vector((offset * MM, 0.0, 0.0)) for vert in built.verts]
        faces += [[first + vert.index for vert in face.verts] for face in built.faces]
    tree = BVHTree.FromPolygons(corners, faces)
    views = [
        Vector((math.cos(turn) * math.cos(rise), math.sin(turn) * math.cos(rise), math.sin(rise)))
        for rise in (0.12, 0.45, 0.8, 1.2)
        for turn in (step * math.pi / 8 for step in range(16))
    ]

    def reached(face: bmesh.types.BMFace) -> bool:
        middle = face.calc_center_median()
        for point in (middle, *(middle.lerp(vert.co, 0.8) for vert in face.verts)):
            for view in views:
                side = face.normal if face.normal.dot(view) > 0 else -face.normal
                if tree.ray_cast(point + 2e-5 * (side + view), view)[0] is None:
                    return True
        return False

    bmesh.ops.delete(built, geom=[face for face in built.faces if not reached(face)], context="FACES")
    bmesh.ops.remove_doubles(built, verts=built.verts[:], dist=1e-5)
    bmesh.ops.dissolve_limit(built, angle_limit=math.radians(0.5), verts=built.verts[:], edges=built.edges[:], delimit={"MATERIAL"})


# Openings of the end walls, which are plain in the Siemens files. Columns are (x from, to, depth), rows (distance behind the
# fronts from, to); a closed field is a shallow panel. The walls lean: (distance behind the fronts, height).
OPEN, CLOSED = 1.3, 0.7
# Module: lower end in photo 2, +-0.2; photo 1 shows the same three rows at the upper end, which mirrors the lower one.
MODULE_BACK, MODULE_TALL = BACK - 15.7, 73.2
MODULE_WALL = ((0.77, 3.63), (12.85, 2.70), (23.55, 2.18))
MODULE_COLUMNS = ((1.1, 2.2, OPEN), (2.9, 4.7, CLOSED), (5.3, 10.3, OPEN), (11.0, 12.5, CLOSED), (13.1, 14.3, OPEN))
MODULE_ROWS = ((3.0, 8.4), (9.4, 15.8), (16.8, 23.0))
# CPU, lower end in photo 2: a grid under the front block, a row of slots beside it, two rows in the leaning foot. Upper end in
# photo 1: the same columns, all open.
CPU_COLUMNS = tuple((44.2 + 3.95 * index, 47.3 + 3.95 * index, CLOSED if index in (6, 12) else OPEN) for index in range(14))
CPU_ROWS = ((9.9, 15.7), (16.5, 22.7), (23.5, 29.6), (30.4, 36.3), (37.1, 43.2), (44.0, 50.1))
CPU_SLOTS = tuple((8.2 + 3.75 * index, 10.9 + 3.75 * index, OPEN) for index in range(9))
FOOT_COLUMNS = tuple((0.6 + 3.97 * index, 3.6 + 3.97 * index, OPEN if index in (2, 3, *range(6, 17), 21, 22) else CLOSED) for index in range(25))
FOOT_ROWS = ((55.6, 62.2), (63.6, 70.2))
CPU_UPPER_WALL = ((0.71, 112.21), (12.79, 113.15), (24.89, 113.71), (37.0, 113.9), (57.6, 113.9))
CPU_UPPER_ROWS = tuple((7.3 * row + 0.3, 7.3 * row + 6.5) for row in range(1, 8))


def _grille(built: bmesh.types.BMesh, place: Callable[[float, float, float], Vector], field: Sequence[float], columns: Sequence[tuple[float, float, float]], rows: Sequence[tuple[float, float]], colours: tuple[int, int, int]) -> None:
    """A wall with openings where columns and rows cross. place gives the point at (x, distance behind the fronts, depth), field is
    (x0, y0, x1, y1) of the wall, colours are the materials of the wall, of the ground of an opening and of a closed field."""

    def face(corners: Sequence[tuple[float, float, float]], outward: Vector, colour: int) -> None:
        made = built.faces.new([built.verts.new(place(*corner)) for corner in corners])
        made.normal_update()
        if made.normal.dot(outward) < 0.0:
            made.normal_flip()
        made.material_index = colour

    def level(x0: float, y0: float, x1: float, y1: float, depth: float, colour: int) -> None:
        face([(x0, y0, depth), (x1, y0, depth), (x1, y1, depth), (x0, y1, depth)], place(x0, y0, -1.0) - place(x0, y0, 0.0), colour)

    wall, ground, panel = colours
    x0, y0, x1, y1 = field
    across = [y0, *itertools.chain(*rows), y1]
    along = [x0, *itertools.chain(*(column[:2] for column in columns)), x1]
    for low, high in zip(across[::2], across[1::2]):
        level(x0, low, x1, high, 0.0, wall)
    for low, high in rows:
        for left, right in zip(along[::2], along[1::2]):
            level(left, low, right, high, 0.0, wall)
        for left, right, depth in columns:
            level(left, low, right, high, depth, ground if depth == OPEN else panel)
            middle = place((left + right) / 2, (low + high) / 2, depth / 2)
            ring = [(left, low), (right, low), (right, high), (left, high)]
            for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
                face([(ax, ay, 0.0), (bx, by, 0.0), (bx, by, depth), (ax, ay, depth)], middle - place((ax + bx) / 2, (ay + by) / 2, depth / 2), wall)


def _clear_wall(built: bmesh.types.BMesh, inside: Callable[[float, float, float], bool]) -> None:
    """Take away the faces across the part whose corners (x, y up, z towards the front, in mm of the STEP frame) are all inside."""
    built.normal_update()
    doomed = [face for face in built.faces if abs(face.normal.y) > 0.9 and all(inside(*(vert.co / MM)) for vert in face.verts)]
    if not doomed:
        raise RuntimeError("plc: a Siemens housing has no end wall where the grille belongs")
    bmesh.ops.delete(built, geom=doomed, context="FACES")


def _open_module(built: bmesh.types.BMesh, colours: tuple[int, int, int]) -> None:
    """The grilles of both ends of a module."""
    end = MODULE_WALL[-1][0]

    def open_end(upper: bool) -> None:
        def place(x: float, y: float, depth: float) -> Vector:
            height = _along(MODULE_WALL, y) + depth
            return Vector((x, MODULE_TALL - height if upper else height, MODULE_BACK - y)) * MM

        _clear_wall(built, lambda x, height, out: 0.7 < MODULE_BACK - out < end + 0.05 and (MODULE_TALL - height if upper else height) < 5.7)
        _grille(built, place, (0.0, MODULE_WALL[0][0], MODULE_WIDTH, end), MODULE_COLUMNS, MODULE_ROWS, colours)

    # Some housings have a cup 1 to 3 mm behind the wall, which would close the openings. It goes on behind the lock.
    bmesh.ops.bisect_plane(built, geom=[*built.verts, *built.edges, *built.faces], plane_co=Vector((0.0, 0.0, MODULE_BACK - end)) * MM, plane_no=(0.0, 0.0, 1.0))
    for upper in (False, True):
        open_end(upper)


def _open_cpu(built: bmesh.types.BMesh, colours: tuple[int, int, int], foot: int) -> None:
    """The grilles of both ends of the CPU, and its leaning foot, which is as light as the grid in photo 2 although it looks down:
    foot is its own material."""

    def cut(at: Point, across: Point) -> None:
        bmesh.ops.bisect_plane(built, geom=[*built.verts, *built.edges, *built.faces], plane_co=Vector(at) * MM, plane_no=across)

    def lower(x: float, y: float, depth: float) -> Vector:
        return Vector((x, _foot(y) + depth, BACK - y)) * MM

    def upper(x: float, y: float, depth: float) -> Vector:
        return Vector((x, _along(CPU_UPPER_WALL, y) - depth, BACK - y)) * MM

    _clear_wall(built, lambda x, height, out: height < 0.05)
    cut((0.0, 0.0, BACK - FOOT_START), (0.0, 0.0, 1.0))
    for vert in built.verts:
        vert.co.y = max(vert.co.y, _foot(BACK - vert.co.z / MM) * MM)
    _grille(built, lower, (BLOCK_X, 7.4, CPU_WIDTH, 52.0), CPU_COLUMNS, CPU_ROWS, colours)
    _grille(built, lower, (0.0, 43.0, BLOCK_X, 52.0), CPU_SLOTS, ((45.0, 48.4),), colours)
    _grille(built, lower, (0.0, 52.0, CPU_WIDTH, BACK), FOOT_COLUMNS, FOOT_ROWS, (foot, *colours[1:]))
    back = CPU_UPPER_WALL[-1][0]
    cut((0.0, 0.0, BACK - back), (0.0, 0.0, 1.0))
    cut((BLOCK_X, 0.0, 0.0), (1.0, 0.0, 0.0))
    _clear_wall(built, lambda x, height, out: height > 112.0 and 0.6 < BACK - out < back + 0.05 and x > BLOCK_X - 0.05)
    _grille(built, upper, (BLOCK_X, CPU_UPPER_WALL[0][0], CPU_WIDTH, back), [(low, high, OPEN) for low, high, _ in CPU_COLUMNS], CPU_UPPER_ROWS, colours)


# The foot of the real CPU leans in towards its back, from 48 behind the fronts on: photo 2 shows its lower edge 18 px
# above that of the Siemens file, 6.5 mm. The file is upright there.
FOOT_START, FOOT_LEAN = 48.0, 6.5


def _foot(y: float) -> float:
    """How far the lower end of the CPU is set in at this distance behind the fronts."""
    return FOOT_LEAN * max(0.0, y - FOOT_START) / (BACK - FOOT_START)


_vendor_meshes: dict[tuple[str, tuple[float, ...]], bpy.types.Mesh] = {}


def _vendor_mesh(article: str, beside: tuple[float, ...]) -> bpy.types.Mesh:
    """A Siemens part in its STEP frame (X across the slot from its left edge, Y up, Z out of the back towards the
    front), in palette colours and without what cannot be seen. One mesh is shared by all slots of an article."""
    key = (article, beside)
    if key in _vendor_meshes:
        return _vendor_meshes[key]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(VENDOR_DIR / f"{VENDOR_FILES[article]}.glb"))
    imported = [obj for obj in bpy.data.objects if obj not in before]
    left_out = (*VENDOR_PRINTS, SERVER_IN_CPU_FILE, SUPPLY_PLUG) if article == VENDOR_CPU else VENDOR_PRINTS
    built, colours = bmesh.new(), []
    for obj in imported:
        if obj.type != "MESH" or any(word.lower() in obj.name.lower() for word in left_out):
            continue
        mesh = obj.data
        mesh.transform(obj.matrix_world)
        names = [_palette_for(material) for material in mesh.materials]
        colours += [name for name in dict.fromkeys(names) if name not in colours]
        for polygon in mesh.polygons:
            polygon.material_index = colours.index(names[polygon.material_index])
        built.from_mesh(mesh)
    for obj in imported:
        bpy.data.objects.remove(obj)
    bmesh.ops.translate(built, vec=Vector(VENDOR_SHIFT.get(article, (0.0, 0.0, 0.0))) * MM, verts=built.verts[:])
    grille = ("plc_blue_grey", "plc_hole", "plc_panel", "plc_front")
    colours += [name for name in grille if name not in colours]
    wall, ground, panel, front = map(colours.index, grille)
    if article == VENDOR_CPU:
        _open_cpu(built, (wall, ground, panel), front)
    elif article in {entry[-1] for entry in MODULES}:
        _open_module(built, (wall, ground, panel))
    # Hooks and contacts that reach into the slot on the left.
    bmesh.ops.bisect_plane(built, geom=[*built.verts, *built.edges, *built.faces], plane_co=(0.0, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0), clear_inner=True)
    _seen(built, beside)
    # The fronts are grained and catch the lamps, the walls are smooth and dark (photo 2).
    for face in built.faces:
        # The importer marks the faces smooth. The large ones have many corners, and smooth shading draws shadows across them.
        face.smooth = False
        if face.material_index == wall and abs(face.normal.z) > 0.75:
            face.material_index = front
    mesh = bpy.data.meshes.new(f"siemens_{article}")
    built.to_mesh(mesh)
    built.free()
    if not mesh.polygons:
        raise RuntimeError(f"plc: nothing is left of the Siemens model {article}")
    for name in colours:
        mesh.materials.append(kit.material(name))
    _vendor_meshes[key] = mesh
    return mesh


def _vendor_part(name: str, station: bpy.types.Object, article: str, left: float, back: float, bottom: float, beside: tuple[float, ...] = ()) -> None:
    obj = bpy.data.objects.new(name, _vendor_mesh(article, beside))
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = station
    # STEP (x, y, z) to station (x, -z, y).
    obj.rotation_euler = (math.pi / 2, 0.0, 0.0)
    obj.location = Vector((left, back, bottom)) * MM
    obj["source"] = f"Siemens CAx model {article} ({VENDOR_FILES[article]}), hidden faces removed"


# --- Station -----------------------------------------------------------------------------------------------------

BUS_ADAPTER_X, BUS_ADAPTER_BOTTOM = 23.5, HEIGHT - 69.35
# Fronts of the Siemens files, cut by rays: (height, distance behind the plane of the fronts). In a module the label strip lies in
# a recess.
MODULE_FRONT = ((3.6, 0.77), (8.0, 0.6), (14.0, 0.39), (22.0, 0.2), (26.45, 0.12), (26.5, 1.23), (57.5, 1.23), (58.6, 0.44), (63.0, 0.32), (65.0, 0.59), (69.6, 0.77))
CPU_FRONT = ((0.0, 7.4), (10.0, 6.36), (20.0, 5.58), (30.0, 5.05), (45.9, 4.7), (46.6, 0.71), (60.0, 0.28), (71.0, 0.05), (80.0, 0.0), (95.0, 0.17), (105.0, 0.3), (112.0, 0.68))
CPU_LABEL_DEPTH, CPU_LEDGE = 1.07, 42.7
BUS_ADAPTER_WALL = ((1.2, 67.6), (13.3, 68.55), (25.4, 69.11), (37.5, 69.3), (54.6, 69.3))
BUS_ADAPTER_FRONT = ((5.0, 1.1), (10.0, 0.93), (20.0, 0.65), (30.0, 0.52), (40.0, 0.53), (50.0, 0.67), (60.0, 1.23), (69.3, 1.23))


def _cpu(station: bpy.types.Object) -> None:
    _vendor_part("cpu_1512sp_f_1_pn_housing", station, VENDOR_CPU, 0.0, BACK, 0.0)
    # The BusAdapter is 69.3 mm tall; its top is level with the CPU, its front with the CPU front, and its right side
    # touches the front block (CPU manual Fig. 2-2; photo 2).
    _vendor_part("bus_adapter_ba_2xrj45", station, VENDOR_BUS_ADAPTER, BUS_ADAPTER_X, 59.6, BUS_ADAPTER_BOTTOM)

    front, adapter = _on(CPU_FRONT), _on(BUS_ADAPTER_FRONT, BUS_ADAPTER_BOTTOM)

    def label(z: float) -> float:
        return CPU_LABEL_DEPTH - 0.05

    def text(body: str, x: float, z: float, size: float, align: str = "LEFT", on: Callable[[float], float] = front, letter: float = 0.68) -> bpy.types.Object:
        # letter: its width as a share of the size, measured on "SIMATIC" and "ET 200SP" in photo 2.
        return _print(station, body, (x, on(z), z), size, align=align, colour="plc_print", width=letter * size * len(body))

    # Prints: places from the print of the Siemens file, codes and texts from photo 2.
    pieces = [
        text("CPU 1512SP F-1 PN", 95.5, 109.8, 1.6, "RIGHT"),
        text("SIMATIC", 47.0, 67.1, 2.9),
        text("ET 200SP", 47.0, 63.4, 2.9),
        text("6ES7 512-1SK01-0AB0", 47.0, 48.6, 1.5, letter=0.6),
        text("6ES7 193-6AR00-0AA0", 25.0, 48.6, 1.4, on=adapter, letter=0.6),
        *(text(body, 47.2, z, 1.1) for body, z in (("FS:05", 55.6), ("V2.9.2", 53.6))),
        text("BA 2xRJ45", 42.0, 112.9, 1.4, "RIGHT", adapter),
        text("0.25 Nm", 27.0, 104.0, 1.2, on=adapter),
        *(text(body, x, 103.6, 1.2, "CENTER") for body, x in (("R/S", 81.9), ("ER", 84.4), ("MT", 86.8))),
        text("PWR", 83.6, 52.4, 1.3),
        *(text(body, 79.5, z, 1.3) for body, z in (("RUN", 38.6), ("STOP", 36.0), ("MRES", 33.4), ("X50", 24.0), ("PUSH", 20.2))),
        _print(station, "MAC ADDRESS", (2.0, 42.55, 40.0), 1.7, colour="plc_print"),
        _print(station, "30-B8-51-90", (2.0, 42.55, 37.2), 1.7, colour="plc_print"),
        _code(station, (68.3, 50.2), (80.0, 62.5), front, seed=1),
        _code(station, (26.5, 73.0), (39.2, 86.3), adapter, seed=2),
        # Sketch of the two ports.
        _tiles("port_sketch", station, [spot for z in (57.6, 63.9) for spot in ((24.6, z, 30.6, z + 0.18), (24.6, z + 5.0, 30.6, z + 5.18), (24.6, z, 24.78, z + 5.18), (30.42, z, 30.6, z + 5.18), (26.4, z + 1.2, 28.8, z + 1.38), (26.4, z + 3.2, 28.8, z + 3.38))], adapter, "plc_print"),
        # The Siemens file has two openings here through which something white shows; ours has none.
        _tiles("adapter_front", station, [(40.4, 63.0, 42.9, 69.8)], adapter, "plc_front"),
        _tiles("port_leds", station, [(x, z, x + 0.9, z + 1.2) for x, z in ((35.3, 98.8), (37.2, 98.9), (35.4, 93.4), (37.4, 93.5))], adapter, "plc_hole"),
        # A nick in the cover of our CPU.
        _tiles("nick", station, [(66.3, 31.6, 67.1, 33.2)], front, "plc_dark"),
        _tiles("status_leds", station, [(81.2, 105.7, 82.3, 106.8), (81.2, 51.8, 82.3, 52.9)], front, "plc_led_on"),
        _tiles("dark_leds", station, [(83.8, 105.7, 84.9, 106.8), (86.2, 105.7, 87.3, 106.8)], front, "plc_hole"),
        # The gap between the BusAdapter and the front block, and in it the edge of the block.
        _tiles("seam", station, [(43.0, low, 43.6, high) for low, high in itertools.pairwise((50.0, 60.0, 71.0, 80.0, 95.0, 105.0, 112.0))], front, "plc_hole"),
        # The label strip: a grey film with a dark gap on its left, and the round lens at its lower end.
        _tiles("label_strip", station, [(49.9, 70.2, 60.5, 101.3)], label, "plc_film"),
        _tiles("label_gap", station, [(48.8, 70.2, 49.9, 101.3), (60.5, 70.2, 60.8, 101.3)], label, "plc_hole"),
        kit.cylinder("label_lens", station, (54.8, CPU_LABEL_DEPTH, 72.9), (54.8, CPU_LABEL_DEPTH - 0.3, 72.9), 3.2, "plc_dark", segments=20),
        kit.cylinder("label_lens", station, (54.8, CPU_LABEL_DEPTH, 72.9), (54.8, CPU_LABEL_DEPTH - 0.4, 72.9), 2.8, "plc_flap", segments=20),
        # The supply plug between flat walls, with the entries of its wires (photo 2).
        kit.box("plug_wall", station, (0.5, CPU_LEDGE, 0.5), (18.0, CPU_LEDGE + 1.0, 34.5), "plc_front"),
        kit.box("supply_plug", station, (8.5, CPU_LEDGE - 2.0, 4.5), (20.5, CPU_LEDGE + 0.5, 22.5), "plc_panel", bevel=0.6),
        _quads("plug_openings", station, [[(x, CPU_LEDGE - 0.08, z) for x, z in _rectangle(low, high)] for low, high in (((20.5, 4.5), (22.5, 22.0)), ((8.6, 27.6), (10.9, 32.4)), ((12.3, 27.6), (15.2, 30.4)))], "plc_hole"),
        # Between the plug and the front block: a groove and a raised rib.
        _quads("groove", station, [[(x, CPU_LEDGE - 0.08, z) for x, z in _rectangle((29.8, 6.0), (32.2, 44.0))]], "plc_hole"),
        kit.box("rib", station, (34.0, CPU_LEDGE - 1.2, 4.6), (38.4, CPU_LEDGE + 0.5, 44.5), "plc_front"),
        # Slits between the grid and the foot.
        _quads("foot_slits", station, [[(x, y, _foot(y) - 0.05) for x, y in _rectangle((x0, 51.0), (x1, 52.3))] for x0, x1 in ((17.5, 27.0), (69.0, 71.5), (75.5, 85.0), (92.0, 94.5), (96.0, 98.5))], "plc_hole"),
        # The memory card in its slot, and the edge of the cover beside it.
        _tiles("card_slot", station, [(90.0, 9.0, 94.0, 21.0), (90.0, 21.0, 94.0, 33.5)], front, "plc_hole"),
        kit.box("memory_card", station, (91.5, 4.6, 9.8), (92.8, 7.2, 33.0), "plc_card"),
        # Openings in the upper end of the BusAdapter, which stay flat: photo 1 looks along them.
        _quads("adapter_vents", station, [[(x, y, BUS_ADAPTER_BOTTOM + _along(BUS_ADAPTER_WALL, y) + 0.05) for x, y in _rectangle((left, low), (left + 2.9, high))] for left in (25.2, 29.2, 33.2, 37.2) for low, high in CPU_UPPER_ROWS[:6]], "plc_hole"),
    ]
    _merge("cpu_1512sp_f_1_pn", station, pieces)


def _terminal(index: int, row: int, column: int) -> Vector:
    """Wire entry of a push-in terminal; row 0 at the top, row 8 is L+ and M."""
    return Vector((CPU_WIDTH + index * MODULE_WIDTH + ENTRY_X[column], TERMINAL_FACE, ENTRY_TOP - ENTRY_PITCH * row))


# What stands on one level with the terminals of a BaseUnit, from its left edge. Entries nearly touch (photo 2).
ENTRY_SIZE, ENTRY_DEPTH = (3.95, 3.75), 2.6
PROBE_X = 7.25
# Ends of a BaseUnit, Siemens file. The block of the terminals ends 19.2 off the back, and its lower corners are set back. SLIDE is
# the section (y, z) of the part at the upper end that clips on the rail. It has a notch, 2 mm deeper in photo 1 than in the file.
BLOCK_END, BLOCK_CORNER = BACK - 19.2, (0.65, 2.1)
SLIDE = ((56.5, 104.0), (56.5, 115.7), (65.0, 117.0), (66.1, 116.7), (68.6, 111.0), (69.0, 104.0))
SLIDE_NOTCH, NOTCHED_SLIDE = (5.9, 9.1), (*SLIDE[:2], (63.8, 116.8), (64.0, 104.0))
_base_units: dict[bool, bpy.types.Mesh] = {}


def _terminal_block(station: bpy.types.Object, face: str, ground: str, side: str) -> bpy.types.Object:
    """The block with its 18 wire entries, which narrow towards the clamp and are as dark as their ground: little light comes into
    them. side is the colour of the lower end, which is matt."""
    (left, low), (right, high), (inset, step) = (0.12, 0.0), (MODULE_WIDTH - 0.12, 44.0), BLOCK_CORNER
    block = [(left, step), (left + inset, step), (left + inset, low), (right - inset, low), (right - inset, step), (right, step), (right, high), (left, high)]
    built = bmesh.new()

    def loop(points: Sequence[tuple[float, float]], y: float) -> list[bmesh.types.BMVert]:
        return [built.verts.new((x, y, z)) for x, z in points]

    def wall(front: list[bmesh.types.BMVert], back: list[bmesh.types.BMVert]) -> None:
        for (a, b), (c, d) in zip(zip(front, front[1:] + front[:1]), zip(back, back[1:] + back[:1])):
            built.faces.new((a, b, d, c))

    outline = loop(block, TERMINAL_FACE)
    wall(outline, loop(block, BLOCK_END))
    sides = built.faces[:]
    edges = [built.edges.get(pair) for pair in zip(outline, outline[1:] + outline[:1])]
    for row in range(9):
        for column in range(2):
            entry = _terminal(0, row, column)
            at = entry.x - CPU_WIDTH, entry.z
            rings = [
                loop(kit.rounded_rectangle(*([middle + sign * scale * size / 2 for middle, size in zip(at, ENTRY_SIZE)] for sign in (-1.0, 1.0)), 1.7 * scale, steps=2), TERMINAL_FACE + depth)
                for scale, depth in ((1.0, 0.0), (0.8, ENTRY_DEPTH))
            ]
            wall(*rings)
            edges += [built.edges.get(pair) for pair in zip(rings[0], rings[0][1:] + rings[0][:1])]
            built.faces.new(rings[1])
    entries = built.faces[len(sides):]
    bmesh.ops.triangle_fill(built, edges=edges, use_beauty=True, use_dissolve=False)
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    for made in entries:
        made.material_index = 1
    for made in sides:
        made.material_index = 2
    return kit.add("terminals", station, kit.from_bmesh("terminals", built), (face, ground, side))


def _base_unit(tag: str, station: bpy.types.Object, left: float, light: bool) -> None:
    """Drawn to the measures of the Siemens file: that has 18 000 visible triangles, and fewer ruin the terminals. All
    units of a colour share one mesh."""
    if light not in _base_units:
        low, high = 0.1, MODULE_WIDTH - 0.1
        face, ground, side = ("terminal", "terminal_hole", "terminal_side") if light else ("plc_anthracite", "plc_hole", "plc_anthracite")
        heights = [ENTRY_TOP - ENTRY_PITCH * row for row in range(9)]

        def levers(rows: Sequence[int], columns: Sequence[float], colour: str) -> bpy.types.Object:
            return kit.boxes("levers", station, [((x - 0.95, TERMINAL_FACE - 0.5, heights[row] - 1.6), (x + 0.95, TERMINAL_FACE + 0.1, heights[row] + 1.6)) for x in columns for row in rows], colour)

        def on_face(z: float) -> float:
            return TERMINAL_FACE - 0.05

        def on_levers(z: float) -> float:
            return TERMINAL_FACE - 0.55

        def lower_end(name: str, z: float, fields: Sequence[Sequence[tuple[float, float]]], colour: str) -> bpy.types.Object:
            return _quads(name, station, [[(x, y, z) for x, y in field] for field in fields], colour)

        # The lower end shows between the bundles in photo 2: the wall of the block with the outline of a clip, and below it, on light
        # units too, a dark plate and feet that stand apart, each with a window.
        clip = [((x0, y0, -0.12), (x1, y1, 0.2)) for x0, y0, x1, y1 in ((7.5, 45.2, 9.3, 48.4), (6.2, 48.4, 10.8, 49.2), (6.2, 48.4, 6.7, BLOCK_END), (8.3, 51.5, 8.7, BLOCK_END), (10.3, 48.4, 10.8, BLOCK_END))]
        fields = [[(low, BLOCK_END), (low, 59.5), (3.3, 59.5), (4.9, BLOCK_END)], [(10.4, BLOCK_END), (12.0, 59.5), (high, 59.5), (high, BLOCK_END)]]
        grooves = [[(4.9, BLOCK_END), (3.3, 59.5), (3.9, 60.0), (5.5, BLOCK_END)], [(9.8, BLOCK_END), (11.4, 60.0), (12.0, 59.5), (10.4, BLOCK_END)], [(low, 59.5), (low, 60.0), (3.9, 60.0), (3.3, 59.5)], [(12.0, 59.5), (11.4, 60.0), (high, 60.0), (high, 59.5)]]
        pieces = [
            _terminal_block(station, face, ground, side),
            # The last box reaches into the module: only there is a unit 35 deep.
            kit.boxes("body", station, [((low, 58.3, 26.0), (high, 65.2, 113.5)), ((low, BLOCK_END, 0.0), (high, 64.0, 40.0)), ((low, BACK - 35.0, 110.0), (high, 60.0, 113.5))], "plc_anthracite"),
            # Light units have it in a light blue grey, dark ones do not (photo 1 and the Siemens files).
            *(_sweep("slide", station, [[(x, y, z) for y, z in section] for x in ends], "plc_slide" if light else "plc_anthracite") for ends, section in (((low, SLIDE_NOTCH[0]), SLIDE), (SLIDE_NOTCH, NOTCHED_SLIDE), ((SLIDE_NOTCH[1], high), SLIDE))),
            kit.prism("foot", station, [(0.7, 64.0), (14.3, 64.0), (12.3, BACK), (2.7, BACK)], 0.0, 34.0, "plc_panel"),
            # The coding tongue under the module: photo 2 shows an edge of 5 px.
            kit.box("tongue", station, (2.4, TERMINAL_FACE - 0.9, 43.3), (13.0, 50.0, 45.4), face),
            kit.boxes("clip", station, clip, "plc_dark"),
            lower_end("plate", -0.03, [[(low, BLOCK_END), (low, 64.0), (high, 64.0), (high, BLOCK_END)]], "plc_blue_grey"),
            lower_end("fields", -0.06, fields, "plc_panel"),
            lower_end("openings", -0.06, [*grooves, [(6.3, 61.3), (6.3, 62.1), (10.5, 62.1), (10.5, 61.3)], [(6.2, 64.7), (6.7, 69.2), (10.1, 69.2), (10.6, 64.7)]], "plc_hole"),
            _tiles("probe_holes", station, [(PROBE_X - 0.45, z - 0.45, PROBE_X + 0.45, z + 0.45) for z in (height - ENTRY_PITCH / 2 for height in heights)], on_face, "plc_hole"),
            levers(range(4), LEVER_X, "plc_lever"),
            levers(range(4, 8), LEVER_X, "terminal" if light else "plc_print"),
            *(kit.box("supply_lever", station, (x - 0.6, TERMINAL_FACE - 0.4, heights[8] - 1.3), (x + 0.6, TERMINAL_FACE + 0.1, heights[8] + 1.3), colour) for x, colour in zip(LEVER_X, ("plc_wire_red", "plc_dark"))),
            _tiles("lever_slots", station, [(x - 0.45, z - 1.2, x + 0.45, z + 0.2) for x in LEVER_X for z in heights[:4]], on_levers, "plc_dark"),
        ]
        first = _merge("base_unit", station, pieces)
        _base_units[light] = first.data
        bpy.data.objects.remove(first)
    unit = bpy.data.objects.new(f"base_unit_{tag}", _base_units[light])
    bpy.context.scene.collection.objects.link(unit)
    unit.parent = station
    unit.location.x = left * MM


def _module_print(station: bpy.types.Object, index: int) -> list[bpy.types.Object]:
    """Lettering, codes and lamps of a front: places from the print of the Siemens files, the rest from photo 2 and from a sharp
    video still of the same modules (youtube XkQF14c--Xs, 1:05)."""
    kind, channels, grade, patch, _, article = MODULES[index]
    left, base = CPU_WIDTH + index * MODULE_WIDTH, MODULE_BOTTOM
    front = _on([(height, depth - (0.28 if kind == "AI" and depth > 1.0 else 0.0)) for height, depth in MODULE_FRONT], base)

    def text(body: str, x: float, height: float, size: float, align: str = "LEFT", width: float | None = None, turn_deg: float = 0.0) -> bpy.types.Object:
        return _print(station, body, (left + x, front(base + height), base + height), size, (90.0, turn_deg, 0.0), align, "plc_print", width or 0.64 * size * max(map(len, body.split("\n"))))

    def tiles(name: str, spots: Sequence[tuple[float, float, float, float]], colour: str) -> bpy.types.Object:
        return _tiles(name, station, [(left + x0, base + z0, left + x1, base + z1) for x0, z0, x1, z1 in spots], front, colour)

    count = int(channels.split("x")[0])
    lamp_rows = 1 if kind == "AI" else {"HS": 2 if kind == "DQ" else 4}.get(grade, 8)
    lamps = [(x, 24.55 - 1.957 * row, x + 0.95, 25.4 - 1.957 * row) for row in range(lamp_rows) for x in (1.0, 5.0)]
    pieces = [
        text(kind, 1.0, 67.7, 1.5),
        text(grade, 14.1, 67.7, 1.5, "RIGHT"),
        text(channels, 1.0, 65.3, 1.5, width=0.92 * len(channels)),
        text("DIAG", 1.0, 60.6, 1.4),
        text("PWR", 2.6, 8.75, 1.35),
        text(article, 1.0, 5.2, 1.4, width=12.2),
        *(text(body, 14.1, height, 1.3, "RIGHT") for body, height in (("CC00", 15.3), ("BU: A0", 13.3), ("V7.0.1", 11.2), ("FS:01", 9.1))),
        # The rows of the lamps are as far apart as the lines of a text of this size.
        *(text("\n".join(f".{row}" for row in range(lamp_rows)), x, 24.95 - 1.957 * (lamp_rows - 1) / 2, 1.4) for x in (2.3, 6.4)),
        tiles("line", [(0.3, 63.55, 14.7, 63.85)], "plc_print"),
        tiles("lamps", lamps, "plc_lamp"),
        tiles("lit_lamps", [(1.0, 62.3, 2.1, 63.4), (1.0, 8.2, 2.1, 9.3)], "plc_led_on"),
        tiles("patch", [(9.6, 20.4, 14.25, 25.0)], patch),
        # The dark gap on the left of the paper strip, and the edge of the strip on the right.
        tiles("strip_gap", [(1.65, 31.0, 2.45, 56.0), (1.05, 26.6, 1.85, 31.0)], "plc_hole"),
        tiles("strip_edge", [(13.1, 28.0, 13.3, 57.0)], "plc_print"),
        _code(station, (left + 2.5, base + 46.2), (left + 12.4, base + 56.6), front, seed=100 + index),
    ]
    if grade == "HS":
        pieces.append(tiles("mode_lamps", [(1.0, 10.1, 2.1, 11.2), (5.0, 10.1, 6.1, 11.2)], "plc_lamp"))
        pieces += [text(body, x, 10.65, 1.3) for body, x in (("PWM" if kind == "DQ" else "CNT", 2.4), ("OVS", 6.4))]
    if count == 16:
        pieces.append(tiles("lamp_bracket", [(8.0, 10.3, 8.15, 25.5)], "plc_print"))
        pieces += [text(body, 9.0, height, 1.4, "CENTER", turn_deg=-90.0) for body, height in ((f"{kind}a", 22.0), (f"{kind}b", 14.0))]

    # Wiring print on the strip: terminals outside, channels inside a frame of two halves.
    for half, middle in enumerate((43.2, 35.0)):
        first = 8 * half + 1
        pieces += [text("\n".join(str(first + start + 2 * row) for row in range(4)), x, middle, 1.2, align) for start, x, align in ((0, 3.5, "RIGHT"), (1, 11.3, "LEFT"))]
        rows = min(4, max(0, math.ceil((count - 8 * half) / 2)))
        if rows:
            pieces += [text("\n".join(f".{2 * row + start}" for row in range(rows)), x, middle + 0.85 * (4 - rows), 1.2) for start, x in ((0, 4.9), (1, 8.4))]
        pieces.append(text(f"{kind}{'ab'[half]}" if rows else "24VDC", 7.4, middle, 1.5, "CENTER", turn_deg=-90.0))
    frame = [(4.1, 31.0, 4.25, 47.3), (10.3, 31.0, 10.45, 47.3), (3.6, 30.85, 11.6, 31.05)]
    frame += [(x0, height, x1, height + 0.15) for height in (47.2, 39.1) for x0, x1 in ((4.1, 5.4), (9.1, 10.45))]
    pieces += [
        tiles("wiring_frame", frame, "plc_print"),
        text("L+", 1.9, 29.4, 1.4),
        text("24VDC", 7.4, 29.4, 1.4, "CENTER"),
        text("M", 12.9, 29.4, 1.4, "RIGHT", width=1.4),
        text("MAX. 10A", 7.4, 27.6, 1.4, "CENTER"),
    ]
    return pieces


# On both sides of its lock the end wall of a module is hollow: (distance behind the fronts, height), cut by rays, the same at both
# ends. Photo 2 shows an open slot in two pieces along the outer edge of each side, and edges of ribs.
LOCK_HOLLOW = ((23.6, 2.2), (25.0, 2.6), (26.0, 2.9), (28.0, 3.2), (30.0, 3.4), (33.0, 3.3), (36.0, 2.7), (38.0, 2.0), (40.0, 1.9))
LOCK_SLOTS = ((1.0, 2.1, 24.6, 31.0), (1.0, 2.1, 32.0, 38.4), (12.9, 14.0, 24.6, 31.0), (12.9, 14.0, 32.0, 38.4), *((x, x + 0.18, 24.6, 38.4) for x in (2.8, 4.2, 10.7, 12.2)))


def _lock(station: bpy.types.Object, left: float, base: float) -> bpy.types.Object:
    """The dark openings round the lock at both ends of a module."""
    quads = []
    for x0, x1, start, end in LOCK_SLOTS:
        stops = [start, *(y for y, _ in LOCK_HOLLOW if start < y < end), end]
        for y0, y1 in itertools.pairwise(stops):
            h0, h1 = (_along(LOCK_HOLLOW, y) - 0.06 for y in (y0, y1))
            for z0, z1 in ((base + h0, base + h1), (base + MODULE_TALL - h0, base + MODULE_TALL - h1)):
                quads.append([(left + x0, y0, z0), (left + x1, y0, z0), (left + x1, y1, z1), (left + x0, y1, z1)])
    lower, upper = base + 3.45, base + MODULE_TALL - 3.6
    level = [(x0, y0, x1, y1, height) for x0, y0, x1, y1 in ((5.0, 24.8, 5.9, 38.0), (9.5, 24.8, 10.1, 38.0), (6.9, 28.5, 8.5, 39.0)) for height in (lower, upper)]
    level += [(x0, 39.2, x1, 40.0, height) for x0, x1 in ((1.1, 4.7), (10.6, 14.2)) for height in (base + 1.84, upper)]
    # Photo 1 shows ribs behind the lock at the upper end.
    level += [(x0, 42.0, x1, 53.0, upper) for x0, x1 in ((2.0, 3.8), (5.4, 6.8), (8.4, 9.8), (11.4, 13.0))]
    quads += [[(left + x, y, height) for x, y in _rectangle((x0, y0), (x1, y1))] for x0, y0, x1, y1, height in level]
    return _quads("lock", station, quads, "plc_hole")


def _module(station: bpy.types.Object, index: int) -> None:
    kind, channels, grade, _, light, article = MODULES[index]
    left, base = CPU_WIDTH + index * MODULE_WIDTH, MODULE_BOTTOM
    tag = f"{index + 2:02d}_{kind}_{channels.split('/')[0]}_{grade}"
    _base_unit(tag, station, left, light)
    # The last module shows its side above the server module.
    beside = (-MODULE_WIDTH, MODULE_WIDTH) if index + 1 < len(MODULES) else (-MODULE_WIDTH,)
    _vendor_part(f"module_{tag}_housing", station, article, left, MODULE_BACK, base, beside)

    # The joint to the neighbour on the left, which the rounded edges of the real housings open (photo 2): from the end of the
    # lower wall round the front to the end of the upper wall.
    joint = [(y, height) for y, height in reversed(MODULE_WALL)] + [(depth, height) for height, depth in MODULE_FRONT if not 26.45 < height < 57.55] + [(y, MODULE_TALL - height) for y, height in MODULE_WALL]
    around = [(0.0, *Vector((y - MODULE_BACK / 2, height - MODULE_TALL / 2)).normalized()) for y, height in joint]
    edge = [(y + 0.05 * out_y, base + height + 0.05 * out_z) for (y, height), (_, out_y, out_z) in zip(joint, around)]
    pieces = [
        *_module_print(station, index),
        _quads("joint", station, [((left - 0.17, y0, z0), (left + 0.17, y0, z0), (left + 0.17, y1, z1), (left - 0.17, y1, z1)) for (y0, z0), (y1, z1) in itertools.pairwise(edge)], "plc_hole"),
        _lock(station, left, base),
    ]
    _merge(f"module_{tag}", station, pieces)


def _rail(station: bpy.types.Object) -> None:
    """Mounting rail TH 35-15, as long as the lid (its open end in photo 2 lies over the front edge of the lid)."""
    half, wall, sheet = RAIL_WIDTH / 2, 13.5, RAIL_SHEET
    front, back = RAIL_FACE, RAIL_FACE + RAIL_DEPTH
    side = [(half, front), (half, front + sheet), (wall, front + sheet), (wall, back), (-wall, back), (-wall, front + sheet), (-half, front + sheet), (-half, front)]
    side += [(-wall + sheet, front), (-wall + sheet, back - sheet), (wall - sheet, back - sheet), (wall - sheet, front)]
    start, end = (TO_STATION @ Vector((0.0, y, 0.0)) for y in (layout.CARRIER_LID_Y[1] - 4.0, layout.CARRIER_LID_Y[0]))
    pieces = [_sweep("rail", station, [[(x, y, RAIL_MIDDLE + z) for z, y in side] for x in (start.x, end.x)], "rail_zinc")]
    pieces.append(_screw("rail_screw", station, (end.x - 7.0, back - sheet, RAIL_MIDDLE), (0.0, -1.0, 0.0), radius=4.5))
    _merge("mounting_rail", station, pieces)


# --- Wires -------------------------------------------------------------------------------------------------------


def _smooth(line: np.ndarray, rounds: int = 8) -> np.ndarray:
    """A wire is too stiff to follow every step of what lies under it."""
    for _ in range(rounds):
        line = np.convolve(np.concatenate((line[:1], line, line[-1:])), (0.25, 0.5, 0.25), "valid")
    return line


def _settled(points: Sequence[Sequence[float]]) -> list[Vector]:
    """A path as a stiff wire takes it: without bends tighter than some 4 mm. Straight pieces keep few points, bends one for
    every 9 degrees."""
    given = np.array([tuple(point) for point in points])
    where = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(given, axis=0), axis=1))))
    even = np.linspace(0.0, where[-1], int(where[-1]) + 1)
    path = [Vector(point) for point in zip(*(_smooth(np.interp(even, where, given[:, axis]), rounds=14) for axis in range(3)))]
    kept, heading = [path[0]], path[1] - path[0]
    for here, after in itertools.pairwise(path[1:]):
        if (after - here).angle(heading) > math.radians(9.0) or (here - kept[-1]).length > 14.0:
            kept.append(here)
            heading = after - here
    return [*kept, path[-1]]


def _wire(name: str, station: bpy.types.Object, points: Sequence[Sequence[float]], radius: float, colour: str) -> bpy.types.Object:
    return kit.tube(name, station, _settled(points), radius, colour, sides=6, step=1000.0)


def _bundle(station: bpy.types.Object, modules: Sequence[int]) -> list[bpy.types.Object]:
    """The wires of some modules. Where a wire runs along the rail is traced (WIRES). How far it stands off the housing follows
    from the pile: laid in the order of the photo, each rests on those that it crosses."""
    last = len(WIRE_COURSE) - 1
    places = np.linspace(0.0, last, 10 * last + 1)

    def course(side: int) -> np.ndarray:
        """(z, y) at the places."""
        path, where = curves.uniform([(*stop[side], 0.0) for stop in WIRE_COURSE], 1.0)
        return np.array([np.interp(places, where, [point[axis] for point in path]) for axis in range(2)])

    inner, outer = course(0), course(1)
    wires = [(order, _terminal(index, row, column), row, row in COVERED_ROWS or row == 8 and len(traced) == 9, moved) for index, column, traced in WIRES if index in modules for row, order, moved in traced]
    laid: list[tuple[Vector, int, bool, np.ndarray, np.ndarray, np.ndarray, float]] = []
    for _, terminal, row, covered, moved in sorted(wires, key=lambda wire: wire[0]):
        # A wire reaches the course 6 mm below its terminal.
        start = float(np.interp(6.0 - terminal.z, -inner[0], places))
        knots = [(start - 0.3, 0.0, 0.0), *((stop, shift / 10.0, 0.0) for stop, shift in enumerate(moved, start=last + 1 - len(moved)) if stop > start - 0.1)]
        line, _ = curves.uniform(knots, 0.1)
        along = terminal.x + np.interp(places, [point.x for point in line], [point.y for point in line])
        reached = places >= start
        height = np.zeros_like(places)
        for *_, there, other, below, _ in laid:
            aside = np.abs(along - other)
            touches = there & (aside < 2 * WIRE_RADIUS)
            height[touches] = np.maximum(height[touches], below[touches] + np.sqrt((2 * WIRE_RADIUS) ** 2 - aside[touches] ** 2))
        if covered:
            height[reached] *= 1.0 - np.exp(-2.0 * (places[reached] - start))
        height[reached] = _smooth(height[reached])
        laid.append((terminal, row, covered, reached, along, height, abs(moved[0]) / 10.0))

    # The pile fills the room between the two lines of the side view.
    top = np.maximum(np.max([height * reached for *_, reached, _, height, _ in laid], axis=0), 3.0)
    drawn = []
    for terminal, row, covered, reached, along, height, sideways in laid:
        z, y = inner + height / top * (outer - inner)
        # Behind its terminal a wire stands off in a loop, the wider the further it goes to the side.
        loop = 0.6 if covered else 1.5 + min(2.5, 0.25 * sideways)
        y = y - loop * np.exp(-1.6 * np.maximum(0.0, places - places[reached][0]))
        path = list(zip(along[reached], y[reached], z[reached]))
        # Out of the terminal in a quarter of an ellipse, already on its way along the rail.
        out = []
        for turn in (math.radians(15.0 * step) for step in range(6)):
            ahead, down = math.sin(turn), 1.0 - math.cos(turn)
            out.append([at + share * (to - at) for at, to, share in zip(terminal, path[0], (down, ahead, down))])
        points = [terminal + Vector((0.0, 4.0, 0.0)), *out, *path, (path[-1][0], path[-1][1] + 9.0, path[-1][2])]
        drawn.append(_wire("wire", station, points, WIRE_RADIUS, ROW_COLOURS[row]))
    return drawn


def _wires(station: bpy.types.Object) -> None:
    """Single wires from the push-in terminals over the lower end of the BaseUnits into the slots of the lid."""
    for number, modules in enumerate(BUNDLES, start=1):
        _merge(f"wires_bundle_{number}", station, _bundle(station, modules))
    # Supply of the CPU: two red and two blue wires loop out of the plug under the patch cables, twist once and go into the notch of
    # the small slot. Traced in photo 2; the depths are estimates, in front of the housing by a wire or more.
    supply = [
        ("plc_wire_red", ((9.7, 47.0, 27.5), (9.7, 41.0, 29.0), (11.9, 37.0, 29.0), (15.0, 36.2, 28.8), (20.5, 38.1, 25.8), (23.6, 38.6, 21.1), (30.5, 40.2, 7.7), (35.2, 41.0, 1.1), (40.0, 43.4, -4.8), (44.0, 47.1, -7.5), (47.3, 53.5, -8.3), (52.0, 66.0, -10.7), (58.0, 82.0, -12.6), (58.6, 92.0, -12.6))),
        ("plc_wire_blue", ((13.3, 47.0, 27.5), (13.3, 41.0, 29.0), (15.8, 36.1, 30.5), (18.9, 34.7, 31.5), (21.7, 36.6, 28.7), (23.9, 38.6, 21.1), (30.8, 40.9, 2.2), (34.7, 42.0, -3.6), (38.8, 45.0, -6.9), (42.6, 49.7, -8.2), (48.5, 62.1, -10.0), (57.0, 82.0, -13.5), (57.2, 92.0, -13.5))),
        ("plc_wire_red", ((9.8, 47.0, 30.0), (9.8, 41.0, 31.0), (13.2, 36.2, 29.6), (16.2, 36.2, 29.1), (19.7, 38.0, 26.6), (23.9, 38.8, 19.1), (29.1, 40.1, 8.5), (33.7, 40.9, 2.2), (38.5, 42.4, -4.0), (41.7, 45.8, -7.1), (45.9, 57.9, -9.2), (50.4, 70.1, -11.7), (56.0, 82.0, -12.8), (56.2, 92.0, -12.8))),
        ("plc_wire_blue", ((14.2, 47.0, 27.5), (14.2, 41.0, 28.5), (17.5, 36.0, 29.4), (20.5, 38.2, 25.0), (22.8, 39.1, 16.4), (25.3, 40.2, 7.6), (27.7, 40.8, 2.8), (31.3, 41.6, -1.8), (35.8, 43.7, -5.3), (40.6, 47.7, -7.8), (47.4, 59.1, -9.5), (52.4, 70.7, -11.6), (56.9, 82.0, -11.6), (57.0, 92.0, -11.6))),
    ]
    _merge("wires_cpu_supply", station, [_wire("supply_wire", station, points, SUPPLY_RADIUS, colour) for colour, points in supply])


# --- Carrier -----------------------------------------------------------------------------------------------------


def _lid_outline() -> list[tuple[float, float]]:
    """Outline of the lid, counter-clockwise. The wire slots open through their notches into the cut-out of the outer
    edge, so they are part of the outline. Their ends are round (photo 2)."""
    (x0, x1), (y0, y1) = layout.CARRIER_LID_X, layout.CARRIER_LID_Y
    outer, inner = SLOT_X
    middle, round_ = (outer + inner) / 2, (inner - outer) / 2
    turns = [math.radians(30.0 * step) for step in range(1, 6)]
    outline = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, CUT_Y[1]), (CUT_BACK_X, CUT_Y[1])]
    for (low, high), notch in SLOTS:
        # The first notch lies at the end of its slot, the others in the middle of theirs.
        sides = min(notch + SLOT_NOTCH / 2, high), max(notch - SLOT_NOTCH / 2, low)
        far = [(outer, high - round_), *((middle - round_ * math.cos(turn), high - round_ + round_ * math.sin(turn)) for turn in turns), (inner, high - round_)]
        near = [(inner, low + round_), *((middle + round_ * math.cos(turn), low + round_ - round_ * math.sin(turn)) for turn in turns), (outer, low + round_)]
        if sides[1] == low:
            near = [(inner, low)]
        outline += [(CUT_BACK_X, sides[0]), (outer, sides[0]), *far, *near, *(() if sides[1] == low else ((outer, sides[1]),)), (CUT_BACK_X, sides[1])]
    return [*outline, (CUT_BACK_X, CUT_Y[0]), (x0, CUT_Y[0])]


def _dust(carrier: bpy.types.Object) -> None:
    """Dust on the lid, where the station does not hide it."""
    (x0, x1), (y0, y1), outline = layout.CARRIER_LID_X, layout.CARRIER_LID_Y, _lid_outline()
    low, high = (STATION @ Vector((along, 0.0, up)) for along, up in ((STATION_LENGTH, 0.0), (0.0, HEIGHT)))
    # The same dust in every build.
    chance = random.Random(560841)
    built = bmesh.new()
    for _ in range(round(DUST_PER_CM2 * (x1 - x0) * (y1 - y0) / 100.0)):
        middle = Vector((chance.uniform(x0 + 1.0, x1 - 1.0), chance.uniform(y0 + 1.0, y1 - 1.0), LID_TOP + 0.03))
        speck, turn = chance.random() < SPECK_SHARE, chance.uniform(0.0, math.pi)
        length, width = (chance.uniform(*SPECK_SIZE), chance.uniform(*SPECK_SIZE)) if speck else (chance.uniform(*DUST_LENGTH), chance.uniform(*DUST_WIDTH))
        if low.x + 3.0 < middle.x < high.x - 3.0 and low.y < middle.y < high.y:
            continue
        # The cut-out and the slots for the wires are part of the outline: a line from here to the right crosses it an odd number of times.
        beside = [x2 + (middle.y - y2) / (y3 - y2) * (x3 - x2) for (x2, y2), (x3, y3) in zip(outline, outline[1:] + outline[:1]) if (y2 > middle.y) != (y3 > middle.y)]
        if sum(x > middle.x for x in beside) % 2 == 0:
            continue
        along, across = (Vector((math.cos(angle), math.sin(angle), 0.0)) * size / 2 for angle, size in ((turn, length), (turn + math.pi / 2, width)))
        built.faces.new([built.verts.new(middle + corner) for corner in (-along - across, along - across, along + across, across - along)]).material_index = int(speck)
    kit.add("lid_dust", carrier, kit.from_bmesh("lid_dust", built), ("case_dust", "case_speck"))


def _carrier(plc: bpy.types.Object) -> None:
    carrier = kit.group("carrier", plc, FROM_PHOTOS + "; holds the PLC connection board (occupancy plans p20)")
    (x0, x1), (y0, y1) = layout.CARRIER_LID_X, layout.CARRIER_LID_Y
    floor = layout.CONTROL_PLATE_TOP
    outer = x0 + OVERHANG
    ledge, sawn = LID_TOP - STRIP_DROP, 0.4
    # The outer wall is one sheet from the plate up into the cut-out of the lid: no joint shows on it (photo 2).
    low, high = (CUT_Y[0] + 0.4, floor), (CUT_Y[1] - 0.4, ledge - sawn)
    sheet = [(y0 + OVERHANG, floor), (y1 - OVERHANG, floor), (y1 - OVERHANG, LID_BOTTOM), (high[0], LID_BOTTOM), high, (low[0], ledge - sawn), (low[0], LID_BOTTOM), (y0 + OVERHANG, LID_BOTTOM)]
    built = bmesh.new()
    built.faces.new([built.verts.new((outer, y, z)) for y, z in reversed(sheet)])
    kit.add("wall_outside", carrier, kit.from_bmesh("wall_outside", built), "plc_box")
    kit.boxes("walls", carrier, [((outer + 0.05, y0 + OVERHANG, floor), (x1 - OVERHANG, y1 - OVERHANG, LID_BOTTOM)), ((outer + 0.05, low[0], LID_BOTTOM), (CUT_BACK_X - 0.4, high[0], ledge - sawn))], "plc_box")
    _plate("lid", carrier, _lid_outline(), (), LID_BOTTOM, LID_TOP)
    _dust(carrier)
    # The sawn upper end of the wall, in two pieces that meet at STRIP_JOINT (photo 2).
    ends = (CUT_Y[0] + 0.4, STRIP_JOINT, CUT_Y[1] - 0.4)
    kit.boxes("strip", carrier, [((outer, low + 0.1, ledge - sawn), (CUT_BACK_X - 0.4, high - 0.1, ledge)) for low, high in itertools.pairwise(ends)], "plc_strip")
    screws = [_screw("lid_screw", carrier, (x, y, LID_TOP)) for x, y in LID_SCREWS]
    screws += [_screw("wall_screw", carrier, (outer, y, z), (-1.0, 0.0, 0.0), radius=3.0, around=0.9) for y, z in WALL_SCREWS]
    _merge("carrier_screws", carrier, screws)


def _handle(plc: bpy.types.Object) -> None:
    (x0, x1), (y0, y1), foot = HANDLE_X, HANDLE_Y, layout.CONTROL_PLATE_TOP
    # Section as (x, distance inwards from the outside of the bow): two rims with round shoulders, the groove between them, a fine line
    # low on the side and a bevel under it (photo 2).
    rim, groove = 4.0, 6.5
    half = [(x1 - rim, groove), (x1 - rim, 0.35), (x1 - rim + 0.4, 0.0), (x1 - 1.9, 0.0), (x1 - 0.9, 0.35), (x1 - 0.25, 1.0), (x1, 2.0), (x1, HANDLE_BAR - 3.4), (x1 - 0.5, HANDLE_BAR - 3.2), (x1 - 0.5, HANDLE_BAR - 2.8), (x1 - 0.1, HANDLE_BAR - 2.6), (x1 - 1.3, HANDLE_BAR - 0.6), (x1 - 3.0, HANDLE_BAR)]
    section = [*half, *((x0 + x1 - x, inwards) for x, inwards in reversed(half))]
    # Path as (middle of the bend or foot, direction outwards).
    path = [((y0, foot), 180.0)]
    for middle_y, start in ((y0 + HANDLE_CORNER, 180.0), (y1 - HANDLE_CORNER, 90.0)):
        path += [((middle_y, HANDLE_TOP - HANDLE_CORNER), start - 11.25 * step) for step in range(9)]
    path.append(((y1, foot), 0.0))
    rings = []
    for (y, z), angle in path:
        out_y, out_z = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        radius = 0.0 if z == foot else HANDLE_CORNER
        rings.append([(x, y + (radius - inwards) * out_y, z + (radius - inwards) * out_z) for x, inwards in section])
    # The flat tops of the rims and the bevels are lighter in photo 2: sides 2 and 10 of the section and their mirror images.
    pieces = [_sweep("bow", plc, rings, "plc_handle", crests=(2, 10, len(section) - 4, len(section) - 12))]
    middle = (x0 + x1) / 2
    for y in (y0 + 3.4, y1 - 3.4):
        pieces.append(kit.box("handle_foot", plc, (x0, y - 3.4, foot), (x1, y + 3.4, foot + 5.0), "plc_handle"))
        pieces.append(_screw("handle_screw", plc, (middle, y, foot + 5.0), radius=2.8))
    _merge("handle", plc, pieces)


# --- Cover of the connection board -------------------------------------------------------------------------------


def _button(cover: bpy.types.Object, x: float, y: float) -> list[bpy.types.Object]:
    """A fuse that looks like a push button: dark base, tin cover, beige button (photo 2)."""
    z = BOARD_TOP
    return [
        kit.box("fuse_base", cover, (x - 3.1, y - 3.1, z), (x + 3.1, y + 3.1, z + 2.6), "fuse_base"),
        kit.box("fuse_cover", cover, (x - 3.0, y - 3.0, z + 2.6), (x + 3.0, y + 3.0, z + 3.1), "fuse_cover", bevel=0.25),
        kit.cylinder("fuse_button", cover, (x, y, z + 3.1), (x, y, z + 4.4), 1.75, "fuse_button", segments=14, end_radius=1.6),
        kit.cylinder("fuse_button_top", cover, (x, y, z + 4.4), (x, y, z + 4.8), 1.6, "fuse_button", segments=14, end_radius=0.9),
    ]


def _lit_leds(cover: bpy.types.Object) -> list[bpy.types.Object]:
    """The six LEDs, burnt out to white in photos 1 and 2, and their light on the board and on the wall of the window: patches that shine
    by themselves, from the middle outwards in four steps. The wall is green all along between the spots."""
    leds, wall = [(x, FUSE_LED_Y) for x, _ in FUSES], FUSE_WINDOW[1][1] - 0.05
    pieces = [kit.box("fuse_led", cover, (x - 1.8, y - 1.2, BOARD_TOP + 0.1), (x + 1.8, y + 1.2, BOARD_TOP + 1.9), "led_core", bevel=0.85) for x, y in leds]
    glows = ("led_glow_1", "led_glow_2", "led_glow_3", "led_glow_4")

    def patch(at: Callable[[float, float], tuple[float, float, float]], sizes: Sequence[tuple[float, float]], colours: Sequence[str]) -> bpy.types.Object:
        """Ellipses inside each other; at(across, up) is a place on the lit surface."""
        built, turns = bmesh.new(), [math.tau * step / 20 for step in range(20)]
        rings = [[built.verts.new(at(half * math.cos(turn), tall * math.sin(turn))) for turn in turns] for half, tall in sizes]
        built.faces.new(rings[0])
        for index, (inner, outer) in enumerate(itertools.pairwise(rings), 1):
            for side in range(len(turns)):
                built.faces.new((inner[side - 1], outer[side - 1], outer[side], inner[side])).material_index = index
        return kit.add("led_glow", cover, kit.from_bmesh("led_glow", built), tuple(colours))

    (left, _), (right, _) = FUSE_WINDOW
    pieces.append(_quads("wall_glow", cover, [((left + 0.3, wall, BOARD_TOP), (right - 1.0, wall, BOARD_TOP), (right - 1.0, wall, COVER_TOP - 1.2), (left + 0.3, wall, COVER_TOP - 1.2))], "led_glow_4"))
    for x, y in leds:
        pieces.append(patch(lambda across, up, x=x: (x + across, wall - 0.05, BOARD_TOP + 4.2 + up), ((0.9, 1.2), (1.7, 1.9), (2.5, 2.6), (3.6, 3.2)), glows))
        pieces.append(patch(lambda across, up, x=x, y=y: (x - across, y + up, BOARD_TOP + 0.06), ((2.6, 1.9), (3.7, 2.8)), ("board_glow_near", "board_glow_far")))
    # The end wall beside the first LED catches its light too.
    end = right - 0.05
    pieces.append(patch(lambda across, up: (end, 293.2 - across, BOARD_TOP + 4.4 + up), ((1.2, 1.2), (2.2, 1.9), (3.2, 2.6), (4.2, 3.2)), glows))
    return pieces


def _connection_board(plc: bpy.types.Object) -> None:
    cover = kit.group("connection_board", plc, FROM_PHOTOS + "; board layout from occupancy plans p20")
    (x0, x1), (y0, y1) = layout.COVER_X, layout.COVER_Y
    floor = layout.CONTROL_PLATE_TOP
    header_y0, header_y1 = layout.RIBBON_SLOT_Y
    outline = [(x0, y0), (x1, y0), (x1, y1), (POWER_X[1], y1), (POWER_X[1], POWER_NOTCH_Y), (POWER_X[0], POWER_NOTCH_Y), (POWER_X[0], y1), (x0, y1)]
    openings = [_rectangle((x - 5.2, header_y0 - 0.8), (x + 5.2, header_y1 + 0.8)) for x, _, _ in layout.RIBBON_SLOT.values()]
    windows = [kit.rounded_rectangle(*window, WINDOW_CORNER, steps=3) for window in (FUSE_WINDOW, SIGNAL_WINDOW)]
    _plate("cover", cover, outline, [*windows, *openings], floor, COVER_TOP)

    seen = ((x0 + 25.0, header_y0 - 1.0), (x1 - 8.0, 318.0))
    pieces = [kit.box("board", cover, (*seen[0], floor), (*seen[1], BOARD_TOP), "circuit_board")]
    pieces += [_screw("cover_screw", cover, (x, y, COVER_TOP), radius=3.0) for x, y in COVER_SCREWS]
    # Six fuses that look like push buttons, each with its LED and its name; two buttons of the same kind and two dark LEDs beside them.
    for name, (x, y) in zip(FUSE_NAMES, FUSES):
        pieces += _button(cover, x, y)
        pieces.append(_print(cover, f"{name}-Fuse", (x - 0.5, y - 5.0, BOARD_TOP + 0.05), 1.7, (0.0, 0.0, -90.0), colour="board_print"))
    for x, y in SIGNAL_SWITCHES:
        pieces += _button(cover, x, y)
    for body, (x, y) in zip(("LED1", "LED2"), SIGNAL_LEDS):
        pieces.append(kit.cylinder("signal_led", cover, (x, y, BOARD_TOP), (x, y, BOARD_TOP + 1.6), 1.5, "fuse_button", segments=12, end_radius=1.1))
        pieces.append(_print(cover, body, (x, y - 4.6, BOARD_TOP + 0.05), 1.9, (0.0, 0.0, -90.0), colour="board_print"))
    # Bright ends of small parts and solder: right of the LEDs and between the fuses.
    rng = random.Random(20)
    solder = [((x - 1.0, y - 3.0, BOARD_TOP), (x - 0.4, y - 2.2, BOARD_TOP + 0.4)) for x, y in SIGNAL_LEDS]
    solder += [((x + 0.3, y - 3.4, BOARD_TOP), (x + 0.9, y - 2.6, BOARD_TOP + 0.4)) for x, y in SIGNAL_LEDS]
    for x, y in FUSES:
        solder += [((x + 3.6 + dx, y + dy, BOARD_TOP), (x + 3.6 + dx + rng.uniform(0.4, 0.9), y + dy + rng.uniform(0.5, 1.4), BOARD_TOP + 0.4)) for dx, dy in ((0.2, 2.6), (1.3, 3.6), (0.6, 5.0), (0.9, -3.2), (1.2, -5.0))]
    pieces.append(kit.boxes("solder", cover, solder, "solder_pad"))
    pieces += _lit_leds(cover)
    _merge("board_and_fuses", cover, pieces)

    # A box header with its plug for each grey cable; the cable itself is drawn by cables.py from layout.RIBBON_SLOT.
    # The plug has a strap over the cable, which comes round it from the outer side (knobloch/sps-01).
    boxes_, rolls = [], []
    for station, (x, y, top) in layout.RIBBON_SLOT.items():
        boxes_ += [
            ((x - 4.6, header_y0, BOARD_TOP), (x - 3.4, header_y1, BOARD_TOP + 9.6)),
            ((x + 3.4, header_y0, BOARD_TOP), (x + 4.6, header_y1, BOARD_TOP + 9.6)),
            ((x - 4.6, header_y0, BOARD_TOP), (x + 4.6, header_y0 + 1.5, BOARD_TOP + 9.6)),
            ((x - 4.6, header_y1 - 1.5, BOARD_TOP), (x + 4.6, header_y1, BOARD_TOP + 9.6)),
            # 47.75 x 7.5 mm (TE 1658622-8, a ribbon socket of this kind).
            ((x - 3.0, y - 23.5, BOARD_TOP + 2.0), (x + 3.0, y + 23.5, top - 3.4)),
            ((x + 0.4, y - 23.5, top - 3.4), (x + 3.0, y + 23.5, top - 0.6)),
        ]
        rolls.append(kit.ribbon("cable_roll", cover, [(x - 2.4, y, top - 6.5), (x - 3.8, y, top - 4.6), (x - 3.2, y, top - 1.8), (x - 0.6, y, top - 0.9), (x + 0.2, y, top - 1.2)], 43.2, SEEN_STRANDS if station == "SLD" else "ribbon_flat", normals=[(-1.0, 0.0, 0.0), (-1.0, 0.0, 0.2), (-0.7, 0.0, 0.7), (0.0, 0.0, 1.0), (0.0, 0.0, 1.0)], thickness=0.9, step=4.0))
    _merge("ribbon_headers", cover, [kit.boxes("headers", cover, boxes_, "connector"), *rolls])
    _power(cover)


def _power(cover: bpy.types.Object) -> None:
    """24 V input: the tarnished pins of the board, the milky plug on them, its rubber boot with a latch arm, and the cable (photos 1 and 2)."""
    x0, x1, joint = POWER_X[0] + 0.8, POWER_X[1] - 0.8, POWER_BOOT_Y
    middle, low, plug = (x0 + x1) / 2, layout.CONTROL_PLATE_TOP + 0.8, joint - 25.0
    top = low + 10.6
    pins = [((middle + 5.4 * side - 0.7, POWER_NOTCH_Y + 1.0, low + 1.8 + 5.2 * level), (middle + 5.4 * side + 0.7, plug + 1.0, low + 3.2 + 5.2 * level)) for side in (-1, 0, 1) for level in range(2)]
    pieces = [
        kit.boxes("power_pins", cover, pins, "power_pin"),
        # Half clear nylon: what lies deep looks cream, what lies at the top pale and a little violet. Steps on the top as in photo 2.
        kit.box("power_plug_low", cover, (x0, plug, low), (x1, joint + 1.0, low + 5.2), "power_plug_deep", bevel=0.4),
        kit.box("power_plug", cover, (x0 + 0.1, plug + 0.3, low + 4.8), (x1 - 0.1, joint + 1.0, top), "power_plug", bevel=0.9),
        kit.box("power_lever", cover, (middle - 0.8, plug + 7.0, top - 0.3), (x1 - 1.6, joint + 1.0, top + 0.7), "power_plug", bevel=0.4),
        kit.box("power_step", cover, (x0 + 1.4, plug + 1.6, top - 0.3), (middle - 1.6, plug + 9.5, top + 0.35), "power_plug", bevel=0.3),
        # The boot: body, a side wall that reaches over the plug, the latch arm on the other side, and the rings that let the cable bend.
        kit.box("power_boot", cover, (x0 - 1.4, joint, low - 0.3), (x1 + 1.2, joint + 16.0, top + 0.9), "power_boot", bevel=1.6),
        kit.box("power_boot_wall", cover, (x0 - 1.4, joint - 5.0, low - 0.3), (x0 + 0.7, joint + 4.0, top + 0.6), "power_boot", bevel=0.9),
        kit.box("power_boot_arm", cover, (x1 - 2.4, joint - 11.0, top - 0.6), (x1 + 0.9, joint + 4.0, top + 1.1), "power_boot", bevel=0.6),
        kit.cylinder("power_relief", cover, (middle, joint + 15.0, low + 5.6), (middle, joint + 31.0, low + 5.6), 3.2, "power_boot", segments=12, end_radius=2.7),
        *(kit.cylinder("power_relief_ring", cover, (middle, joint + 17.0 + 3.0 * ring, low + 5.6), (middle, joint + 18.9 + 3.0 * ring, low + 5.6), 5.2 - 0.35 * ring, "power_boot", segments=14) for ring in range(5)),
        # The seam of the latch arm on the top of the boot.
        kit.tube("power_seam", cover, [(middle + dx, joint + dy, top + 0.9) for dx, dy in ((-1.0, 12.0), (0.4, 10.2), (3.0, 6.0), (5.4, 1.2))], 0.35, "hole_black", sides=4),
    ]
    course = [(middle, joint + 28.0, low + 5.6), (middle - 1.0, joint + 42.0, low + 9.0), (middle - 9.0, joint + 63.0, low + 13.0), (middle - 24.0, joint + 78.0, low + 9.5), *reversed(POWER_FERRITE), *POWER_CABLE_ON_DESK]
    pieces.append(kit.tube("power_cable", cover, course, 2.4, "wire_black"))
    pieces.append(kit.cylinder("power_ferrite", cover, *POWER_FERRITE, 7.8, "connector", segments=20))
    _merge("power_input", cover, pieces)


# --- Network cables ----------------------------------------------------------------------------------------------


def _patch_plug(parent: bpy.types.Object, end: Point, into: Point, latch: Point) -> list[bpy.types.Object]:
    """RJ45 plug with a ribbed boot (photo 2). end: where the cable leaves the boot; into: the way the plug was pushed in; latch: the side of its latch."""
    axis = Vector(into).normalized()
    up = (Vector(latch) - Vector(latch).dot(axis) * axis).normalized()
    # Drawn along X with the latch up, then turned into its place.
    place = Matrix.Translation(Vector(end) * MM) @ Matrix((axis, up.cross(axis), up)).transposed().to_4x4()
    # Ribs that get thicker towards the plug, over a core, then the smooth part of the boot and the metal shell of the plug, 11.7 x 8.
    ribs = [((0.3 + 2.7 * rib, -3.6 - 0.55 * rib, -3.4 - 0.2 * rib), (2.3 + 2.7 * rib, 3.6 + 0.55 * rib, 3.4 + 0.2 * rib)) for rib in range(4)]
    pieces = [kit.box("boot_rib", parent, low, high, "patch_boot", bevel=0.7) for low, high in ribs]
    pieces += [
        kit.box("boot_core", parent, (0.2, -3.1, -2.9), (11.4, 3.1, 2.9), "patch_boot"),
        kit.box("boot", parent, (11.0, -6.2, -4.2), (17.0, 6.2, 4.2), "patch_boot", bevel=1.0),
        # The hoop that guards the latch.
        kit.box("boot_hoop_foot", parent, (11.4, -2.6, 3.8), (13.2, 2.6, 6.8), "patch_boot", bevel=0.5),
        kit.box("boot_hoop", parent, (12.0, -2.6, 5.7), (20.5, 2.6, 7.0), "patch_boot", bevel=0.5),
        kit.box("shell", parent, (16.8, -5.85, -4.0), (34.0, 5.85, 4.0), "patch_shell", bevel=0.4),
    ]
    for piece in pieces:
        piece.matrix_basis = place
    return pieces


def _print_on_cable(parent: bpy.types.Object, course: Sequence[Point], body: str, start: float, seen_from: Point) -> bpy.types.Object:
    """A printed line on a round cable. start: mm along the course; seen_from: the way to the eye that reads it, which the middle of the letters faces."""
    path, _ = curves.uniform(course, 1.0)
    ways, reached = curves.tangents(path), [0.0, *itertools.accumulate((after - before).length for before, after in itertools.pairwise(path))]
    line = kit.text("cable_print", parent, body, (0.0, 0.0, 0.0), 2.3, "patch_print", align="LEFT", depth=0.0, resolution=1)
    built = bmesh.new()
    built.from_mesh(line.data)
    # Long sides of the letters would cut through the round of the cable.
    for _ in range(2):
        bmesh.ops.subdivide_edges(built, edges=[edge for edge in built.edges if edge.calc_length() > 0.8 * MM], cuts=1, use_grid_fill=False)
    for vert in built.verts:
        at = min(start + vert.co.x / MM, reached[-1] - 0.01)
        index = bisect.bisect_right(reached, at) - 1
        share = (at - reached[index]) / (reached[index + 1] - reached[index])
        way = ways[index].lerp(ways[index + 1], share).normalized()
        out = (Vector(seen_from) - Vector(seen_from).dot(way) * way).normalized()
        turn = vert.co.y / MM / PATCH_RADIUS
        vert.co = (path[index].lerp(path[index + 1], share) + (PATCH_RADIUS + 0.04) * (math.cos(turn) * out + math.sin(turn) * out.cross(way))) * MM
    built.to_mesh(line.data)
    built.free()
    return line


def _tag(parent: bpy.types.Object, ring: Point, along: Point, corner: Point, beside: Point, above: Point) -> list[bpy.types.Object]:
    """Black tie round a cable with its flag: white frame and CE mark (photos 1 and 2). corner: of the flag, at the tie; beside, above: the next two corners."""
    way, right, up = Vector(along).normalized(), Vector(beside) - Vector(corner), Vector(above) - Vector(corner)
    width, height = right.length, up.length
    out = right.cross(up).normalized()
    right = right.normalized()
    place = Matrix.Translation(Vector(corner) * MM) @ Matrix((right, out.cross(right), out)).transposed().to_4x4()
    frame = [((0.5, 0.5), (width - 0.5, 0.75)), ((0.5, height - 0.75), (width - 0.5, height - 0.5)), ((width - 0.75, 0.5), (width - 0.5, height - 0.5))]
    flag = [
        kit.box("tag", parent, (0.0, 0.0, -0.3), (width, height, 0.3), "connector"),
        kit.boxes("tag_frame", parent, [((*low, side - 0.02), (*high, side + 0.02)) for low, high in frame for side in (-0.32, 0.32)], "print_white"),
        kit.text("tag_ce", parent, "CE", (width / 2, height / 2, 0.36), 0.36 * height, "print_white", depth=0.0, resolution=2),
    ]
    for piece in flag:
        piece.matrix_basis = place @ piece.matrix_basis
    return [kit.cylinder("tag_ring", parent, Vector(ring) - 1.3 * way, Vector(ring) + 1.3 * way, PATCH_RADIUS + 0.9, "connector", segments=14), *flag]


def _patch_cables(plc: bpy.types.Object) -> None:
    """Three white cables: from port P3 of the CPU and from both ports of the BusAdapter, in loops to a tie, then two through the clip on
    the warehouse to the router and one to the Raspberry Pi."""
    tie = Vector(TIE)
    pieces = []
    for end, into in zip(PATCH_ENDS, PATCH_WAYS):
        pieces += _patch_plug(plc, end, into, (0.0, 1.0, 0.0))
    # Both photos see one of them hide the other behind the CPU; photo 2 sees them side by side at the tie and at the clip.
    behind = [Vector(point) for point in PATCH_BEHIND_CPU]
    router = [*behind, (-325.0, 195.5, 134.5), Vector(layout.ROUTER_LAN_CABLE) + Vector((-16.0, 1.0, 0.0)), layout.ROUTER_LAN_CABLE]
    # Photo 2 loses this cable behind the router, where it bends down; its end is not known.
    spare = [*(point + Vector((0.0, _along(SECOND_ASIDE, point.x), _along(SECOND_BELOW, point.x))) for point in behind), (-325.0, 186.0, 131.0), (-292.0, 188.0, 124.0), (-281.0, 202.0, 104.0), (-284.0, 214.0, 80.0), (-296.0, 226.0, layout.STATION_PLATE_TOP + PATCH_RADIUS)]
    pi = [*PATCH_TO_PI, layout.PI_LAN_CABLE]
    onwards = (spare, router, pi)
    # Where each lies in the tie.
    in_tie = [tie + Vector(place) for place in ((0.0, 2.6, 1.0), (0.0, -2.6, 1.3), (0.0, 0.2, -3.2))]
    courses = [[end, *loop, place, *further] for end, loop, place, further in zip(PATCH_ENDS, PATCH_LOOPS, in_tie, onwards)]
    for course in courses:
        pieces.append(kit.tube("patch_cable", plc, course, PATCH_RADIUS, "patch_cable", sides=10, step=5.0))
    pieces.append(kit.cylinder("cable_tie", plc, tie - Vector((1.2, 0.1, -0.2)), tie + Vector((1.2, 0.1, -0.2)), 6.2, "connector", segments=18))
    # What can be read in photo 2; the lines end where the cable turns away.
    pieces += [
        _print_on_cable(plc, courses[0], "LANCABLE 14 543  Germany", 72.0, (-0.45, -0.75, 0.5)),
        _print_on_cable(plc, courses[0], "CAT 5E SF/UTP 4PR", 219.0, (-0.69, -0.2, 0.64)),
        _print_on_cable(plc, list(reversed(courses[1][:12])), "TIA ISO/IEC 11801 & EN 50173 VERIFIED", 62.0, (-0.95, -0.1, 0.2)),
    ]
    pieces += _tag(plc, (-302.5, 196.0, 134.5), (1.0, 0.05, 0.0), (-306.0, 200.0, 137.0), (-301.0, 198.5, 148.0), (-311.4, 207.3, 146.0))
    pieces += _tag(plc, (-426.7, 271.0, 84.0), (0.1, 1.0, 0.1), (-425.1, 268.1, 81.5), (-421.4, 276.0, 87.4), (-433.8, 268.6, 94.8))
    _merge("patch_cables", plc, pieces)


def build(factory: bpy.types.Object) -> None:
    plc = kit.group("PLC", factory, FROM_DATA_SHEET + "; slot order from the fischertechnik module list")
    plc["modules"] = "CPU 1512SP F-1 PN with BusAdapter 2xRJ45, " + ", ".join(f"{kind} {channels} {grade}" for kind, channels, grade, *_ in MODULES) + ", server module"
    station = kit.group("ET200SP", plc, FROM_DATA_SHEET)
    station.matrix_basis = Matrix.Translation(STATION.translation * MM) @ STATION.to_3x3().to_4x4()
    _cpu(station)
    for index in range(len(MODULES)):
        _module(station, index)
    _vendor_part("server_module", station, VENDOR_SERVER, STATION_LENGTH - SERVER_MODULE_WIDTH, BACK, 0.0)
    _rail(station)
    _wires(station)
    _carrier(plc)
    _handle(plc)
    _connection_board(plc)
    _patch_cables(plc)
    bpy.context.view_layer.update()
