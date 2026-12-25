import os

from ..download import Failed, fetch
from ..system import has
from . import ready

VERSION = "0.2.0"
FILE = f"naskh-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/naskh/releases/download/v{VERSION}/{FILE}"
CHECKSUM = "c4bb6557f5e8563d78c1c5ed4cad9c721ef0902bd30427e381f271233a9d6913"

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
