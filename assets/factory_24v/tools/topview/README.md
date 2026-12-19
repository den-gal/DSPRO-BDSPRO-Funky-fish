# Model against the top-down video

Check scripts, not part of the build. They read the frames of the video from
`/dev/shm/factory_24v_work/ref/video/frames/` (not in the repository) and write
into the folder they are run in. Run them in a scratch folder, in this order:

| Script | Does |
|---|---|
| `cam.py` | Camera of frame 43 from the four outer corners of the case (data sheet 1190 x 790 mm). Writes `cam43.json`. |
| `stack.py` | Median of 83 frames, registered to frame 43, at twice the size. The moving cranes and the noise drop out. Writes `stack43.png`. |
| `render_cam.py` (Blender) | Renders `factory_24v.glb` from that camera: a picture and a flat-colour picture of the parts. |
| `compose.py` | Frame, model, blend and part outlines side by side. |
| `crop.py`, `pair.py` | A region seen from straight above on a plane of height Z, with a 10 mm grid: the video and the model, cut through the same camera. `boxes.json` holds model boxes to draw. |

A feature of the same height shifts the same way in both pictures, so the
difference of its grid position is its error in the model. The video has
about 2 mm per pixel; a reading is good to about 5 mm.
