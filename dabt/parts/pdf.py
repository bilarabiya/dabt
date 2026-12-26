import os

from ..download import Failed, fetch
from ..system import has
from . import ready

VERSION = "0.2.2"
FILE = f"naskh-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/naskh/releases/download/v{VERSION}/{FILE}"
CHECKSUM = "d6cc7b031e5ebef19137739f4b8e37ee12ca380e782b2057553198f2ad60f402"

ARABIC = "نسخ: يستخرج النص العربي السليم من ملفات PDF"
ENGLISH = "PDF: takes correct Arabic text out of PDF files"
SIZE = 8


def fits():
    return ready.intel()


def command():
    return ready.command("naskh")


def present():
    return has("naskh") or os.path.lexists(command())


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    program = ready.place(record, "naskh", ready.unpack(data)) / "naskh"
    if not ready.starts(program, "--version", says="naskh"):
        raise Failed("تعذر تشغيل نسخ على هذا النظام", "Naskh could not start on this system")
    record.link(command(), program)
    typed = ready.typed("naskh")
    return [(f"شغله هكذا: {typed} file.pdf", f"Run it like this: {typed} file.pdf")]
