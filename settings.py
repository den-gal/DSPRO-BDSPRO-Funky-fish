"""Site-specific addresses and paths, read from .env at the repo root.

Nothing here has a default: a wrong broker is worse than a missing one,
because the same code talks to the real factory or to a local replay
depending only on these values. Process environment variables win over
.env, so a single command can be pointed elsewhere without editing the file.
"""

import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent
ENV_FILE = REPO_ROOT / ".env"

load_dotenv(ENV_FILE)


# New name: the one it had before. An .env is not in git, so a rename reaches it only through its owner.
RENAMED = {"LOCAL_BROKER_URI": "MOCK_FACTORY_BROKER_URI"}


def setting(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        former = RENAMED.get(name)
        if former and os.environ.get(former):
            raise RuntimeError(f"{former} is now {name}: rename it in {ENV_FILE}")
        raise RuntimeError(
            f"{name} is not set; copy .env.example to {ENV_FILE} and fill it in"
        )
    return value


def broker_host_port(uri: str) -> tuple[str, int]:
    """Split a broker URI like tcp://192.168.0.10:1883 into host and port."""
    parts = urlsplit(uri)
    if not parts.hostname or not parts.port:
        raise ValueError(f"broker URI needs scheme, host and port: {uri!r}")
    return parts.hostname, parts.port


def factory_broker() -> tuple[str, int]:
    """Host and port of the broker the factory topics live on."""
    return broker_host_port(setting("FACTORY_BROKER_URI"))


def local_broker() -> tuple[str, int]:
    """Host and port of the local broker that stands in for the factory's.

    Everything that fabricates factory messages (replay, the virtual factory)
    publishes here and never reads FACTORY_BROKER_URI, so it works the same
    whether the consumers currently look at the real factory or at the virtual one.
    """
    return broker_host_port(setting("LOCAL_BROKER_URI"))


def real_factory_broker_host() -> str:
    """Host of the physical factory's broker.

    Kept apart from FACTORY_BROKER_URI so that tools which fabricate factory
    messages can tell the real broker from a local one and refuse it. Being
    a required setting, the check cannot be switched off by leaving it out.
    """
    return broker_host_port(setting("REAL_FACTORY_BROKER_URI"))[0]
