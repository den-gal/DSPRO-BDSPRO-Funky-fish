"""Pack the factory page, the light parts, one timeline and all orders into one HTML file that opens from disk.

The file needs no server and no network: requests of the page are answered from data inside it.
It has no live camera position and no camera picture, so those panels are hidden.

Needs esbuild on the PATH, THREE_JS_DIR (the dev shell sets it) and the parts of optimise.sh:

    nix shell nixpkgs#esbuild -c uv run python assets/factory_24v/tools/pack_page.py \\
        assets/factory_24v/timelines/demo.json OUT.html
"""

import argparse
import base64
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CAMERA_DIR = REPO_ROOT / "factory_io" / "camera"
ASSETS = REPO_ROOT / "assets" / "factory_24v"
MODEL_DIR = REPO_ROOT / "factory_models" / "factory_24v"

ANSWER_FROM_THE_FILE = """
const FILES = window.FACTORY_FILES;
window.fetch = async (request, options) => {
  const url = decodeURIComponent(String(request.url ?? request));
  const key = Object.keys(FILES).find((name) => url.endsWith(name));
  if (!key) return new Response(null, { status: 404 });
  const bytes = Uint8Array.from(atob(FILES[key]), (c) => c.charCodeAt(0));
  const headers = { 'Content-Length': String(bytes.length) };
  return new Response(options?.method === 'HEAD' ? null : bytes, { status: 200, headers });
};
window.EventSource = class { close() {} };
"""


def bundle(three_dir: Path) -> str:
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "page.js"
        subprocess.run(
            [
                "esbuild",
                str(CAMERA_DIR / "page" / "main.js"),
                "--bundle",
                "--minify",
                "--format=esm",
                "--target=es2022",
                "--log-level=warning",
                f"--outfile={out}",
                f"--alias:three={three_dir / 'build' / 'three.module.js'}",
                f"--alias:three/addons={three_dir / 'examples' / 'jsm'}",
            ],
            check=True,
        )
        # The end tag of a script may not appear inside one.
        return out.read_text().replace("</script", "<\\/script")


def pack(timeline: Path, orders: Path, parts_dir: Path, assembly: Path, joints: Path, three_dir: Path) -> str:
    files = {
        "/factory/assembly.json": assembly.read_bytes(),
        "/factory/joints.json": joints.read_bytes(),
        "/timelines/packed.json": timeline.read_bytes(),
        "/timelines/orders.json": orders.read_bytes(),
    }
    for part in json.loads(files["/factory/assembly.json"])["parts"]:
        files["/factory/" + part["file"]] = (parts_dir / Path(part["file"]).name).read_bytes()
    # The light of the room, which no part list names.
    files["/factory/parts/light.glb"] = (parts_dir / "light.glb").read_bytes()
    data = json.dumps({name: base64.b64encode(body).decode() for name, body in files.items()})

    page = (CAMERA_DIR / "factory.html").read_text()
    page, maps = re.subn(r'<script type="importmap">.*?</script>', "", page, flags=re.DOTALL)
    script = '<script type="module" src="/page/main.js"></script>'
    if maps != 1 or page.count(script) != 1 or page.count("<body>") != 1:
        raise ValueError("factory.html no longer has the form this script expects")
    page = page.replace("<body>", '<body data-options="timeline=packed&lens=0">')
    return page.replace(
        script,
        "<style>#camera, #pose, #state { display: none !important; }</style>\n"
        f"<script>window.FACTORY_FILES = {data};</script>\n"
        f"<script>{ANSWER_FROM_THE_FILE}</script>\n"
        f'<script type="module">{bundle(three_dir)}</script>',
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("timeline", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--orders", type=Path, default=ASSETS / "timelines" / "orders.json", help="what the rack panel offers")
    parser.add_argument("--parts-dir", type=Path, default=MODEL_DIR / "parts_web", help="light parts of optimise.sh")
    parser.add_argument("--assembly", type=Path, default=ASSETS / "assembly.json")
    parser.add_argument("--joints", type=Path, default=ASSETS / "joints.json", help="joints.json of the same build")
    args = parser.parse_args()
    three_dir = Path(os.environ["THREE_JS_DIR"])
    args.out.write_text(pack(args.timeline, args.orders, args.parts_dir, args.assembly, args.joints, three_dir))
    print(f"{args.out}: {args.out.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
