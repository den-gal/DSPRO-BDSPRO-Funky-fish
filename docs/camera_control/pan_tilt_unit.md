# Pan-tilt unit: how it is controlled and how it behaves

Findings from reading the Node-RED flows and probing the real camera on
2026-11-30. Everything under "Measured behaviour" was observed on the unit;
where something was not tested it says so.

Code that relies on this: `camera_control/ptu_client.py` (real unit),
`camera_control/ptu_position.py` (units, limits, named positions),
`camera_control/dummy_camera.py` (in-process fake),
`camera_control/cam_frame.py` (decode `i/cam` frames),
`harness/capture.py` (record all topics without NES),
`harness/experiments/` (station map and recorded order runs; see
`harness/README.md`).

Recorded data: `datasets/camera/poses/` (pose-labelled frames) and
`datasets/recorded/order_white_20261130/` (a full order with camera).

All of these run from the repo root as modules, for example
`uv run python -m camera_control.dummy_camera`.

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
- Both axes: about **0.0112 units per degree**. Measured with relative moves
  of 2, 5, 10 and 25 degrees on pan and 5, 10 and 25 on tilt; the change is
  linear in `degree`.
- `degree` must be a whole number (the PLC field is an Int16). Not tested: 1,
  anything above 25, zero or negative values.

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
  Commands sent seconds apart have always worked. `move_camera_to` therefore
  waits 1.5 s between its pan and tilt command; the smallest safe gap has
  not been measured.
- **The position feed lags.** After a command, `i/ptu/pos` keeps the old
  value for 2 to 5 seconds and then jumps to the new one. It never shows
  intermediate positions, so motion in progress cannot be tracked from it.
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

## What the dummy reproduces

`DummyCamera` matches the real unit on scale, home pose, the four limits and
refusing overshooting moves. It is idealised on timing: a move shows up in
its position at once. Code tested only against the dummy can therefore still
fail on the real unit if it reads the position too early.

## Open points

- Exact threshold at which an overshooting move is refused.
- Whether `stop` does anything at all, for example during `home`.
- Behaviour of 1 degree steps and steps above 25.
- Why the unit ignored all commands in the first session.
