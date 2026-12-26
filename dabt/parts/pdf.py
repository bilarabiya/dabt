import os

from ..download import Failed, fetch
from ..system import has
from . import ready

VERSION = "0.2.1"
FILE = f"naskh-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/naskh/releases/download/v{VERSION}/{FILE}"
CHECKSUM = "8d09d80db2b50b3357b64e85ee770151eed8ab4e4bdc41a2135983f56a45e837"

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
