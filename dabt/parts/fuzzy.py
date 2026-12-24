import os

from ..download import Failed, fetch
from ..system import has
from . import ready

VERSION = "0.76.0-3"
FILE = f"qatf-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/qatf/releases/download/{VERSION}/{FILE}"
CHECKSUM = "9b789fa9571a1fca844417b5a265c870a0bc44e7ed03320321b3e659476760b2"

ARABIC = "قطف: fzf تجد السطر العربي كيفما كتب، بجانب fzf التي عندك"
ENGLISH = "Qatf: an fzf that finds Arabic lines however they were written, beside the fzf you have"
SIZE = 2


def fits():
    return ready.intel()


def useful():
    return has("fzf")


def command():
    return ready.command("qatf")


def present():
    return has("qatf") or os.path.lexists(command())


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    program = ready.place(record, "qatf", ready.unpack(data)) / "qatf"
    if not ready.starts(program, "--version", says="arabic"):
        raise Failed("تعذر تشغيل fzf على هذا النظام", "fzf could not start on this system")
    record.link(command(), program)
    typed = ready.typed("qatf")
    return [(f"استعمله كما تستعمل fzf، بالاسم: {typed}", f"Use it as you use fzf, by this name: {typed}")]
