# Order and delivery recordings, 2026-12-04

What we learned from recording three orders and three raw material
deliveries on the real factory with
`experiments/order_run/run_order.py`. Times in tables are seconds
after the order was placed (orders) or after the recording started
(deliveries).

## Recordings

All under `runs/order_run/` (not in git except `run.json`; on the share as
`recordings_2026-12-04`, see `datasets/README.md`). Each
holds the NES sink files, the raw capture in `raw/` and `run.json`.

| Run directory | Scenario | Camera | Length | Frames | Usable for |
| --- | --- | --- | --- | --- | --- |
| `20261204_181457_white_live` | order WHITE (from A1) | sweep | 187 s | 666 | MQTT timeline; frames mostly miss the piece |
| `20261204_182542_red_live` | order RED (from B1) | track | 194 s | 690 | whole path except the drop at the output |
| `20261204_183750_blue_live` | order BLUE (from C1) | track | 212 s | 757 | whole path except the drop at the output |
| `20261204_191912_delivery_live` | delivery WHITE (to A1) | track | 150 s | 535 | complete, insert included (piece off-centre at the input) |
| `20261204_192326_delivery_live` | delivery RED (to B1) | track | 98 s | 351 | from the gripper on; insert and pickup missing |
| `20261204_192639_delivery_live` | delivery BLUE (to C1) | track | 120 s | 426 | from the piece lying at the input on; hand insert missing |
| `20261204_180907_white_live` | order WHITE, interrupted | sweep | 65 s | - | nothing; no `run.json` |

Two orders (one RED, one WHITE) were started and interrupted after the
order had been placed. The factory finished both without a recording.
Stopping the script does not cancel an order.

None of these has been promoted to `datasets/recorded/` yet.

## How the factory behaves

### An order

The three orders ran the same sequence with nearly the same timing:

| Event on MQTT | WHITE | RED | BLUE |
| --- | --- | --- | --- |
| `f/i/order` state `ORDERED` | 1 | 1 | 1 |
| `hbw` active (rack hands the piece out) | 16 | 16 | 18 |
| `vgr` active, target `mpo` (gripper to the oven) | 35 | 36 | 36 |
| `IN_PROCESS`, `mpo` active (oven, saw) | 52 | 52 | 53 |
| `sld` active (conveyor, colour sorting) | 93 | 94 | 95 |
| `vgr` active, target `dso` (gripper picks from the bin) | 118 | 123 | 143 |
| `f/i/nfc/ds` reports the piece with its colour | 140 | 147 | 166 |
| `dso` active, `SHIPPED` | 154 | 161 | 180 |
| `WAITING_FOR_ORDER` | 160 | 167 | 186 |

- Nothing visible happens for about 15 s after the order, and the state
  stays `ORDERED` for about 50 s. This is normal, not a stall.
- Up to the conveyor the three colours are within 2 s of each other. They
  differ only after sorting: the gripper picks WHITE up 25 s after `sld`
  turned active, RED after 29 s, BLUE after 48 s (one run each, so this may
  be the bin position or chance).
- The order message names only the colour. The factory chose the slot
  itself and took the first one of that colour each time (A1, B1, C1).
- Two stations are active at once for part of the time (`vgr` and `mpo`
  from about 53 s to 65 s).

### A delivery

| Event on MQTT | WHITE |
| --- | --- |
| `dsi` active (piece inserted) | 28 |
| `vgr` active, target `hbw` (gripper picks it up) | 38 |
| `f/i/nfc/ds` reports the piece id, type `NONE` | 54 |
| `f/i/nfc/ds` reports type `WHITE` | 89 |
| `hbw` active (rack takes over) | 114 |
| `f/i/stock` shows A1 = WHITE | 134 |

- The gripper is busy with the piece for about 75 s (pickup to rack),
  about half of the whole delivery, most of it holding it at the reader. In the other two deliveries the colour followed the
  first NFC read after 35 s as well.
- The NFC message first carries type `NONE` and later the colour. This is
  a timestamped ground-truth label for the frames around it.
- All three pieces went back to the slot they had been ordered from. With
  one free slot per colour this does not show how the factory chooses.
- No order state changes during a delivery.

## Camera

### A blind sweep does not show the piece

The WHITE order was recorded with a fixed back-and-forth sweep (five
poses, 12 s each). The camera was on the oven and conveyor while the rack
handed the piece out, and on output, rack and gripper during the 40 s the
piece was in the oven. It met the piece only from about 110 s to 132 s.

Station states announce where the piece is, so the `track` mode moves the
camera when a station turns active. In the RED and BLUE orders this gave
six moves, each commanded within half a second of the station event and
arrived about 3 s later.

### Poses

| Name | Pan, tilt (deg) | Status |
| --- | --- | --- |
| `hbw` | 80, -20 | Shows the rack and the hand-over at its left. Row A may be cut off at the top; not checked. |
| `vgr` | 15, -20 | Shows the gripper with the piece. When the tower turns towards the camera it fills the frame. |
| `mpo` | -30, -30 | Retuned today. Shows oven, saw and the start of the conveyor. Was -50, -25, which showed mostly the room. |
| `sld` | -10, -29 | Retuned today. Conveyor and sorting bins centred. Was -10, -20. |
| `dsi`, `dso` | 25, -27 | Found today. Shows the input bay and the gripper holding the piece at the reader. Not confirmed for the drop at the output. |

How the input/output pose was found, because three guesses failed first:

1. 60, -30 (used for WHITE and RED): looks at the base of the rack. The
   gripper only passes the top-left corner.
2. Steeply down (tilt -45 to -87, 18 poses tried): shows the camera's own
   mount and the controller board, no bay.
3. 35, -40 (used for BLUE): the gripper carriage leaves through the top of
   the frame.
4. The white delivery, recorded at 35, -40, showed the inserted piece in
   the upper left of the frame. Centring on it gives 25, -27.

A pose guessed from frames without a workpiece in them was wrong every
time. A frame with the piece at the spot settled it at once.

### Pan-tilt unit

- Single relative moves of up to 59 degrees landed within 1 degree of the
  target (15 of 15 in the sweep run). The track runs used moves of up to
  71 degrees; the frames show the right stations, the feed was not checked. Before today only up to 25 degrees
  had been tested.
- A move takes about 3 s until the position feed shows the target; about
  10 frames per move are blurred.
- In one run the position feed (`i/ptu/pos`) reported the same value
  through a home command and four moves, while the same commands worked in
  the next run. Moves computed from that feed all went left. The script
  now checks that the feed shows home after the home command and otherwise
  counts moves from home itself.
- The frame rate is steady at about 3.55 fps, with no gap above 0.6 s.

## Recording

- NES and the raw Python capture agree to within a few rows per topic
  (for example 533 and 535 frames, 81 and 81 positions in the white
  delivery). The differences are at the start and end of a run.
- NES records `home` on `o/ptu`, which has no `degree`, as `null`.
- The NES file for `f/i/nfc/ds` has no timestamp column: it holds id, type
  and state only. Use `raw/` for the time of an NFC event until the
  capture query is extended.
- `f/i/broadcast` and `f/o/state/ack` had no messages in any run.
- `i/bme680` and `i/ldr` publish rarely (2 to 8 messages per run) and were
  silent for the first minutes of the session.
- NES sink files are written when the queries stop. To follow a run live,
  tail `raw/all_topics.jsonl`.
- A run is about 13 to 27 MB, nearly all of it camera frames.

## Limits of this data

- The drop at the output is not in view in any order recording. The pose
  that should show it (25, -27) has not been used for an order yet.
- The piece is hidden inside the oven for most of the `mpo` phase.
- A red piece is hard to tell from the red machinery on the conveyor and
  in the rack. White and blue stand out.
- One run per colour and scenario: the timing differences between colours
  are single observations.
- Two of three deliveries were started after the piece had been inserted,
  so only the white delivery shows a piece arriving at the input, and that
  one from the older pose.
- One failure was recorded without being noticed (2026-12-22, from the
  frames): in the BLUE order the piece gets stuck behind the colour sensor of the
  sorting line. The line gives up after 30 s. A hand moves the piece 117, 123 and
  136 s after the start of the warehouse. So the times of BLUE from the sorting
  line on are not those of a normal order. In WHITE and RED nobody touches it.

## Open points

1. Record one order with the 25, -27 output pose to see whether it shows
   the drop.
2. Record one delivery with the piece inserted after the script started.
3. Add the timestamp to the NES query for `f/i/nfc/ds`.
4. Check the `hbw` pose against row A, and whether a lower tilt shows the
   hand-over better.
5. Promote the recordings worth keeping to `datasets/recorded/` and list
   them in `datasets/README.md`.
