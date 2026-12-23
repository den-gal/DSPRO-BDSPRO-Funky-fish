# What to do

You compare pictures of a small training factory (building-set stations on a grey tray, about 80 cm wide). In your folder there
are trials: `trial_01`, `trial_02`, ... Each holds `real.jpg`, a photograph, and `A.jpg`, `B.jpg`, ...: pictures of a 3D model of
the same factory, seen from the same place. The question is always the same: **how close does each picture come to the photograph?**

The even grey around the factory was put over the background of all pictures, the photograph too. Ignore it and its edge.

For each trial, look at `real.jpg` first and long enough to know what is in it, then at every letter. Then give for each letter:

- `shapes` 0 to 10: are the same things there, in the same place and size, with the same small details (screws, cables, gaps, lettering)?
- `colours` 0 to 10: does each thing have the hue, brightness and saturation that it has in the photograph?
- `light` 0 to 10: shadows, highlights, gloss, reflections and contrast: do plastic, metal, glass and film look as they do in the photograph?
- `likeness` 0 to 100: all together. 100: could be the same photograph. 75: could pass as a photograph of this factory at first sight.
  50: plainly computer-made, but faithful. 25: rough. Use the whole scale; if one letter is better than another, its number must show it.
- `ranking`: all letters from the closest to the farthest, no ties.
- `notes`: for each letter the one or two differences to the photograph that you see first, concrete (which thing, where, what is off), at most 30 words.

Rules
- The letters are dealt anew in every trial. An `A` here has nothing to do with the `A` in the next trial, so do not carry a verdict over.
- Judge likeness to the photograph only. A picture that is prettier or cleaner than the photograph is not closer to it.
- Look with your own eyes, with the tool that opens pictures. No scripts, no measuring, no enlarging, no sizes or dates of files. Open nothing outside
  your folder. Do not try to find out how the pictures were made.
- Two trials may look alike. Judge each as if you had not seen the other.
- The differences between two letters can be small or large, and they need not be the same in every trial. Look at each one.

Write `scores.json` into your folder, for example with two letters:

```json
{ "trial_01": { "A": {"shapes": 6, "colours": 4, "light": 5, "likeness": 48}, "B": {"shapes": 6, "colours": 7, "light": 7, "likeness": 66},
                "ranking": ["B", "A"], "notes": {"A": "...", "B": "..."} } }
```

Write the file after every third trial or so, so that nothing is lost. When all trials are done, check that the file is valid JSON and
holds every trial. Your answer to me: one line saying so, then the exact id of the model you are, then in at most five lines which kinds of
difference to the photographs came up most often.
