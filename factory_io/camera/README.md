We communicate with the camera over MQTT.

Moving the camera happens by publishing to an MQTT topics `o/ptu`


```bash
mosquitto_pub -h 192.168.0.10 -t o/ptu -m
"{\"cmd\":\"relmove_left\",\"degree\":10,\"ts\":\"$(date -u
+%Y-%m-%dT%H:%M:%S.000Z)\"}"
```

- camera seems to be movable by: 2, 5, 10, 25 degrees

## From Python

Run from the repo root, as modules:

```bash
uv run python -m factory_io.camera.dummy_camera   # in-process fake, no network
uv run python -m factory_io.camera.cam_frame      # show one live frame
```

- `ptu_client.py`: `move_camera(direction, degree)`, `send_ptu(cmd, degree)`,
  `move_camera_to(target, current)` for the real unit.
- `ptu_position.py`: degrees, axis limits and `NAMED_POSITIONS`.
- `dummy_camera.py`: `DummyCamera`, same interface without the factory.
- `virtual_camera.py`: the `DummyCamera` on MQTT for the simulation at home: takes
  `o/ptu`, publishes `i/ptu/pos` on the local broker.

Measured behaviour of the unit: `docs/camera/pan_tilt_unit.md`.
