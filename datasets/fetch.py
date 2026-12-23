"""Download the archives of datasets/external.json and unpack them into datasets/external/.

    uv run python -m datasets.fetch              all archives
    uv run python -m datasets.fetch manuals      one archive
    uv run python -m datasets.fetch --list

The archives are on a password-protected Nextcloud share (NEXT_CLOUD_SHARE_URL
and NEXT_CLOUD_PW in .env). An archive whose size or SHA-256 differs from the
manifest is not unpacked.
"""

import argparse
import base64
import hashlib
import json
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlsplit

import settings

MANIFEST = Path(__file__).with_name("external.json")
TARGET = Path(__file__).with_name("external")
CHUNK = 1 << 20


def file_url(share_url: str, file: str) -> str:
    """WebDAV address of a file in a public share (Nextcloud 29 and later)."""
    parts = urlsplit(share_url)
    token = parts.path.rstrip("/").rsplit("/", 1)[-1]
    if "/s/" not in parts.path or not token:
        raise ValueError("NEXT_CLOUD_SHARE_URL must look like https://HOST/s/TOKEN")
    return f"{parts.scheme}://{parts.netloc}/public.php/dav/files/{token}/{quote(file)}"


def download(url: str, password: str, to: Path) -> str:
    """Stream url into to; return the SHA-256 of what arrived."""
    login = base64.b64encode(f"anonymous:{password}".encode()).decode()
    request = urllib.request.Request(url, headers={"Authorization": f"Basic {login}"})
    digest = hashlib.sha256()
    with urllib.request.urlopen(request, timeout=60) as response, to.open("wb") as out:
        while chunk := response.read(CHUNK):
            digest.update(chunk)
            out.write(chunk)
    return digest.hexdigest()


def fetch(entry: dict, share_url: str, password: str) -> None:
    folder = TARGET / entry["name"]
    stamp = folder / ".sha256"
    if stamp.exists() and stamp.read_text().strip() == entry["sha256"]:
        print(f"{entry['name']}: already here")
        return
    TARGET.mkdir(exist_ok=True)
    part = TARGET / (Path(entry["file"]).name + ".part")
    print(f"{entry['name']}: downloading {entry['bytes'] / 1e6:.0f} MB")
    try:
        got = download(file_url(share_url, entry["file"]), password, part)
        if part.stat().st_size != entry["bytes"] or got != entry["sha256"]:
            raise RuntimeError(f"{entry['file']}: size or SHA-256 differs from the manifest (got {got}); not unpacked")
        # The stamp is written last, so a folder without it is an unpack that did not finish.
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir()
        with tarfile.open(part) as tar:
            tar.extractall(folder, filter="data")
        stamp.write_text(entry["sha256"] + "\n")
    finally:
        part.unlink(missing_ok=True)
    print(f"{entry['name']}: unpacked into {folder.relative_to(settings.REPO_ROOT)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("names", nargs="*", help="archives to fetch (default: all)")
    parser.add_argument("--list", action="store_true", help="show the archives and stop")
    args = parser.parse_args()
    archives = json.loads(MANIFEST.read_text())["archives"]
    if args.list:
        for entry in archives:
            print(f"{entry['name']:18s} {entry['bytes'] / 1e6:6.0f} MB  {entry['what']}")
        return 0
    known = {entry["name"] for entry in archives}
    if unknown := set(args.names) - known:
        parser.error(f"not in the manifest: {', '.join(sorted(unknown))}")
    share_url, password = settings.setting("NEXT_CLOUD_SHARE_URL"), settings.setting("NEXT_CLOUD_PW")
    for entry in archives:
        if not args.names or entry["name"] in args.names:
            fetch(entry, share_url, password)
    return 0


if __name__ == "__main__":
    sys.exit(main())
