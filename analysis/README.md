# analysis

Notebooks for exploratory work on recordings: looking at a run, trying an
idea, making a plot. Nothing here is imported by other code.

```bash
uv sync --group analysis
uv run jupyter lab analysis/
```

- The project is installed in editable mode, so `factory_io`,
  `experiments`, `nes` and `settings` import in a notebook as they do from the
  repo root. Paths: use `settings.REPO_ROOT` and `factory_io.record.runs.runs_root()`
  rather than relative paths.
- Code that a second notebook needs moves into `factory_io/` (with a test).
- Clear outputs before committing; camera frames make notebooks large.
- Notebooks only read recordings. Anything that publishes to the factory
  broker belongs in `experiments/`.

| Notebook | Question |
| --- | --- |
| `order_run_timeline.ipynb` | Which station was active when, and where did the camera point? |
