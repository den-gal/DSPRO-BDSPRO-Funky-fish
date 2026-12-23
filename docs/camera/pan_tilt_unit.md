# Pan-tilt unit: how it is controlled and how it behaves

Findings from reading the Node-RED flows and probing the real camera on
2026-11-30. Everything under "Measured behaviour" was observed on the unit;
where something was not tested it says so.

Code that relies on this: `factory_io/camera/ptu_client.py` (real unit),
`factory_io/camera/ptu_position.py` (units, limits, named positions),
`factory_io/camera/dummy_camera.py` (in-process fake),
`factory_io/camera/cam_frame.py` (decode `i/cam` frames),
`factory_io/record/capture.py` (record all topics without NES),
`experiments/` (station map and recorded order runs; see
`factory_io/README.md`).

Recorded data: `datasets/camera/poses/` (pose-labelled frames) and
`datasets/recorded/order_white_20261130/` (a full order with camera).

All of these run from the repo root as modules, for example
`uv run python -m factory_io.camera.dummy_camera`.

## Signal path

```
dashboard button --socket.io--> Node-RED --MQTT o/ptu--> Node-RED "Pan Tilt Unit" flow --OPC UA--> PLC --> camera
camera/PLC position --OPC UA (polled)--> Node-RED --MQTT i/ptu/pos--> subscribers
```

- The browser only sends a button id over socket.io. The command payload is
  configured on the button node inside Node-RED.
- Node-RED publishes the command to `o/ptu` on the broker `192.168.0.10:1883`
  (QoS 0, no retain, no TLS, anonymous access).
- A second flow subscribes to `o/ptu` and writes `s_cmd`, `i_degree` and
  `ldt_ts` to `gtyp_Interface_Dashboard.Publish.PosPanTiltUnit` on the PLC.
- Position feedback is not sent by the camera itself. Node-RED reads `r_pan`
  and `r_tilt` from `gtyp_Interface_Dashboard.Subscribe.PosPanTiltUnit` about
  every 2 seconds and republishes them on `i/ptu/pos`.
- Camera frames arrive on `i/cam` as base64 JPEG (320x240).

Publishing to `o/ptu` directly is equivalent to pressing a dashboard button;
the socket.io hop can be skipped.

## Commands

Payload is JSON on `o/ptu`:

```json
{"cmd": "relmove_left", "degree": 10, "ts": "2026-11-30T11:32:05.223Z"}
```

`ts` is a UTC ISO-8601 timestamp with milliseconds. `degree` is only present
on relative moves.

| cmd | Dashboard button | Effect |
|---|---|---|
| `relmove_left` / `relmove_right` | `<` / `>` | Pan by `degree` |
| `relmove_up` / `relmove_down` | `^` / `v` | Tilt by `degree` |
| `start_pan` / `end_pan` | `<<` / `>>` | Pan to the left / right limit |
| `start_tilt` / `end_tilt` | `vv` / `^^` | Tilt to the bottom / top limit |
| `home` | HOME | Go to the home pose |
| `stop` | STOP | No observable effect (see quirks) |

There is no absolute "go to pan X, tilt Y" command. Reaching a given pose
means reading `i/ptu/pos` and sending relative moves for the difference.

## Measured behaviour

### Units and scale

- `i/ptu/pos` reports `pan` and `tilt` as floats from about -1 to +1.
- Pan grows to the right, tilt grows upwards.
- Both axes: about **0.0112 units per degree of a command**. Measured with
  relative moves of 2, 5, 10 and 25 degrees on pan and 5, 10 and 25 on tilt;
  the change is linear in `degree`. These are the degrees of the unit, not
  real ones: see the next section. All other tables on this page use them.
- `degree` must be a whole number (the PLC field is an Int16). Not tested: 1,
  anything above 25, zero or negative values.

### The degrees of the unit are not degrees

A command of 10 degrees turns the camera by about 8:

| Axis | Real angle |
|---|---|
| Pan | 0.7756 x reported - 19.27 |
| Tilt | 0.8112 x reported - 5.11 |

Real pan 0 is the front of the factory, positive to the warehouse. Real tilt
0 is level.

| Pose | Reported | Real |
|---|---|---|
| Pan limits | -88.8 to +89.0 | -88.1 to +49.7 |
| Tilt limits | -88.8 to +88.4 | -77.1 to +66.6 |
| Home | 9, -6 | -12.3, -10.0 |
| Straight to the front, level | 24.8, 6.3 | 0, 0 |

- Evidence: the camera was solved on 19 frames of `datasets/camera/poses`
  from points of the factory with known positions, and checked on 10 other
  frames. Result: `assets/factory_24v/verify/cameras/pan_tilt.json`.
- The same solution gives the lens: focal length 347.3 pixels at 320x240,
  so a frame shows 49.5 x 38.1 degrees. Radial distortion k1 = -0.17.
- Commands, limits, named positions and `i/ptu/pos` stay in the degrees of
  the unit. Only what draws or calculates the view converts them, with
  `real_angles()` in `factory_io/camera/ptu_position.py`.
- The camera cannot look straight at the back of the warehouse: that would
  need more than 49.7 real degrees.

### Home

`home` settles at about pan 0.10, tilt -0.07 (roughly 9 and -6 degrees).
Repeated runs landed between pan 0.099 and 0.104, tilt -0.064 and -0.072.
Home is not the centre of either axis.

### Limits

Mean of 5 to 7 runs per limit. Single runs scatter by about +/-0.003 units
(0.3 degrees), so the values are not exact to the last digit.

| Limit | Command | Raw value | Range seen | Degrees |
|---|---|---|---|---|
| Full left | `start_pan` | -0.9945 | -0.9934 to -0.9956 | -88.8 |
| Full right | `end_pan` | +0.9965 | +0.9956 to +0.9982 | +89.0 |
| Full down | `start_tilt` | -0.9940 | -0.9913 to -0.9960 | -88.8 |
| Full up | `end_tilt` | +0.9897 | +0.9867 to +0.9913 | +88.4 |

- The axes are independent: each reaches its usual limit wherever the other
  one is, including in the corners.
- A limit command only moves its own axis.

### Quirks to design around

- **Overshooting moves are refused, not clamped.** From 10 degrees inside a
  limit, a 25 degree move outward left the camera where it was, on all four
  sides. A relative move at the limit also does nothing. The exact refusal
  threshold was not pinned down.
- **Back-to-back commands are unreliable.** Commands a few milliseconds
  apart race somewhere between Node-RED and the PLC. Observed so far:
  - two same-axis moves (pan 5 then pan 10) with gaps from 0 to 2 s: both
    executed, 6 of 6 times;
  - a pan move followed 5 ms later by a tilt move, during a recorded order
    run: both executed once, and 3 times the pan move was lost. In one of
    those the tilt move appears to have run twice (10.8 degrees for a
    5 degree command).
  - pan and tilt moves 1.5 s apart, in the seven order runs of 2026-12-04:
    all 44 command groups ended within 1 degree of the asked position;
  - four moves sent 0.37 s to 1.5 s apart, once on 2026-12-04: all executed.
  `move_camera_to` waits 0.5 s between its pan and tilt command
  (`COMMAND_GAP_S`). It was 1.5 s for the runs above. 0.5 s is above the
  shortest gap that worked, but that gap worked only once: the smallest
  safe gap lies between 9 ms and 0.37 s and has not been measured.
- **The position feed lags.** After a command, `i/ptu/pos` keeps the old
  value and then jumps to the new one. It never shows intermediate
  positions, so motion in progress cannot be tracked from it. How long it
  lags depends on the size of the move, see "Delay of the position feed".
  (An earlier version of this page said 2 to 5 seconds; that was an
  impression, not a measurement.)
- **`stop` did not interrupt anything.** Sent 0.3 s and 1.5 s after
  `end_pan` from the opposite limit, the camera still ended at the far
  limit both times. Either moves complete too fast to interrupt or `stop`
  does not apply to them.
- **Other people move the camera.** The dashboard is shared, so the position
  can change between two of your own commands. Read `i/ptu/pos` before
  relying on where the camera is.
- **No acknowledgement.** QoS 0 publish succeeding only means the broker took
  the message. The only confirmation of a move is a changed `i/ptu/pos`.
- **The unit can be unresponsive.** In one early session no command moved the
  camera, from either MQTT or the dashboard, while the position feed stayed
  alive. Later the same commands worked. The cause was not found.

### Delay of the position feed

Not from a planned experiment: computed afterwards from the eight recorded
runs of 2026-11-30 and 2026-12-04 (`runs/order_run/*/raw/all_topics.jsonl`
and `datasets/recorded/order_white_20261130`). The delay is the time from a
relative move arriving on `o/ptu` to the first `i/ptu/pos` message that
shows the target. Moves of 5 degrees and more:

| Axis | Moves | Shortest | Median | Longest |
|---|---|---|---|---|
| Pan | 43 | 1.5 s | 2.4 s | 4.1 s |
| Tilt | 31 | 0.7 s | 1.4 s | 4.1 s |

| Pan move | Moves | Delay |
|---|---|---|
| 16 to 30 degrees | 18 | 1.5 to 2.5 s, median 2.0 s |
| 31 to 50 degrees | 12 | 2.2 to 3.4 s, median 2.7 s |
| 51 to 71 degrees | 11 | 3.0 to 4.1 s, median 3.6 s |

- A straight line through the points gives about 1.3 s plus 0.03 s per
  degree on both axes. That is a travel speed of about 30 degrees per
  second, inferred and not observed.
- `i/ptu/pos` arrives every 2.0 s (median of 643 messages, range 0.9 to
  3.0 s).
- Receive time minus the `ts` inside the message has a median of 1.1 s.
  This includes any difference between the clocks of the PLC and the laptop.
- In all cases but one the first changed message already showed the target.

Pan speed (degrees of the unit) seen in the camera frames (2026-12-06, from the six runs of
2026-12-04): the time for which the picture keeps changing after a pan
command, for the moves that had no tilt command or one of 1 degree.

| Pan move | Moves | Picture moving for |
|---|---|---|
| 25 degrees | 3 | 0.9 to 1.1 s |
| 65 degrees | 4 | 2.3 to 2.6 s |

- That is about 26 degrees of the unit per second (20 real ones), with
  almost no fixed part.
- The picture starts to change 0.4 to 1.0 s after the command arrives on
  `o/ptu`. This includes the delay of the camera stream.
- Frames come about every 0.28 s, so a duration is good to a quarter of a
  second. Seven moves is a small sample.
- No run has a tilt move alone, so the tilt speed was not seen this way.

Limits of these numbers:

- The scripts send a command right after they read the feed, so the
  commands are not spread evenly over the 2 s cycle. The fixed part
  (1.3 s) is biased by that; the part per degree should hold.
- A tilt move was always sent 1.5 s after a pan move and may have waited
  for it.
- Eight of 84 commands are left out: six never showed their target in the
  feed, two matched only after 49 s and 64 s.

## What the dummy and the virtual camera reproduce

`DummyCamera` matches the real unit on scale, home pose, the four limits and
refusing overshooting moves. It is idealised on timing: a move shows up in
its position at once. Code tested only against the dummy can therefore still
fail on the real unit if it reads the position too early.

The virtual camera on the local broker (`factory_io/sim/virtual_camera.py`) adds
the delay: a latency drawn from a range, then the travel time at a constant
speed per axis, and only then does its feed show the new pose. Its default
values (latency 0.2 to 0.6 s, uniform; pan 26 and tilt 30 degrees per second)
are placeholders taken from the tables above. Change them with `--latency`,
`--pan-speed` and `--tilt-speed`, or turn the delay off with `--instant`.
It does not lose commands that come close together and its feed never
freezes.

## Open points

- Exact threshold at which an overshooting move is refused.
- Speed of each axis and latency of a command, from a planned experiment:
  moves of several sizes, sent at random times in the 2 s cycle of the feed.
- Whether `stop` does anything at all, for example during `home`.
- Behaviour of 1 degree steps and steps above 25.
- Why the unit ignored all commands in the first session.
