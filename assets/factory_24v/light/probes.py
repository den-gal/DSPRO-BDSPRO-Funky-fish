"""The light on the way of things that move: a grid of places, and at each the light on six small white faces that look to
both sides of X, Y and Z. A face in between takes the three that it looks to, by the squares of its normal (Valve's "ambient
cube"). So a workpiece gets dark in the oven and bright on the table, wherever it is on its way.

What comes straight from the lamp stands by itself: the page can find that out better while nothing moves (surface.js)."""

import charts
import numpy as np
import soup as soups

STEP, MARGIN = 0.025, 0.03
# Edge of the small faces, and how far they stand off their place: together they are a cube of half a millimetre.
TINY = 0.0002
SIDES = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
# Below this a place is taken for the inside of a brick, and gets the light of its neighbours.
DARK = 0.012


def bake(baker, soup: soups.Soup, there: np.ndarray, low: np.ndarray, high: np.ndarray, samples: int, lamp: list[int]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Corner of the grid, its size (x, y, z), and the light: x fastest, then y, then side, then z, as the page stacks them. Red,
    green, blue without what comes straight from the lamp, then that. lamp: the numbers of its sections."""
    low = low - MARGIN
    low[1] = 0.004
    size = np.ceil((high + MARGIN - low) / STEP).astype(int) + 1
    z, side, y, x = np.meshgrid(np.arange(size[2]), np.arange(6), np.arange(size[1]), np.arange(size[0]), indexing="ij")
    middle = low + STEP * np.stack([x.ravel(), y.ravel(), z.ravel()], 1)
    normal = SIDES[side.ravel()]
    # Two directions across each side, so that the corners run round the normal.
    across, up = np.roll(normal, 1, 1), np.roll(normal, 2, 1)
    turned = normal.sum(1) < 0
    across[turned], up[turned] = -up[turned], -across[turned]
    centre = middle + TINY * normal
    corners = np.stack([centre - TINY / 2 * (across + up), centre + TINY * across, centre + TINY * up], 1)
    count, more = len(soup.points), 3 * len(centre)
    both = soups.Soup(
        np.concatenate([soup.points, corners.reshape(-1, 3)]), np.concatenate([soup.normals, np.repeat(normal, 3, 0)]),
        np.concatenate([soup.colour, np.full(more, soup.colours.index("floor"))]), np.concatenate([soup.mesh, np.full(more, len(soup.meshes) - 1)]),
        np.concatenate([soup.faces, count + np.arange(more).reshape(-1, 3)]), soup.colours, soup.meshes)
    points = np.concatenate([np.zeros(len(soup.faces), int), np.ones(len(centre), int)])
    present = np.concatenate([there, np.ones(len(centre), bool)])
    light = baker("probes", "light", samples, both, points, there=present)
    direct = baker("probes_lamp", "light", samples // 2, both, points, sections=lamp, there=present).mean(1, keepdims=True)
    owner, _ = charts.points(points)
    found = np.empty((len(centre), 4))
    found[owner - len(soup.faces)] = np.concatenate([np.maximum(light - direct, 0), direct], 1)
    return low, size, _filled(found.reshape(size[2], 6, size[1], size[0], 4)).reshape(-1, 4)


def _filled(light: np.ndarray) -> np.ndarray:
    """Places inside a brick take the mean of the places around them that have light, step by step."""
    good = (light[..., :3].mean(4) + light[..., 3]).mean(1) > DARK
    light = light.copy()
    while not good.all():
        total, number = np.zeros_like(light), np.zeros(good.shape)
        for axis, part in ((0, 0), (1, 2), (2, 3)):
            for step in (1, -1):
                near_good, near_light = np.roll(good, step, axis), np.roll(light, step, part)
                edge = [slice(None)] * 3
                edge[axis] = 0 if step == 1 else -1
                near_good[tuple(edge)] = False
                total += near_light * near_good[:, None, :, :, None]
                number += near_good
        fresh = ~good & (number > 0)
        if not fresh.any():
            break
        light = np.where(fresh[:, None, :, :, None], total / np.maximum(number, 1)[:, None, :, :, None], light)
        good |= fresh
    return light


def light_at(low: np.ndarray, size: np.ndarray, light: np.ndarray, points: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """What the page gets from the grid for a face at each point: the same sum, straight between the places."""
    grid = light.reshape(size[2], 6, size[1], size[0], -1)
    at = np.clip((points - low) / STEP, 0, size - 1.0001)
    cell, share = at.astype(int), at - at.astype(int)
    sides = np.stack([np.where(normals[:, axis] > 0, 2 * axis, 2 * axis + 1) for axis in range(3)], 1)
    weight = normals**2 / np.maximum((normals**2).sum(1, keepdims=True), 1e-12)
    found = np.zeros((len(points), grid.shape[-1]))
    for corner in np.ndindex(2, 2, 2):
        here = np.prod(np.where(corner, share, 1 - share), 1)
        x, y, z = (cell + corner).T
        for axis in range(3):
            found += (here * weight[:, axis])[:, None] * grid[z, sides[:, axis], y, x]
    return found
