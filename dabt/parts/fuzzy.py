import os

from ..download import Failed, fetch
from ..system import has
from . import ready

VERSION = "0.76.0-1"
FILE = f"fzf-arabic-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/fzf-arabic/releases/download/{VERSION}/{FILE}"
CHECKSUM = "6ce2f3424e3a149933906b8f95f00821720910a55d0837ec64b74980d41c20a1"

ARABIC = "fzf: يجد السطر العربي كيفما كتب، بجانب fzf التي عندك"
ENGLISH = "fzf: finds Arabic lines however they were written, beside the fzf you have"
SIZE = 2


def fits():
    return ready.intel()


def useful():
    return has("fzf")


def command():
    return ready.command("fzf-arabic")


def present():
    return has("fzf-arabic") or os.path.lexists(command())


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    program = ready.place(record, "fzf-arabic", ready.unpack(data)) / "fzf-arabic"
    if not ready.starts(program, "--version", says="arabic"):
        raise Failed("تعذر تشغيل fzf على هذا النظام", "fzf could not start on this system")
    record.link(command(), program)
    typed = ready.typed("fzf-arabic")
    return [(f"استعملها كما تستعمل fzf، بالاسم: {typed}", f"Use it as you use fzf, by this name: {typed}")]
