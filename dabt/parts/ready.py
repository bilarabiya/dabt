import io
import os
import platform
import subprocess
import tarfile
from pathlib import Path

from ..download import Failed
from ..system import data_home, run

FONT = "Kawkab Mono"


def intel():
    return platform.system() == "Linux" and platform.machine() == "x86_64"


def glibc(oldest):
    library, version = platform.libc_ver()
    if library != "glibc":
        return False
    return tuple(int(n) for n in version.split(".")[:2] if n.isdigit()) >= oldest


def command(name):
    return Path.home() / ".local/bin" / name


def unpack(data):
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as packed:
        return {member.name.partition("/")[2]: (packed.extractfile(member).read(), member.mode) for member in packed if member.isfile()}


def place(record, name, files, *apart):
    folder = data_home() / "dabt" / name
    if folder.exists():
        raise Failed(f"المجلد موجود من قبل: {folder}", f"This folder already exists: {folder}")
    record.tree(folder)
    for file, (content, mode) in files.items():
        if not file.startswith(apart):
            path = folder / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            path.chmod(0o755 if mode & 0o100 else 0o644)
    return folder


def starts(program, *arguments, says):
    try:
        done = subprocess.run([str(program), *arguments], capture_output=True, stdin=subprocess.DEVNULL, timeout=20, cwd="/")
    except (OSError, subprocess.TimeoutExpired):
        return False
    return says.encode() in done.stdout + done.stderr


def font(record, files):
    folder = data_home() / "fonts/kawkab-mono"
    if run("fc-list", FONT) and not folder.exists():
        return
    for name, (content, _) in files.items():
        if name.startswith("fonts/"):
            record.file(folder / Path(name).name, content)


def typed(name):
    path = command(name)
    return name if str(path.parent) in os.environ.get("PATH", "").split(":") else str(path)
