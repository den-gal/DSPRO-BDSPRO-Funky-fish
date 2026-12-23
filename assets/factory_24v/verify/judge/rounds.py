"""Blind rounds: judges say how close the pictures of each candidate come to the photos (docs/factory_model/verify.md).

    uv run --group model python assets/factory_24v/verify/judge/rounds.py WORK make ROUND --candidates old,new --refs photo_01,photo_02
    uv run --group model python assets/factory_24v/verify/judge/rounds.py WORK judge ROUND [--use NAME] [--notes]
    uv run --group model python assets/factory_24v/verify/judge/rounds.py WORK score ROUND [--notes]
    uv run --group model python assets/factory_24v/verify/judge/rounds.py WORK sheet OUT.jpg --candidates old,new --refs photo_01

WORK is the folder of pictures.py. make writes WORK/rounds/ROUND/judge_N/trial_NN/{real,A,B,..}.jpg. Which letter is which candidate
is only in WORK/keys/ROUND.json, and differs from trial to trial. judge starts the program of judge.toml, claude -p for example, on
each folder, takes its scores.json and prints the table. A person, or an agent started by hand, can judge as well: give them their
folder and JUDGE.md, nothing else. score prints the table again. sheet puts photo and candidates side by side.
"""

import argparse
import itertools
import json
import os
import random
import shutil
import subprocess
import tempfile
import tomllib
from collections import defaultdict
from collections.abc import Collection
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ASPECTS = ("shapes", "colours", "light", "likeness")
# Laid over the background of every picture, the photo too: the model stands alone, without the room.
GREY = 188
# A judge's eyes shrink larger pictures by means out of our hands. Small ones are shown up to 2.5 times larger.
LONGEST, WANTED, LARGER = 1500, 1100, 2.5


def read(path: Path, how: int = cv2.IMREAD_COLOR) -> np.ndarray:
    picture = cv2.imread(str(path), how)
    if picture is None:
        raise SystemExit(f"rounds: {path} is missing; pictures.py makes it")
    return picture


def without_room(work: Path, ref: str, names: list[str], below: int) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """The photo ("real") and the candidates with an even background, and where the model is. The outline is that of all
    candidates together, so what one of them has too much or too little stays to be seen. below: rows above it are left out."""
    outline = np.max([read(work / name / f"{ref}_mask.png", cv2.IMREAD_GRAYSCALE) for name in names], axis=0) > 100
    outline[:below] = False
    grow = 2 * max(3, outline.shape[1] // 300) + 1
    soft = cv2.GaussianBlur(cv2.dilate(outline.astype(np.uint8), np.ones((grow, grow), np.uint8)).astype(np.float32), (0, 0), 1.0)
    soft[:below] = 0
    pictures = {name: read(work / name / f"{ref}.png") for name in ["real", *names]}
    return {name: (picture * soft[..., None] + GREY * (1 - soft[..., None])).round().astype(np.uint8) for name, picture in pictures.items()}, outline


def crops(outline: np.ndarray) -> dict[str, tuple[int, int, int, int]]:
    """The whole model, and of a net of 3 x 2 tiles over it those that it fills at least half: by a rule, so that nobody
    picks the places where a candidate looks good. A small picture comes whole only."""
    height, width = outline.shape
    rows, columns, pad = np.flatnonzero(outline.mean(1) > 0.01), np.flatnonzero(outline.mean(0) > 0.01), width // 80
    x0, x1, y0, y1 = max(columns[0] - pad, 0), min(columns[-1] + pad, width), max(rows[0] - pad, 0), min(rows[-1] + pad, height)
    found = {"whole": (int(x0), int(y0), int(x1), int(y1))}
    if width >= 1000:
        w, h = (x1 - x0) / 3, (y1 - y0) / 2
        for r, c in itertools.product(range(2), range(3)):
            # A tenth wider on each side, so that nothing is seen only cut in two.
            box = tuple(int(v) for v in (max(x0 + (c - 0.1) * w, x0), max(y0 + (r - 0.1) * h, y0), min(x0 + (c + 1.1) * w, x1), min(y0 + (r + 1.1) * h, y1)))
            if outline[box[1] : box[3], box[0] : box[2]].mean() >= 0.5:
                found[f"tile_{r + 1}{c + 1}"] = box
    return found


def look_alike(files: list[Path]) -> None:
    """All files get one size and one date: a list of them would say which letters are one candidate, for each has its own amount of
    detail. What follows the end of a JPEG is ignored."""
    size = max(file.stat().st_size for file in files)
    for file in files:
        with file.open("ab") as out:
            out.write(bytes(size - file.stat().st_size))
        os.utime(file, (0, 0))


def make(args: argparse.Namespace) -> None:
    names, below = args.candidates.split(","), {ref: int(row) for ref, row in (item.split("=") for item in args.below)}
    out = args.work / "rounds" / args.round
    if any(out.glob("judge_*/scores.json")):
        raise SystemExit(f"rounds: judges have answered in {out}; take another name for a new round")
    shutil.rmtree(out, ignore_errors=True)
    pictures, trials = {}, []
    for ref in args.refs.split(","):
        shown, outline = without_room(args.work, ref, names, below.get(ref, 0))
        pictures[ref] = shown
        trials += [(ref, crop, box) for crop, box in crops(outline).items()]
    key = {}
    for judge in range(1, args.judges + 1):
        chance = random.Random(1000 * args.seed + judge)
        # Each judge starts elsewhere in the list, so that together they see every trial about as often.
        each = args.per_judge or len(trials)
        start = (judge - 1) * each % len(trials)
        mine = (trials[start:] + trials[:start])[:each]
        chance.shuffle(mine)
        # A few come a second time with other letters: they show how steady a judge is.
        mine += chance.sample(mine[: max(len(mine) - 3, 1)], min(args.repeat, max(len(mine) - 3, 1)))
        for number, (ref, crop, (x0, y0, x1, y1)) in enumerate(mine, 1):
            folder = out / f"judge_{judge}" / f"trial_{number:02d}"
            folder.mkdir(parents=True)
            letters = dict(zip(map(chr, itertools.count(65)), chance.sample(names, len(names)), strict=False))
            # A little less on each side, another time another little: else two trials would be the same picture to the last pixel.
            left, top, right, low = (chance.randrange(1, max((x1 - x0) // 60, 2)) for _ in range(4))
            for label, name in {"real": "real", **letters}.items():
                piece = pictures[ref][name][y0 + top : y1 - low, x0 + left : x1 - right]
                zoom = min(LONGEST / max(piece.shape[:2]), LARGER, max(1.0, WANTED / max(piece.shape[:2])))
                piece = cv2.resize(piece, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_AREA if zoom < 1 else cv2.INTER_CUBIC)
                cv2.imwrite(str(folder / f"{label}.jpg"), piece, [cv2.IMWRITE_JPEG_QUALITY, 95])
            key[f"judge_{judge}/trial_{number:02d}"] = {"ref": ref, "crop": crop, "letters": letters}
    look_alike(sorted(out.rglob("*.jpg")))
    (args.work / "keys").mkdir(exist_ok=True)
    (args.work / "keys" / f"{args.round}.json").write_text(json.dumps({"candidates": names, "trials": key}, indent=1))
    print(f"{len(trials)} different trials, {len(key)} in all, dealt to {args.judges}, in {out}")


def chosen(config: Path, name: str | None) -> dict:
    """The judge of this name in judge.toml, or the one in use. What its table does not say, the top of the file says for all."""
    said = tomllib.loads(config.read_text())
    name, judges = name or said["use"], [key for key, value in said.items() if isinstance(value, dict)]
    if name not in judges:
        raise SystemExit(f"rounds: {config} has no judge {name!r}, only {', '.join(judges)}")
    return {**said, **said[name]}


def filled(text: str, words: dict[str, str]) -> str:
    # Not str.format: a command may have braces of its own.
    for word, value in words.items():
        text = text.replace(f"{{{word}}}", value)
    return text


def ask(by: dict, trials: list[Path]) -> dict:
    """Starts the program once for these trials. Returns what it wrote, also when it did not get through."""
    words = {"model": by["model"], "trials": ", ".join(trial.name for trial in trials),
             "pictures": ", ".join(sorted((file.name for file in trials[0].iterdir()), key=lambda name: (name != "real.jpg", name)))}
    words["prompt"] = filled(by["prompt"], words).strip()
    command = [filled(part, words) for part in by["command"]]
    # Not inside WORK: the key to the letters is there, and the path may say what the round is about.
    with tempfile.TemporaryDirectory(prefix="judge_") as place:
        here = Path(place)
        shutil.copyfile(HERE / "JUDGE.md", here / "JUDGE.md")
        for trial in trials:
            shutil.copytree(trial, here / trial.name)
        try:
            # An input that stays open makes some programs wait for more of the question.
            code = subprocess.run(command, check=False, cwd=here, stdin=subprocess.DEVNULL, timeout=60 * by["minutes"]).returncode
            if code:
                print(f"rounds: {command[0]} ended with code {code}")
        except FileNotFoundError:
            raise SystemExit(f"rounds: {command[0]} is not installed; judge.toml says what is started") from None
        except subprocess.TimeoutExpired:
            print(f"rounds: {command[0]} was stopped after {by['minutes']} minutes")
        try:
            return dict(json.loads((here / "scores.json").read_text()))
        except (FileNotFoundError, TypeError, ValueError) as error:
            print(f"rounds: no scores.json that can be read: {error}")
            return {}


def fault(answer: object, letters: Collection[str]) -> str:
    """What is wrong with the answer to one trial, or nothing."""
    if not isinstance(answer, dict):
        return "no answer"
    ranking = answer.get("ranking")
    if not isinstance(ranking, list) or sorted(map(str, ranking)) != sorted(letters):
        return f"the ranking {ranking} does not have every letter once"
    for letter, aspect in itertools.product(sorted(letters), ASPECTS):
        marks, most = answer.get(letter), 100 if aspect == "likeness" else 10
        mark = marks.get(aspect) if isinstance(marks, dict) else None
        if not isinstance(mark, int | float) or not 0 <= mark <= most:
            return f"{letter} has no {aspect} from 0 to {most}"
    return "" if isinstance(answer.get("notes", {}), dict) else "the notes are not one for each letter"


def judge(args: argparse.Namespace) -> None:
    by, open_ones = chosen(args.config, args.use), 0
    known = json.loads((args.work / "keys" / f"{args.round}.json").read_text())["trials"]
    for folder in sorted((args.work / "rounds" / args.round).glob("judge_*")):
        file = folder / "scores.json"
        done = json.loads(file.read_text()) if file.exists() else {}
        left = [trial for trial in sorted(folder.glob("trial_*")) if trial.name not in done]
        if not left:
            continue
        print(f"{folder.name}: {by['model']} judges {len(left)} trials", flush=True)
        given = ask(by, left)
        for trial in (trial.name for trial in left):
            wrong = fault(given.get(trial), known[f"{folder.name}/{trial}"]["letters"])
            if not wrong:
                done[trial] = {**given[trial], "by": by["model"]}
            elif trial in given:
                print(f"rounds: {folder.name}/{trial}: {wrong}")
            open_ones += bool(wrong)
        if done:
            file.write_text(json.dumps(done, indent=1))
    if open_ones:
        raise SystemExit(f"rounds: {open_ones} of {len(known)} trials have no answer; the same command asks for those only")
    score(args)


def strengths(wins: np.ndarray) -> np.ndarray:
    """Bradley and Terry: how strong each is, so that the chance to win a pair is s_i / (s_i + s_j). As points of a chess rating."""
    others = 1 - np.eye(len(wins))
    # Half a win and half a loss against everyone, or one that always wins would be infinitely strong.
    games, wins = wins + wins.T + others, wins + 0.5 * others
    strength = np.ones(len(wins))
    for _ in range(500):
        strength = wins.sum(1) / (games / (strength[:, None] + strength[None, :])).sum(1)
        strength /= np.exp(np.log(strength).mean())
    return 400 * np.log10(strength)


def answers(work: Path, name: str) -> tuple[list[str], list[dict], list[tuple[dict, dict]]]:
    """The candidates, one row for each trial of each judge, and the pairs that a judge saw twice."""
    known = json.loads((work / "keys" / f"{name}.json").read_text())
    rows, repeats, seen = [], [], {}
    for file in sorted((work / "rounds" / name).glob("judge_*/scores.json")):
        for trial, answer in sorted(json.loads(file.read_text()).items()):
            where = known["trials"][f"{file.parent.name}/{trial}"]
            letters = where["letters"]
            if wrong := fault(answer, letters):
                raise SystemExit(f"rounds: {file}, {trial}: {wrong}")
            row = {"judge": file.parent.name, "by": answer.get("by"), "ref": where["ref"], "crop": where["crop"],
                   "place": {letters[letter]: i + 1 for i, letter in enumerate(answer["ranking"])},
                   "notes": {name: answer.get("notes", {}).get(letter, "") for letter, name in letters.items()},
                   "marks": {name: {aspect: float(answer[letter][aspect]) for aspect in ASPECTS} for letter, name in letters.items()}}
            first = seen.setdefault((row["judge"], row["ref"], row["crop"]), row)
            if first is row:
                rows.append(row)
            else:
                repeats.append((first, row))
    if not rows:
        raise SystemExit("rounds: no answers yet")
    return known["candidates"], rows, repeats


def score(args: argparse.Namespace) -> None:
    names, rows, repeats = answers(args.work, args.round)
    wins = np.zeros((len(names), len(names)))
    for row, (a, b) in itertools.product(rows, itertools.permutations(range(len(names)), 2)):
        wins[a, b] += row["place"][names[a]] < row["place"][names[b]]
    rating = strengths(wins)
    marks = {name: {aspect: np.array([row["marks"][name][aspect] for row in rows]) for aspect in ASPECTS} for name in names}
    likeness = {name: marks[name]["likeness"] for name in names}
    # The trials of one picture hang together, so whole pictures are drawn anew for the range, not single trials.
    refs, chance = sorted({row["ref"] for row in rows}), np.random.default_rng(1)
    of_ref = {ref: [i for i, row in enumerate(rows) if row["ref"] == ref] for ref in refs}
    draws = [np.concatenate([of_ref[ref] for ref in chance.choice(refs, len(refs))]) for _ in range(2000)]
    order = sorted(names, key=lambda name: -likeness[name].mean())
    judges, models = len({row["judge"] for row in rows}), ", ".join(sorted({row["by"] for row in rows if row["by"]}))
    print(f"{args.round}: {len(rows)} trials of {judges} judge{'s' * (judges > 1)}{f' ({models})' if models else ''}, {len(refs)} pictures\n")
    print("| Candidate | Likeness 0 to 100 | 95 % range | Shapes | Colours | Light | First places | Pairs won | Rating |\n|---|---|---|---|---|---|---|---|---|")
    for name in order:
        i = names.index(name)
        low, high = np.percentile([likeness[name][draw].mean() for draw in draws], [2.5, 97.5])
        first, pairs = np.mean([row["place"][name] == 1 for row in rows]), wins[i].sum() / max(wins[i].sum() + wins[:, i].sum(), 1)
        aspects = " | ".join(f"{marks[name][aspect].mean():.1f}" for aspect in ASPECTS[:3])
        print(f"| {name} | {likeness[name].mean():.1f} | {low:.0f} to {high:.0f} | {aspects} | {100 * first:.0f} % | {100 * pairs:.0f} % | {rating[i]:+.0f} |")
    print("\n| Picture | " + " | ".join(order) + " |\n|---|" + "---|" * len(order))
    for ref in refs:
        print(f"| {ref} | " + " | ".join(f"{likeness[name][of_ref[ref]].mean():.0f}" for name in order) + " |")
    if len(order) > 1:
        gap = likeness[order[0]] - likeness[order[1]]
        low, high = np.percentile([gap[draw].mean() for draw in draws], [2.5, 97.5])
        ahead = np.mean([row["place"][order[0]] < row["place"][order[1]] for row in rows])
        print(f"\n{order[0]} against {order[1]}: {gap.mean():+.1f} points, 95 % range {low:+.1f} to {high:+.1f}; closer in {100 * ahead:.0f} % of the trials")
    if repeats:
        off = [abs(one["marks"][name]["likeness"] - two["marks"][name]["likeness"]) for one, two in repeats for name in names]
        same = [(one["place"][a] < one["place"][b]) == (two["place"][a] < two["place"][b]) for one, two in repeats for a, b in itertools.combinations(names, 2)]
        print(f"Seen twice by the same judge ({len(repeats)} trials): likeness differs by {np.mean(off):.1f} points, {100 * np.mean(same):.0f} % of the pairs in the same order")
    if judges == 1:
        print("One judge: trust the order, not the height. Another judge may give everything up to 8 points more or less (verify.md).")
    if args.notes:
        notes = defaultdict(list)
        for row, name in itertools.product(rows, names):
            notes[name].append(f"- {row['ref']} {row['crop']} ({row['marks'][name]['likeness']:.0f}): {row['notes'][name]}")
        for name in order:
            print(f"\n## {name}\n\n" + "\n".join(notes[name]))


def sheet(args: argparse.Namespace) -> None:
    """One row for each crop of each picture: the photo, then the candidates."""
    names, below, rows = args.candidates.split(","), {ref: int(row) for ref, row in (item.split("=") for item in args.below)}, []
    for ref in args.refs.split(","):
        shown, outline = without_room(args.work, ref, names, below.get(ref, 0))
        for crop, (x0, y0, x1, y1) in crops(outline).items():
            size = args.width, round(args.width * (y1 - y0) / (x1 - x0))
            cells = []
            for name in ["real", *names]:
                cell = cv2.resize(shown[name][y0:y1, x0:x1], size, interpolation=cv2.INTER_AREA if x1 - x0 > args.width else cv2.INTER_CUBIC)
                for shade, thick in ((0, 5), (255, 2)):
                    cv2.putText(cell, f"{'photo' if name == 'real' else name}  {ref} {crop}", (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (shade,) * 3, thick, cv2.LINE_AA)
                cells.append(cv2.copyMakeBorder(cell, 0, 8, 0, 8, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
            rows.append(np.hstack(cells))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(args.out), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(args.out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("work", type=Path)
    steps = parser.add_subparsers(required=True)
    made, judged, scored, side_by_side = (steps.add_parser(name) for name in ("make", "judge", "score", "sheet"))
    for step in (made, judged, scored):
        step.add_argument("round")
    side_by_side.add_argument("out", type=Path)
    for step in (made, side_by_side):
        step.add_argument("--candidates", required=True)
        step.add_argument("--refs", required=True)
        step.add_argument("--below", action="append", default=[], metavar="REF=ROW", help="leave out the rows above ROW: people")
    made.add_argument("--judges", type=int, default=1)
    made.add_argument("--per-judge", type=int, default=0, help="trials for each judge (default: all)")
    made.add_argument("--repeat", type=int, default=2)
    made.add_argument("--seed", type=int, default=1)
    judged.add_argument("--config", type=Path, default=HERE / "judge.toml")
    judged.add_argument("--use", metavar="NAME", help="a judge of the config other than the one in use there")
    for step in (judged, scored):
        step.add_argument("--notes", action="store_true")
    side_by_side.add_argument("--width", type=int, default=900, help="of one picture, px")
    for step, run in ((made, make), (judged, judge), (scored, score), (side_by_side, sheet)):
        step.set_defaults(run=run)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
