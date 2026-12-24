import os
import subprocess
from glob import glob

from ..download import Failed
from ..system import families, has

PLACES = (
    "/usr/lib/libreoffice/program/unopkg",
    "/usr/lib64/libreoffice/program/unopkg",
    "/opt/libreoffice*/program/unopkg",
)

PYTHON = "sudo apt install python3-uno"


def tool():
    if has("unopkg"):
        return "unopkg"
    for place in PLACES:
        for found in sorted(glob(place), reverse=True):
            if os.access(found, os.X_OK):
                return found
    return None


def call(*arguments):
    program = tool()
    if program is None:
        return None
    try:
        done = subprocess.run([program, *arguments], capture_output=True, stdin=subprocess.DEVNULL, timeout=180, cwd="/", env={**os.environ, "LC_ALL": "C.UTF-8"})
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def installed(name):
    listed = call("list") or ""
    return any(line.split() == ["Identifier:", name] for line in listed.splitlines())


def add(record, name, path, python=False):
    if installed(name):
        return False
    record.keep({"kind": "extension", "id": name})
    if call("add", "--suppress-license", str(path)) is None or not installed(name):
        if python and set(families()) & {"debian", "ubuntu"}:
            raise Failed(f"ينقص لايبر أوفيس جزء منه. ثبته ثم أعد المحاولة: {PYTHON}", f"LibreOffice is missing a part. Install it and try again: {PYTHON}")
        raise Failed("لم يقبل لايبر أوفيس الإضافة", "LibreOffice did not accept the extension")
    return True


def remove(name):
    if tool() is None or not installed(name):
        return True
    call("remove", name)
    return not installed(name)
