"""The steps that put traced light on the model (assets/factory_24v/light/), on small shapes with a known answer. Blender is not needed."""

import ast
import itertools
import json
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="needs numpy: uv sync --group model")

LIGHT = Path(__file__).resolve().parents[1] / "assets" / "factory_24v" / "light"
sys.path[:0] = [str(LIGHT), str(LIGHT.parent)]

bricks = pytest.importorskip("bricks", reason="needs scipy: uv sync --group model")
import charts
import edges
import fit
import light
import near
import probes
import soup as soups
import strip
import tone
import web


def box(low: tuple[float, float, float], high: tuple[float, float, float]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A brick with sharp edges: four vertices for each side, normals outwards."""
    points, normals, faces = [], [], []
    for axis in range(3):
        for end in (0, 1):
            across, up = (axis + 1) % 3, (axis + 2) % 3
            start = len(points)
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                at = np.empty(3)
                at[axis], at[across], at[up] = (low, high)[end][axis], (low, high)[a][across], (low, high)[b][up]
                points.append(at)
                normals.append(np.eye(3)[axis] * (1 if end else -1))
            side = [[0, 1, 2], [0, 2, 3]] if end else [[0, 2, 1], [0, 3, 2]]
            faces += [[start + i for i in three] for three in side]
    return np.array(points), np.array(normals), np.array(faces)


def soup_of(*boxes: tuple[np.ndarray, np.ndarray, np.ndarray]) -> soups.Soup:
    points, normals, faces, count = [], [], [], 0
    for own_points, own_normals, own_faces in boxes:
        points.append(own_points)
        normals.append(own_normals)
        faces.append(own_faces + count)
        count += len(own_points)
    mesh = {"holder": "ROOT", "part": "root", "station": None, "kind": "plain"}
    return soups.Soup(np.concatenate(points), np.concatenate(normals), np.zeros(count, int), np.zeros(count, int), np.concatenate(faces), ["red"], [mesh])


def area(soup: soups.Soup) -> float:
    a, b, c = (soup.points[soup.faces[:, i]] for i in range(3))
    return float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2)


def test_cutting_keeps_the_shape_and_leaves_no_long_edge() -> None:
    whole = soup_of(box((0, 0, 0), (0.1, 0.03, 0.02)))
    cut, origin = soups.split(whole, np.full(len(whole.faces), 0.012))
    assert soups.longest_edge(cut).max() <= 0.012 * 1.001
    assert area(cut) == pytest.approx(area(whole))
    assert len(origin) == len(cut.faces) and set(origin) == set(range(len(whole.faces)))


def test_a_cut_edge_is_cut_on_both_sides() -> None:
    whole = soup_of(box((0, 0, 0), (0.1, 0.03, 0.02)))
    # Only one triangle asks for short edges; its neighbours must follow, or a gap opens between them.
    cut, _ = soups.split(whole, np.where(np.arange(len(whole.faces)) == 0, 0.01, np.inf))
    places = np.unique(np.round(cut.points / soups.SAME_PLACE_M), axis=0, return_inverse=True)[1].reshape(-1)
    ends = np.sort(places[cut.faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)], axis=1)
    _, count = np.unique(ends, axis=0, return_counts=True)
    assert set(count) == {2}


def outwards(soup: soups.Soup) -> np.ndarray:
    """For each triangle: do its winding and its normals agree?"""
    a, b, c = (soup.points[soup.faces[:, i]] for i in range(3))
    return np.einsum("nd,nd->n", np.cross(b - a, c - a), soup.normals[soup.faces[:, 0]]) > 0


def test_a_face_seen_from_behind_is_turned_and_an_open_sheet_gets_two_sides() -> None:
    whole = soup_of(box((0, 0, 0), (0.1, 0.03, 0.02)))
    front, back = np.arange(12) < 8, np.arange(12) >= 6
    both, _ = soups.two_sided(whole, front, back)
    assert len(both.faces) == 8 + 6 and outwards(both).all()
    assert (both.normals[both.faces[8:, 0]] == -whole.normals[whole.faces[6:, 2]]).all()
    # The two sides must not lie at the same place, or each takes light from the other by chance.
    behind = np.einsum("nd,nd->n", both.points[both.faces[8:, 0]] - whole.points[whole.faces[6:, 2]], whole.normals[whole.faces[6:, 2]])
    assert behind == pytest.approx(-soups.APART)


def test_a_small_triangle_that_no_ray_found_is_no_hole() -> None:
    plate = soup_of(box((0, 0, 0), (0.1, 0.03, 0.02)))
    cut, _ = soups.split(plate, np.full(len(plate.faces), 0.004))
    top = faces_at(cut, 1, 0.03)
    seen = top.copy()
    seen[np.flatnonzero(top)[[5, 60, 61]]] = False
    assert (light.without_holes(cut, seen) == top).all()


def test_a_fan_becomes_rounder_and_covers_the_same_face() -> None:
    # A long ellipse whose triangles all start at one point of its rim.
    turn = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    points = np.stack([0.05 * np.cos(turn), np.zeros(40), -0.008 * np.sin(turn)], 1)
    faces = np.array([[0, i, i + 1] for i in range(1, 39)])
    mesh = {"holder": "ROOT", "part": "root", "station": None, "kind": "plain"}
    fan = soups.Soup(points, np.tile([[0.0, 1.0, 0.0]], (40, 1)), np.zeros(40, int), np.zeros(40, int), faces, ["red"], [mesh])
    cut = soups.rounder(fan)
    assert len(cut.faces) == len(faces) and outwards(fan).all() and outwards(cut).all()
    assert area(cut) == pytest.approx(area(fan))
    assert soups.longest_edge(cut).sum() < 0.5 * soups.longest_edge(fan).sum()


def test_every_point_lies_in_its_triangle_and_finds_its_pixel() -> None:
    size = np.array([1, 3, 0, 4, 3, 1, 2])
    owner, weights = charts.points(size)
    assert np.bincount(owner, minlength=len(size)).tolist() == [n * (n + 1) // 2 for n in size]
    assert np.allclose(weights.sum(1), 1) and weights.min() > 0
    side = charts.side(size)
    corners = charts.corners(size).reshape(-1, 3, 2) * side
    # A picture that says at each pixel where it is: the points must read their own place in it.
    x, y = np.meshgrid(np.arange(side) + 0.5, np.arange(side) + 0.5)
    found = charts.values(size, np.stack([x, y, x], 2))
    assert np.allclose(np.einsum("nk,nkd->nd", weights, corners[owner]), found[:, :2])


def test_the_corners_get_a_straight_light_back() -> None:
    cut, _ = soups.split(soup_of(box((0, 0, 0), (0.1, 0.03, 0.02))), np.full(12, 0.02))
    owner, weights = charts.points(np.full(len(cut.faces), 3))
    wanted = 0.3 + cut.points @ np.array([[4.0], [-3.0], [2.0]])
    at_points = np.einsum("nk,nkd->nd", weights, wanted[cut.faces[owner]])
    found = fit.corners_from_points(cut.points, cut.faces, owner, weights, np.ones(len(owner)), at_points, noise=0.0)
    assert np.abs(found - wanted).max() < 0.02


def test_noise_is_smoothed_on_small_triangles_and_a_shadow_on_large_ones_stays() -> None:
    noisy = np.random.default_rng(2)
    off = {}
    for edge, points in ((0.002, 1), (0.02, 4)):
        cut, _ = soups.split(soup_of(box((0, 0, 0), (0.08, 0.04, 0.04))), np.full(12, edge))
        owner, weights = charts.points(np.full(len(cut.faces), points))
        light = 1 + 0.1 * noisy.normal(size=(len(owner), 1))
        found = fit.corners_from_points(cut.points, cut.faces, owner, weights, np.ones(len(owner)), light, noise=0.1)
        off[edge] = found.std()
        # Half of the box in shadow: far from the edge of the shadow both halves keep their light.
        x = np.einsum("nk,nk->n", weights, cut.points[cut.faces[owner]][..., 0])
        shade = fit.corners_from_points(cut.points, cut.faces, owner, weights, np.ones(len(owner)), np.where(x > 0.04, 1.0, 0.2)[:, None], noise=0.1)[:, 0]
        assert np.allclose(shade[cut.points[:, 0] > 0.079], 1.0, atol=0.03) and np.allclose(shade[cut.points[:, 0] < 0.001], 0.2, atol=0.03)
    assert max(off.values()) < 0.05


def test_light_that_bends_is_noticed_and_straight_light_is_not() -> None:
    size = np.array([5, 5])
    owner, weights = charts.points(size)
    # Both triangles have their corners at (0, 0), (1, 0), (0, 1); on the second the light is a parabola along the first edge.
    x = weights[:, 1]
    off, _ = fit.bend(size, np.where(owner == 0, 0.2 + 0.5 * x, 0.2 + 0.5 * x**2), weights, np.ones(len(owner), bool))
    assert off[0].max() < 1e-9
    assert off[1, 0] == pytest.approx(0.125, abs=1e-6)


def test_the_dark_under_a_brick_is_no_bend_of_the_light_beside_it() -> None:
    size = np.array([5])
    _, weights = charts.points(size)
    covered = weights[:, 1] > 0.6
    off, _ = fit.bend(size, np.where(covered, 0.0, 0.5), weights, ~covered)
    assert off.max() < 1e-9 < fit.bend(size, np.where(covered, 0.0, 0.5), weights, np.ones(len(weights), bool))[0].max()


def test_two_bricks_side_by_side_are_two() -> None:
    both = soup_of(box((0, 0, 0), (0.03, 0.015, 0.015)), box((0.03, 0, 0), (0.045, 0.015, 0.015)))
    number = bricks.bricks(both)
    # Triangles 2, 3 and 12, 13 are the two sides that touch. Nobody sees those, and they may be pieces of their own.
    first, second = number[[0, 1, *range(4, 12)]], number[14:]
    assert len(set(first)) == len(set(second)) == 1 and first[0] != second[0]
    assert set(bricks.grain(both, number, {})[4:12]) == {0}


def test_two_bricks_that_share_corners_get_their_own() -> None:
    # Two bricks end to end: their tops, fronts and backs share corners once they are welded.
    both = soups.weld(soup_of(box((0, 0, 0), (0.03, 0.015, 0.015)), box((0.03, 0, 0), (0.045, 0.015, 0.015))))
    mark = np.where(both.points[both.faces][..., 0].mean(1) > 0.03, 7, 2)
    cut, was = soups.apart(both, mark)
    assert len(cut.points) == len(both.points) + 8
    assert (was[: len(both.points)] == np.arange(len(both.points))).all()
    assert (was[cut.faces] == both.faces).all() and (cut.points == both.points[was]).all()
    found = np.zeros(len(cut.points), int)
    found[cut.faces] = mark[:, None]
    assert (found[cut.faces] == mark[:, None]).all()


def test_the_long_side_of_a_brick_is_told_in_the_axes_of_what_carries_it() -> None:
    points, normals, faces = box((0, 0, 0), (0.03, 0.015, 0.015))
    turn = np.array([[0.0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    turned = soup_of((points @ turn.T, normals @ turn.T, faces))
    number = bricks.bricks(turned)
    place = np.eye(4)
    place[:3, :3] = 2.0 * turn
    assert (bricks.grain(turned, number, {"ROOT": place}) == 0).all()
    assert (bricks.grain(turned, number, {}) == 2).all()


def test_each_brick_has_a_chance_of_its_own_and_a_plate_has_none() -> None:
    wall = soup_of(*(box((0.02 * i, 0, 0), (0.02 * i + 0.015, 0.015, 0.03)) for i in range(8)), box((0, 0, 0.1), (0.3, 0.005, 0.3)))
    found = bricks.chances(wall, bricks.bricks(wall)).reshape(9, 12)
    assert (found == found[:, :1]).all()
    assert (found[:8] > 0).all() and (found[:8] < 64).all() and len(set(found[:8, 0])) > 4
    assert (found[8] == 0).all()


def test_the_ground_has_lines_of_corners_along_the_case() -> None:
    case = soup_of(box((-0.3, 0, -0.1), (0.3, 0.05, 0.3)))
    ground = light.with_floor(case)
    faces = ground.faces[len(case.faces) :]
    a, b, c = (ground.points[faces[:, i]] for i in range(3))
    up = np.cross(b - a, c - a)[:, 1] / 2
    assert (up > 0).all() and up.sum() == pytest.approx((2 * light.FLOOR_HALF) ** 2)
    x, z = (np.unique(ground.points[len(case.points) :, axis]) for axis in (0, 2))
    for line, sides in ((x, (-0.3, 0.3)), (z, (-0.1, 0.3))):
        for side in sides:
            # On the side itself, and close to it on both of its sides.
            assert np.sort(np.abs(line - side))[:3] == pytest.approx([0, 0.006, 0.006])
        assert np.diff(line).min() > 1e-4


def test_each_small_lamp_is_found_with_its_place_and_way() -> None:
    turn = np.linspace(0, 2 * np.pi, 9)[:-1]
    disc = np.column_stack([np.zeros(8), 0.002 * np.cos(turn), 0.002 * np.sin(turn)])
    points = np.concatenate([[at, *(at + disc)] for at in np.array([[0.1, 0.1, 0.0], [0.1, 0.1, 0.06]])])
    faces = np.concatenate([[[first, first + 1 + i, first + 1 + (i + 1) % 8] for i in range(8)] for first in (0, 9)])
    wall = soup_of(box((0.13, 0.05, -0.01), (0.14, 0.15, 0.01)))
    lamps = soups.Soup(points, np.tile([[1.0, 0, 0]], (18, 1)), np.zeros(18, int), np.zeros(18, int), faces, [light.BEAM], wall.meshes)
    found = light.beams_of(lamps, np.ones(16, bool))
    assert found[:, :3] == pytest.approx(np.array([[0.1, 0.1, 0.0], [0.1, 0.1, 0.06]]))
    # An octagon of 2 mm, and it looks along X.
    assert found[:, 3:] == pytest.approx(np.array([[4 * np.sin(np.pi / 4) * 0.002**2, 0, 0]] * 2))
    near, behind = light.from_beams(wall, found), light.from_beams(wall, -found)
    assert near.min() < 0.05 and np.isfinite(near).all() and behind.min() > 0.15
    assert len(light.beams_of(lamps, np.arange(16) < 8)) == 1


def test_the_grid_knows_how_far_the_next_surface_is() -> None:
    points, _, faces = box((0, 0, 0), (0.06, 0.04, 0.05))
    # A corner of the floor far away, which none of the triangles uses.
    points = np.vstack([points, [[3.0, 0.0, 3.0]]])
    low, size, rows = near.grid(points, faces, np.full((len(points), 3), 0.4))
    assert (size * near.CELL < 0.06 + 2 * near.MARGIN + 2 * near.CELL).all()
    cells = rows.reshape(size[2], size[1], size[0], 4)
    x, y, z = ((np.array([0.03, 0.055, 0.025]) - low) / near.CELL).astype(int)
    middle = low + (np.array([x, y, z]) + 0.5) * near.CELL
    assert cells[z, y, x, 3] == pytest.approx(middle[1] - 0.04, abs=1e-6)
    assert cells[z, y, x, :3] == pytest.approx([0.4] * 3)


def test_the_distance_to_a_triangle_is_exact_over_it_and_beside_it() -> None:
    triangle = np.array([[0.0, 0, 0], [1, 0, 0], [0, 1, 0]])
    at = np.array([[0.2, 0.2, 0.3], [0.5, -0.4, 0.3], [2.0, 0.0, 0.0], [-0.3, -0.4, 0.0], [0.25, 0.25, 0.0]])
    assert near.distance(at, np.repeat(triangle[None], len(at), 0)) == pytest.approx([0.3, 0.5, 1.0, 0.5, 0.0])


def test_between_the_probes_the_light_is_their_mean() -> None:
    size = np.array([2, 2, 2])
    light = np.zeros((2, 6, 2, 2, 3))
    light[:, 2] = 1.0  # from above
    light[1, 2] = 3.0  # more of it at the front
    middle = np.full((1, 3), probes.STEP / 2)
    up, side, slanted = (probes.light_at(np.zeros(3), size, light.reshape(-1, 3), middle, np.array([way]))[0, 0] for way in ((0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.6, 0.8, 0.0)))
    assert (up, side) == (pytest.approx(2.0), pytest.approx(0.0))
    assert slanted == pytest.approx(0.64 * 2.0)


ROOM = {"high": 1.7, "lamp": {"ends": [[-1.8, 0.8], [3.9, 0.5]], "wide": 0.07, "radiance": 60.0, "cuts": [0.2, 0.32, 0.44]}}


def test_the_light_of_the_strip_lamp_is_the_sum_over_its_length() -> None:
    random = np.random.default_rng(3)
    points, normals = random.uniform([-0.6, -0.4, 0], [0.6, 0.4, 0.3], (40, 3)), random.normal(size=(40, 3))
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    for section, (one, other) in enumerate(strip.ends(ROOM)):
        steps = 4000
        way = one + (other - one) * ((np.arange(steps) + 0.5) / steps)[:, None] - points[:, None]
        far = np.linalg.norm(way, axis=2)
        towards = np.maximum((way * normals[:, None]).sum(2), 0) / far
        wanted = (towards * way[:, :, 2] / far**3).sum(1) * np.linalg.norm(other - one) / steps * 0.07 * 60.0 / np.pi
        assert np.allclose(strip.light(ROOM, section, points, normals), wanted, atol=1e-5)


def test_the_sections_of_the_strip_lamp_lie_end_to_end() -> None:
    shapes = [strip.corners(ROOM, i) for i in range(4)]
    for one, other in itertools.pairwise(shapes):
        assert np.allclose(one[2:], other[[1, 0]])
    assert np.allclose(np.linalg.norm(shapes[0][0] - shapes[0][1]), 0.07)


def test_a_place_under_a_roof_sees_the_part_of_the_lamp_beside_it() -> None:
    floor = soup_of(box((-0.01, 0, -0.01), (0.01, 0.001, 0.01)))
    owner, weights = np.arange(12), np.full((12, 3), 1 / 3)
    up = floor.normals[floor.faces[:, 0]][:, 1] > 0.9
    points, normals = floor.points[floor.faces].mean(1), floor.normals[floor.faces[:, 0]]
    turned = [np.stack([each[:, 0], -each[:, 2], each[:, 1]], 1) for each in (points, normals)]
    whole = [strip.light(ROOM, i, *turned) for i in range(4)]
    sees = light.seen_of_lamp(ROOM, floor, owner, weights, np.full(12, 0.5), [whole[0], 0 * whole[1], whole[2] / 2, whole[3]])
    assert np.allclose(sees[up], [[1, 0, 0.5, 1]] * 2, atol=0.02)
    # What looks down gets nothing from the lamp, and that says nothing.
    down = floor.normals[floor.faces[:, 0]][:, 1] < -0.9
    assert np.allclose(sees[down], 0.5)


def test_a_node_keeps_its_place() -> None:
    turn = np.linalg.qr(np.random.default_rng(3).normal(size=(3, 3)))[0]
    turn *= np.sign(np.linalg.det(turn))
    matrix = np.eye(4)
    matrix[:3, :3], matrix[:3, 3] = turn * 1.5, (0.1, -0.2, 0.3)
    kept = web.rigid(matrix)
    assert np.allclose(soups._matrix(kept), matrix, atol=1e-9)
    with pytest.raises(RuntimeError):
        web.rigid(np.diag([-1.0, 1.0, 1.0, 1.0]))


def test_the_name_of_a_mesh_leads_to_its_station() -> None:
    names = {web.mesh_name({"kind": kind, "holder": holder, "station": station}): station for kind, holder, station in (
        ("plain", "vgr_lift", "VGR"), ("plain", "HOSES", "MPO"), ("puck_red", "workpiece_A1_red", "HBW"), ("plain", "CABLES", "BETWEEN"), ("plain", "SIGNS", None))}
    assert soups.station_names(list(names)) == names


def test_a_byte_keeps_dark_light_finer_than_bright_light() -> None:
    light = np.array([0.0, 0.002, 0.01, 0.1, 1.0, 2.5])
    back = (web.root_byte(light) / 255) ** 2 * web.BRIGHTEST
    assert np.abs(back - light)[:3].max() < 0.0012
    assert np.abs(back - light).max() < 0.007


def faces_at(soup: soups.Soup, axis: int, value: float) -> np.ndarray:
    """The triangles that lie in this plane."""
    return (np.abs(soup.points[soup.faces][..., axis] - value) < 1e-9).all(1)


def test_a_brick_has_a_bright_line_on_each_of_its_twelve_edges() -> None:
    one = soup_of(box((0, 0, 0), (0.03, 0.015, 0.015)))
    found = edges.find(one, np.ones(12, bool), np.zeros(12, bool), np.zeros(24, bool))
    assert len(found.groove) == 12 and not found.groove.any()
    # Its two normals are those of the two faces that meet there.
    assert np.allclose((one.normals[found.one] * one.normals[found.other]).sum(2), 0)
    assert np.allclose(one.points[found.one], one.points[found.other])


def test_two_bricks_end_to_end_have_one_groove_around_the_joint() -> None:
    two = soup_of(box((0, 0, 0), (0.03, 0.015, 0.015)), box((0.03, 0, 0), (0.06, 0.015, 0.015)))
    seen = ~faces_at(two, 0, 0.03)
    found = edges.find(two, seen, np.zeros(24, bool), np.zeros(48, bool))
    assert found.groove.sum() == 4 and (~found.groove).sum() == 16
    assert np.allclose(two.points[found.one[found.groove]][..., 0], 0.03)


def test_prints_and_things_to_skip_have_no_lines() -> None:
    sticker = soup_of(box((0, 0, 0), (0.03, 0.015, 0.0002)))
    assert len(edges.find(sticker, np.ones(12, bool), np.zeros(12, bool), np.zeros(24, bool)).groove) == 0
    lamp = soup_of(box((0, 0, 0), (0.03, 0.015, 0.015)))
    assert len(edges.find(lamp, np.ones(12, bool), np.zeros(12, bool), np.ones(24, bool)).groove) == 0


def test_only_bricks_bars_and_housings_have_lines() -> None:
    both = soup_of(box((0, 0, 0), (0.03, 0.015, 0.015)), box((0.1, 0, 0), (0.13, 0.015, 0.015)))
    both.colours, both.colour = ["ft_red", "router_white"], np.repeat([0, 1], len(both.points) // 2).astype(both.colour.dtype)
    dull = {"transmission": 0.0, "emissive": [0, 0, 0]}
    assert light.without_lines(both, {"ft_red": dull, "router_white": dull}).tolist() == [False] * 24 + [True] * 24
    assert light.without_lines(both, {"ft_red": {**dull, "transmission": 1.0}, "router_white": dull}).all()
    both.colours = ["ft_black_belt", "ft_black"]
    assert light.without_lines(both, dict.fromkeys(both.colours, dull)).tolist() == [True] * 24 + [False] * 24


def test_what_the_palette_says_about_surfaces_reaches_the_page() -> None:
    """kit.py runs in Blender only, so its text is read."""
    tree = ast.parse((Path(__file__).parents[1] / "assets/factory_24v/kit.py").read_text())
    tables = {node.targets[0].id: node.value for node in tree.body if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
    assert [key.value for key in tables["FINISHES"].keys] == list(soups.FINISHES)
    palette = {key.value for node in tree.body if isinstance(node, ast.AnnAssign) and node.target.id == "PALETTE" for key in node.value.keys}
    for table in tables["FINISHES"].values:
        assert set(ast.literal_eval(tables[table.id])) <= palette


def test_lines_follow_their_vertices_when_the_soup_loses_what_nobody_sees() -> None:
    two = soup_of(box((0, 0, 0), (0.03, 0.015, 0.015)), box((0.03, 0, 0), (0.06, 0.015, 0.015)))
    seen = ~faces_at(two, 0, 0.03)
    found = edges.find(two, seen, np.zeros(24, bool), np.zeros(48, bool))
    left, where = soups.two_sided(two, seen, np.zeros(24, bool))
    moved = found.moved(where)
    assert len(moved.groove) == len(found.groove)
    assert np.allclose(left.points[moved.one], two.points[found.one])
    assert np.allclose(left.normals[moved.other], two.normals[found.other])


def test_a_brick_that_is_inside_out_has_its_lines_too() -> None:
    points, normals, faces = box((0, 0, 0), (0.03, 0.015, 0.015))
    wrong = soup_of((points, -normals, faces[:, ::-1]))
    found = edges.find(wrong, np.zeros(12, bool), np.ones(12, bool), np.zeros(24, bool))
    assert len(found.groove) == 12 and not found.groove.any()
    right, where = soups.two_sided(wrong, np.zeros(12, bool), np.ones(12, bool))
    moved = found.moved(where)
    middle = right.points.mean(0)
    assert ((right.points[moved.one] - middle) * right.normals[moved.one] > -1e-9).all()


def test_a_part_file_holds_every_mesh_with_its_lines(tmp_path: Path) -> None:
    both = soup_of(box((0, 0, 0), (0.03, 0.015, 0.015)), box((0.1, 0, 0), (0.13, 0.015, 0.015)))
    both.mesh[24:] = 1
    both.meshes = [{"holder": "arm", "part": "one", "station": "HBW", "kind": "plain"}, {"holder": "arm", "part": "one", "station": "MPO", "kind": "plain"}]
    lines = edges.find(both, np.ones(24, bool), np.zeros(24, bool), np.zeros(48, bool))
    arm = soups.Node("arm", "one", None, np.eye(4), {})
    looks = {"red": {"colour": [0.5, 0.1, 0.1], "metallic": 0.0, "roughness": 0.4, "emissive": [0, 0, 0], "emission": 1.0, "transmission": 0.0, **soups.FINISHES}}
    attributes = {name: np.full((48, 4), 7, np.uint8) for name in ("_LIGHT", "_MORE", "_LAMP")}
    web.write_part(tmp_path, "one", both, {"arm": arm}, {"arm": np.eye(4)}, looks, np.zeros(2, bool), attributes, lines)
    made = json.loads((tmp_path / "one.json").read_text())
    meshes = {node["name"]: node["mesh"] for node in made["nodes"] if "mesh" in node}
    assert set(meshes) == {"plain_of_arm_HBW", "edges_plain_of_arm_HBW", "plain_of_arm_MPO", "edges_plain_of_arm_MPO"}
    assert [material["name"] for material in made["materials"]] == ["plain"]
    data = (tmp_path / "one.bytes").read_bytes()
    line = meshes["edges_plain_of_arm_MPO"]
    ends, other = line["indices"], line["attributes"]["_OTHER"]
    assert line["lines"] and ends["count"] == 24
    assert np.frombuffer(data, np.uint16, 24, ends["start"]).max() < other["count"]
    sides = np.frombuffer(data, np.int8, 3 * other["count"], other["start"]).reshape(-1, 3)
    assert (np.abs(sides).sum(1) == 127).all()


def test_blender_and_the_page_have_the_same_curve() -> None:
    page = (Path(__file__).parents[1] / "factory_io/camera/page/tone.js").read_text()
    for name, value in {"EXPOSURE": tone.EXPOSURE, "BEND": tone.BEND, "[DEEP, DEPTH]": [tone.DEEP, tone.DEPTH], "[ROOM, SOFT]": [tone.ROOM, tone.SOFT]}.items():
        assert f"const {name} = {value};" in page
    shown = np.linspace(0.01, 0.95, 20)
    assert tone.developed(tone.undeveloped(shown)) == pytest.approx(shown, abs=1e-6)
