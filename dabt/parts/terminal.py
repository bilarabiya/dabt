import io
import os
import platform
import subprocess
import tarfile
from pathlib import Path

from ..download import Failed, fetch
from ..system import data_home, has, run

VERSION = "0.9.3-1"
FILE = f"st-arabic-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/st-arabic/releases/download/{VERSION}/{FILE}"
CHECKSUM = "10ac7230f9c4af1fa7796a3d4ba0205fe04da8eeacd74035407f3e55faabbab2"
FONT = "Kawkab Mono"
OLDEST = (2, 34)

ARABIC = "طرفية: طرفية تعرض العربية متصلة ومرتبة، بجانب طرفيتك"
ENGLISH = "Terminal: a terminal that joins and orders Arabic, beside the one you have"
SIZE = 1


def fits():
    library, version = platform.libc_ver()
    if platform.machine() != "x86_64" or library != "glibc":
        return False
    return tuple(int(n) for n in version.split(".")[:2] if n.isdigit()) >= OLDEST


def command():
    return Path.home() / ".local/bin/st-arabic"


def present():
    return has("st-arabic") or os.path.lexists(command())


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def unpack(data):
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as packed:
        return {member.name.partition("/")[2]: packed.extractfile(member).read() for member in packed if member.isfile()}


def starts(program):
    try:
        done = subprocess.run([str(program), "-v"], capture_output=True, stdin=subprocess.DEVNULL, timeout=20, cwd="/")
    except (OSError, subprocess.TimeoutExpired):
        return False
    return b"0.9.3" in done.stdout + done.stderr


def add(record, data):
    files = unpack(data)
    folder = data_home() / "dabt/st-arabic"
    if folder.exists():
        raise Failed(f"المجلد موجود من قبل: {folder}", f"This folder already exists: {folder}")
    record.tree(folder)
    for name, content in files.items():
        if name == "st-arabic" or name.startswith("licenses/"):
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    program = folder / "st-arabic"
    program.chmod(0o755)
    if not starts(program):
        raise Failed("تنقص نظامك مكتبة تحتاجها الطرفية: libX11 أو fontconfig أو freetype", "Your system is missing a library that the terminal needs: libX11, fontconfig or freetype")
    if not run("fc-list", FONT):
        for name, content in files.items():
            if name.startswith("fonts/"):
                record.file(data_home() / "fonts/kawkab-mono" / Path(name).name, content)
    for name in ("s/st", "s/st-256color"):
        record.file(Path.home() / ".terminfo" / name, files["terminfo/" + name])
    quoted = '"' + "".join("\\" + c if c in '"`$\\' else c for c in str(program)).replace("\\", "\\\\").replace("%", "%%") + '"'
    entry = files["st-arabic.desktop"].decode().replace("Exec=st-arabic", "Exec=" + quoted)
    record.file(data_home() / "applications/st-arabic.desktop", entry.encode())
    record.link(command(), program)
    typed = "st-arabic" if str(command().parent) in os.environ.get("PATH", "").split(":") else str(command())
    return [(f"افتحها من قائمة البرامج باسم «طرفية عربية»، أو اكتب: {typed}", f"Open it from the applications menu as st-arabic, or type: {typed}")]
