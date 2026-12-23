"""What a phone makes of the light: the curve of the page (factory_io/camera/page/tone.js), for the pictures of Blender."""

import numpy as np

# The same numbers as in tone.js; tests/test_model_light.py compares them.
EXPOSURE = 1.4
BEND = 0.617
DEEP, DEPTH = 0.38, 0.14
ROOM, SOFT = 0.383, 1.1


def developed(light: np.ndarray) -> np.ndarray:
    """The light that a screen shows for this light: 1 is white."""
    x = np.asarray(light, float) * EXPOSURE
    return np.where(x < BEND, x * (1 - DEEP * np.exp(-x / DEPTH)), 1 - ROOM * np.exp(-(x - BEND) / SOFT))


def undeveloped(shown: np.ndarray) -> np.ndarray:
    """The light that shows as this one."""
    light = np.linspace(0, 6, 60001)
    return np.interp(shown, developed(light), light)
