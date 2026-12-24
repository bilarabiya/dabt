import os
from pathlib import Path

from ..download import Failed, fetch
from ..system import data_home, has
from . import ready

VERSION = "0.9.3-1"
FILE = f"st-arabic-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/st-arabic/releases/download/{VERSION}/{FILE}"
CHECKSUM = "10ac7230f9c4af1fa7796a3d4ba0205fe04da8eeacd74035407f3e55faabbab2"

ARABIC = "طرفية: طرفية تعرض العربية متصلة ومرتبة، بجانب طرفيتك"
ENGLISH = "Terminal: a terminal that joins and orders Arabic, beside the one you have"
SIZE = 1


def fits():
    return ready.intel() and ready.glibc((2, 34))


def command():
    return ready.command("st-arabic")


def present():
    return has("st-arabic") or os.path.lexists(command())


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    files = ready.unpack(data)
    program = ready.place(record, "st-arabic", files, "fonts/", "terminfo/", "st-arabic.desktop") / "st-arabic"
    if not ready.starts(program, "-v", says="0.9.3"):
        raise Failed("تنقص نظامك مكتبة تحتاجها الطرفية: libX11 أو fontconfig أو freetype", "Your system is missing a library that the terminal needs: libX11, fontconfig or freetype")
    ready.font(record, files)
    for name in ("s/st", "s/st-256color"):
        record.file(Path.home() / ".terminfo" / name, files["terminfo/" + name][0])
    quoted = '"' + "".join("\\" + c if c in '"`$\\' else c for c in str(program)).replace("\\", "\\\\").replace("%", "%%") + '"'
    entry = files["st-arabic.desktop"][0].decode().replace("Exec=st-arabic", "Exec=" + quoted)
    record.file(data_home() / "applications/st-arabic.desktop", entry.encode())
    record.link(command(), program)
    typed = ready.typed("st-arabic")
    return [(f"افتحها من قائمة البرامج باسم «طرفية عربية»، أو اكتب: {typed}", f"Open it from the applications menu as st-arabic, or type: {typed}")]
