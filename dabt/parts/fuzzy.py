import os

from ..download import Failed, fetch
from ..system import has
from . import ready

VERSION = "0.76.0-2"
FILE = f"qatf-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/qatf/releases/download/{VERSION}/{FILE}"
CHECKSUM = "b81ee1fa5e865c1d86a921c0be7317f7137fa14d43543c9dd18f8a5b2478f69a"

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
