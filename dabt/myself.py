import os
import re
import subprocess
import sys
from pathlib import Path

from . import VERSION
from .download import Failed, read
from .system import has

LINK = "https://github.com/bilarabiya/dabt/raw/main/dabt/__init__.py"
SOURCE = "git+https://github.com/bilarabiya/dabt"
AGAIN = "DABT_UPDATED"


def numbers(version):
    return [int(n) for n in version.split(".")]


def newer():
    found = re.search(rb'^VERSION = "(\d+(?:\.\d+)+)"$', read(LINK), re.M)
    if not found:
        raise Failed("تعذرت معرفة آخر إصدار من ضبط", "The latest version of dabt could not be read")
    latest = found[1].decode()
    return latest if numbers(latest) > numbers(VERSION) else None


def piped():
    return (Path(sys.prefix) / "pipx_metadata.json").is_file() and has("pipx")


def packaged(place=Path(__file__)):
    here = place.resolve()
    return here.is_relative_to("/usr") and not here.is_relative_to("/usr/local")


def command():
    if piped():
        return ["pipx", "upgrade", "dabt"]
    root = Path(__file__).resolve().parents[1]
    if (root / ".git").exists():
        return ["git", "-C", str(root), "pull"]
    return ["pipx", "install", "--force", SOURCE]


def upgrade():
    try:
        return subprocess.run(command(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, timeout=600).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def restart(arguments):
    os.environ[AGAIN] = "1"
    sys.stdout.flush()
    os.execv(sys.executable, [sys.executable, "-m", "dabt", *arguments])
