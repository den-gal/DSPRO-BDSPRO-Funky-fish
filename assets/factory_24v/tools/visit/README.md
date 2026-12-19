# Pictures for the visit

Scripts that draw the pictures of [visit_steps.md](../../../../docs/factory_model/visit_steps.md).
Not part of the build. Run them in a scratch folder; they write into it.

| Script | Does |
|---|---|
| `ruler_mock.py` (Blender) | The model with steel rulers where they are read. Four renders and `points.json`. |
| `ruler_annotate.py` | Draws the readings and the values of the model over those renders. |
| `tags_layout.py` | Where the AprilTags go. Writes `layout.json`. |
| `tags_png.py` | One PNG per tag of `layout.json`. |
| `tags_mock.py` (Blender) | The model on a table with the tags: from above, oblique, and through the pan-tilt camera. |

```
blender -b -P ruler_mock.py -- factory_models/factory_24v/factory_24v.glb OUT
uv run --no-project --with pillow python ruler_annotate.py OUT FONT.ttf
```

The plate edges in `ruler_mock.py` are copied from `../topview/boxes.json`.
Render again when a plate moves: the numbers in the plan are those of the model.
