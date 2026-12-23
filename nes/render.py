"""Fill the ${NAME} placeholders of NES query files and print them.

NES receives a query as plain text and cannot read variables itself, so the
addresses are substituted here and the result is piped into nes-repl:

    uv run python -m nes.render nes/queries/twin_all.sql | "$NES_REPL_PATH"

Values come from .env, except NES_SINK_DIR: where a capture writes is a
property of one run, not of the site, so the caller passes it
(factory_io.record.nes_capture does, or --sink-dir here).
"""

import argparse
import re
import sys
from collections.abc import Mapping
from pathlib import Path

from settings import setting

PLACEHOLDER = re.compile(r"\$\{([A-Z][A-Z0-9_]*)\}")
SINK_DIR_PLACEHOLDER = "NES_SINK_DIR"


def render(query: str, values: Mapping[str, str] | None = None) -> str:
    """Return query with every ${NAME} replaced from values, then .env.

    A name found in neither raises, so a half-filled query is never
    submitted.
    """
    given = values or {}

    def value_of(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in given:
            return given[name]
        if name == SINK_DIR_PLACEHOLDER:
            raise RuntimeError(
                "this query writes to a file sink: pass --sink-dir, or run it "
                "through factory_io.record.nes_capture, which creates a run directory"
            )
        return setting(name)

    return PLACEHOLDER.sub(value_of, query)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("queries", nargs="+", type=Path, help="query files, printed in this order")
    parser.add_argument(
        "--sink-dir",
        type=Path,
        help="existing directory for file sinks; needed by the capture queries",
    )
    args = parser.parse_args()
    values = {}
    if args.sink_dir is not None:
        values[SINK_DIR_PLACEHOLDER] = str(args.sink_dir.resolve())
    try:
        rendered = [render(path.read_text(), values) for path in args.queries]
    except (OSError, RuntimeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    sys.stdout.write("\n".join(rendered))
    return 0


if __name__ == "__main__":
    sys.exit(main())
