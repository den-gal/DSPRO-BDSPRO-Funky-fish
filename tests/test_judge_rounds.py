"""The blind rounds in which judges compare pictures of the model with photos (assets/factory_24v/verify/judge/rounds.py)."""

import json
import sys
from argparse import Namespace
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="needs numpy: uv sync --group model")
cv2 = pytest.importorskip("cv2", reason="needs OpenCV: uv sync --group model")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets" / "factory_24v" / "verify" / "judge"))
import pictures
import rounds

REFS, NAMES = ("photo_01", "frame_17"), ("plain", "rough")


@pytest.fixture
def work(tmp_path: Path) -> Path:
    """Two pictures, a large one and a small one, of two candidates: one is much easier to compress than the other."""
    chance = np.random.default_rng(1)
    for ref, size in zip(REFS, ((900, 1200), (240, 320)), strict=True):
        mask = np.zeros(size, np.uint8)
        mask[size[0] // 5 :, size[1] // 10 : -size[1] // 10] = 255
        for name in ("real", *NAMES):
            folder = tmp_path / name
            folder.mkdir(exist_ok=True)
            picture = np.full((*size, 3), 90, np.uint8)
            if name == "rough":
                picture = chance.integers(0, 255, (*size, 3), np.uint8)
            cv2.imwrite(str(folder / f"{ref}.png"), picture)
            if name != "real":
                cv2.imwrite(str(folder / f"{ref}_mask.png"), mask)
    return tmp_path


def dealt(work: Path, **more: object) -> Path:
    rounds.make(Namespace(**{"work": work, "round": "r", "candidates": ",".join(NAMES), "refs": ",".join(REFS), "below": [], "judges": 3, "per_judge": 0, "repeat": 1, "seed": 1, **more}))
    return work / "rounds" / "r"


def test_nothing_but_the_pictures_says_which_candidate_a_letter_is(work: Path) -> None:
    files = sorted(dealt(work).rglob("*.*"))
    assert {file.name for file in files} == {"real.jpg", "A.jpg", "B.jpg"}
    assert len({file.stat().st_size for file in files}) == 1 and len({file.stat().st_mtime for file in files}) == 1
    assert all(cv2.imread(str(file)) is not None for file in files)
    # Each letter is each candidate now and then.
    letters = [trial["letters"]["A"] for trial in json.loads((work / "keys" / "r.json").read_text())["trials"].values()]
    assert set(letters) == set(NAMES)


def test_what_is_not_the_model_is_grey_in_the_photo_too(work: Path) -> None:
    shown, outline = rounds.without_room(work, "photo_01", list(NAMES), below=300)
    assert not outline[:300].any() and outline[400:].any()
    assert all((picture[:290] == rounds.GREY).all() for picture in shown.values())
    assert (shown["real"][600, 600] == 90).all()


def test_the_candidate_that_the_judges_prefer_comes_first_in_the_table(work: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = dealt(work)
    trials = json.loads((work / "keys" / "r.json").read_text())["trials"]
    for judge in folder.iterdir():
        answers = {}
        for trial in judge.iterdir():
            letters = trials[f"{judge.name}/{trial.name}"]["letters"]
            marks = {letter: dict.fromkeys(rounds.ASPECTS, 60 if name == "rough" else 40) for letter, name in letters.items()}
            answers[trial.name] = {**marks, "ranking": sorted(letters, key=lambda letter, of=letters: of[letter] != "rough"), "notes": {}}
        (judge / "scores.json").write_text(json.dumps(answers))
    capsys.readouterr()
    rounds.score(Namespace(work=work, round="r", notes=False))
    table = capsys.readouterr().out
    rows = [line for line in table.splitlines() if line.startswith(("| rough", "| plain"))]
    assert rows[0].startswith("| rough | 60.0 |") and "| 100 % | 100 % |" in rows[0]
    assert rows[1].startswith("| plain | 40.0 |") and "| 0 % | 0 % |" in rows[1]
    # What a judge saw twice shows how steady they are; it does not count twice.
    assert "Seen twice by the same judge (3 trials)" in table


def test_a_round_with_answers_is_not_overwritten(work: Path) -> None:
    answers = dealt(work) / "judge_2" / "scores.json"
    dealt(work)
    answers.write_text("{}")
    with pytest.raises(SystemExit, match="another name"):
        dealt(work)
    assert answers.exists()


def test_a_ranking_without_every_letter_is_an_error(work: Path) -> None:
    judge = dealt(work) / "judge_1"
    (judge / "scores.json").write_text(json.dumps({"trial_01": {"ranking": ["A"], "A": {}, "B": {}}}))
    with pytest.raises(SystemExit, match="every letter once"):
        rounds.answers(work, "r")


def test_a_frame_of_the_pan_tilt_camera_shows_the_factory_offline() -> None:
    _, _, view = pictures.through("frame_20")
    # The red lamp is dark in all of them, and the picture beside it gets the look of that camera.
    assert (view["online"], view["station"]) == (False, True)
