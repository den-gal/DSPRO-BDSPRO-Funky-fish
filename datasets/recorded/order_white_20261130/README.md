# One WHITE order, camera following (2026-11-30)

Recorded with `harness/experiments/order_run/run_order.py`. One order placed
at 13:03:31 UTC from stock slot A1; the run ended when all stations had been
idle for 20 s. `run.json` has the summary.

- Order states seen: ORDERED, IN_PROCESS, SHIPPED, WAITING_FOR_ORDER.
- Stations in the order they turned active: hbw, vgr, mpo, sld, vgr, dso.
- 622 camera frames at about 3.5 per second.
- `all_topics.jsonl` (1467 messages) is the arrival-ordered replay source;
  camera frames appear there by `ts` only, the images are in
  `factory_cam.jsonl`.

## Known limits

- **The camera only framed `hbw` and `vgr`.** Each go-to sent a pan and a
  tilt command 5 ms apart, and in 3 of 4 pairs the pan move was lost. From
  13:04:10 on the camera stayed at pan 15 degrees (the `vgr` view) and only
  tilted. `factory_ptu_cmd.jsonl` shows what was sent, `factory_ptu_pos.jsonl`
  what the unit reported, and `run.json` (`camera_moves`) what was intended.
- The `home` command at the end was sent after the capture stopped, so it is
  not in the recording.
- `factory_broadcast.jsonl` is empty: nothing was published on that topic.
