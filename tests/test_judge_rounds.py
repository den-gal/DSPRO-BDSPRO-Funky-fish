"""The blind rounds in which judges compare pictures of the model with photos (assets/factory_24v/verify/judge/rounds.py)."""

import json
import sys
import tomllib
from argparse import Namespace
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="needs numpy: uv sync --group model")
cv2 = pytest.importorskip("cv2", reason="needs OpenCV: uv sync --group model")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets" / "factory_24v" / "verify" / "judge"))
import pictures
import rounds

REFS, NAMES = ("photo_01", "frame_17"), ("plain", "rough")

# In place of the agent, and like it a program of its own. It likes the picture best whose file holds most: that is the rough one.
STAND_IN = """
import json, pathlib, sys, time
how, log, model, prompt = sys.argv[1:]
here = pathlib.Path.cwd()
files = sorted(str(file.relative_to(here)) for file in here.rglob("*.*"))
with open(log, "a") as out:
    print(json.dumps({"folder": str(here), "files": files, "prompt": prompt}), file=out)
scores = {}
for trial in sorted(here.glob("trial_*"))[: 1 if how in ("one", "slow") else None]:
    held = {file.stem: len(file.read_bytes().rstrip(bytes(1))) for file in trial.glob("?.jpg")}
    ranking = sorted(held, key=lambda letter: -held[letter])
    marks = {letter: {"shapes": 5, "colours": 5, "light": 5, "likeness": 60 - 20 * place} for place, letter in enumerate(ranking)}
    scores[trial.name] = {**marks, "ranking": ranking, "notes": {}}
if how == "careless":
    scores["trial_01"]["ranking"].pop()
    del scores["trial_02"]["A"]["light"]
    scores["trial_03"]["notes"] = "both fine"
pathlib.Path("scores.json").write_text(json.dumps(scores))
if how == "slow":
    time.sleep(60)
print("All trials judged. I am", model)
"""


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


def config(work: Path, how: str = "all", minutes: float = 1) -> Path:
    """A judge.toml that names the stand-in."""
    (work / "stand_in.py").write_text(STAND_IN)
    command = [sys.executable, str(work / "stand_in.py"), how, str(work / "log"), "{model}", "{prompt}"]
    (work / "judge.toml").write_text(f"""use = "me"\nminutes = {minutes}\nprompt = "Look at {{pictures}} in {{trials}}."\n[me]\nmodel = "stand-in-1"\ncommand = {json.dumps(command)}\n""")
    return work / "judge.toml"


def judge(work: Path, file: Path, use: str | None = None) -> None:
    rounds.judge(Namespace(work=work, round="r", config=file, use=use, notes=False))


def starts(work: Path) -> list[dict]:
    return [json.loads(line) for line in (work / "log").read_text().splitlines()]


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
            marks = {letter: {**dict.fromkeys(rounds.ASPECTS, 5), "likeness": 60 if name == "rough" else 40} for letter, name in letters.items()}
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
    assert "One judge" not in table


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


def test_two_commands_deal_a_round_and_have_it_judged_by_one_agent(work: Path, capfd: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    for words in (["make", "r", "--candidates", ",".join(NAMES), "--refs", ",".join(REFS)], ["judge", "r", "--config", str(config(work))]):
        monkeypatch.setattr(sys, "argv", ["rounds.py", str(work), *words])
        rounds.main()
    said = capfd.readouterr().out
    assert len(starts(work)) == 1 and "I am stand-in-1" in said
    # The table says whose eyes these were: the marks of two models are not the same scale.
    assert "of 1 judge (stand-in-1), 2 pictures" in said and "One judge" in said
    rows = [line for line in said.splitlines() if line.startswith(("| rough", "| plain"))]
    assert rows[0].startswith("| rough | 60.0 |") and rows[1].startswith("| plain | 40.0 |")


def test_the_agent_gets_the_rules_and_the_pictures_and_cannot_look_up_the_letters(work: Path) -> None:
    trials = sorted(trial.name for trial in dealt(work, judges=1).glob("judge_1/trial_*"))
    judge(work, config(work))
    [start] = starts(work)
    assert start["files"] == sorted(["JUDGE.md", *(f"{trial}/{name}.jpg" for trial in trials for name in ("real", "A", "B"))])
    assert start["prompt"] == f"Look at real.jpg, A.jpg, B.jpg in {', '.join(trials)}."
    # The key lies in WORK, so the agent must not be started anywhere in it. Its copy of the photos does not stay behind.
    assert not Path(start["folder"]).is_relative_to(work) and not Path(start["folder"]).exists()


def test_what_the_agent_left_out_is_asked_again_and_nothing_else(work: Path) -> None:
    trials = sorted(trial.name for trial in dealt(work, judges=1).glob("judge_1/trial_*"))
    with pytest.raises(SystemExit, match=f"{len(trials) - 1} of {len(trials)} trials"):
        judge(work, config(work, "one"))
    judge(work, config(work))
    assert [start["prompt"] for start in starts(work)] == [f"Look at real.jpg, A.jpg, B.jpg in {', '.join(asked)}." for asked in (trials, trials[1:])]


def test_an_answer_that_the_table_cannot_use_does_not_count(work: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = dealt(work, judges=1)
    with pytest.raises(SystemExit, match="3 of "):
        judge(work, config(work, "careless"))
    said = capsys.readouterr().out
    assert "trial_01: the ranking" in said and "trial_02: A has no light" in said and "trial_03: the notes" in said
    assert not {"trial_01", "trial_02", "trial_03"} & json.loads((folder / "judge_1" / "scores.json").read_text()).keys()


def test_an_agent_that_takes_too_long_is_stopped_and_what_it_wrote_counts(work: Path) -> None:
    folder = dealt(work, judges=1)
    with pytest.raises(SystemExit, match="have no answer"):
        judge(work, config(work, "slow", minutes=0.05))
    assert list(json.loads((folder / "judge_1" / "scores.json").read_text())) == ["trial_01"]


def test_a_judge_that_does_not_exist_is_named(work: Path) -> None:
    dealt(work, judges=1)
    file = config(work)
    with pytest.raises(SystemExit, match="no judge 'nobody', only me"):
        judge(work, file, use="nobody")
    file.write_text(file.read_text() + '[gone]\nmodel = "m"\ncommand = ["no-such-program", "{prompt}"]\n')
    with pytest.raises(SystemExit, match="no-such-program"):
        judge(work, file, use="gone")


def test_every_judge_in_the_repository_gets_model_and_question_and_claude_nothing_of_this_machine() -> None:
    file = rounds.HERE / "judge.toml"
    listed = [name for name, value in tomllib.loads(file.read_text()).items() if isinstance(value, dict)]
    for by in (rounds.chosen(file, name) for name in [None, *listed]):
        assert {"{model}", "{prompt}"} <= set(by["command"]) and "{trials}" in by["prompt"]
        # Without these two it reads CLAUDE.md, plugins, mail and drive of whoever starts it, and is no longer blind.
        assert by["command"][0] != "claude" or {"--safe-mode", "--restricted"} <= set(by["command"])


def test_a_frame_of_the_pan_tilt_camera_shows_the_factory_offline() -> None:
    _, _, view = pictures.through("frame_20")
    # The red lamp is dark in all of them, and the picture beside it gets the look of that camera.
    assert (view["online"], view["station"]) == (False, True)
