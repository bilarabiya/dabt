import os

from ..download import Failed, fetch
from ..system import has
from . import ready

VERSION = "0.1.0"
FILE = f"kashf-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/kashf/releases/download/v{VERSION}/{FILE}"
CHECKSUM = "b3f399aa25f08fe32e76c7c1eb23851663d357ed74d609735f94c8919f4bbd4c"

ARABIC = "كشف: يجعل الكتب العربية المصورة قابلة للبحث والنسخ"
ENGLISH = "Kashf: makes scanned Arabic books searchable"
SIZE = 18


def fits():
    return ready.intel()


def command():
    return ready.command("kashf")


def present():
    return has("kashf") or os.path.lexists(command())


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    program = ready.place(record, "kashf", ready.unpack(data)) / "kashf"
    if not ready.starts(program, "--version", says="kashf"):
        raise Failed("تعذر تشغيل كشف على هذا النظام", "Kashf could not start on this system")
    record.link(command(), program)
    typed = ready.typed("kashf")
    return [(f"شغله هكذا: {typed} book.pdf", f"Run it like this: {typed} book.pdf")]
