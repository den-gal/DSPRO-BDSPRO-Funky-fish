# Capture guide: what to record at the factory

The parts of the 24 V factory that no document describes are placed from five
photos. One good set of photos and a few measurements with a ruler replace
those estimates. This page says what to record on the next visit.

## Before you start

- Factory switched off or idle. Nothing moves and nobody moves anything until
  the set is complete.
- Even light, no flash. Close the blinds if the sun makes hard shadows.
- Put a steel ruler or a tape measure flat on the board, in view. It gives the
  scale a second time, next to the board itself (1140 x 740 mm).
- Lay out the AprilTags of [apriltags_36h11.pdf](apriltags_36h11.pdf), printed at 100 %:
  pages 1 to 5 taped to the table around the board (the video shows only 3 to 15 cm of table around
  the case: cut a page into strips of three tags for the front and the back, and put whole pages on
  the table beside it), the small tags of page 6 on
  card, held with reusable putty on the board and the station plates, at least three where
  the pan-tilt camera sees them. Note which ID is where. Nothing moves after the first photo.
- Take the poster with faces out of view if that is easy. The photos stay out
  of the repository in any case.

## Photos for the reconstruction (about 250)

Use the normal camera app and the main lens (1x). Do not zoom, do not switch
lenses, no portrait mode. Keep the original files: a messenger compresses them
and removes the lens data.

1. Three rings around the factory, about 40 photos each: low (camera a little
   above the board), middle (about 45 degrees down), high (steep, almost from
   above). Neighbouring photos overlap by two thirds.
2. One pass straight down, in rows, about 20 photos.
3. A close pass around each of these, 15 to 25 photos, starting from the
   distance of the rings and going closer step by step, so that the close
   photos connect to the rest: the PLC with its carrier, each of the five
   adapter boards, the Raspberry Pi and router, each station.

## Measurements with a ruler or caliper

Write them down or photograph the ruler on the part.

| What | Why |
|---|---|
| PLC carrier: length, width, height at the outer and at the inner edge | Gives the slope. No document has it. |
| PLC carrier: distance from the left and from the back edge of the board | Position of the PLC |
| Each adapter board: distance of two corners from the nearest board edges | Position and turn of the boards |
| Which adapter board has the ribbon labelled SSC, which HBW | Guessed today |
| Raspberry Pi case: size, and the name on it | Model unknown |
| Oven door, oven feeder, vacuum gripper of the MPO: travel in mm | Joint ranges are estimates |
| Ejectors of the sorting line: stroke in mm | Taken from the CAD |

## For the animation

- One video of a complete order from a fixed position, with the clock of the
  phone visible or the time of the start written down, together with the MQTT
  recording of the same run. It gives the real speeds of the axes.

## What comes out

From the photos: the position of every camera and a point cloud with the true
scale, good to about 1 to 2 mm across the board. Thin wires and glossy black
parts do not reconstruct well; they are still placed from the photos by hand,
but against exact camera positions.
