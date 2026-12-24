import tempfile
from pathlib import Path

from ..download import fetch
from . import office

VERSION = "0.1.0"
FILE = "siyaq-0.1.0.oxt"
LINK = "https://github.com/bilarabiya/siyaq/releases/download/v0.1.0/" + FILE
CHECKSUM = "211007ba7fe1f0f8fc7a2162185daba98c3e989d5bc77ae524c1ddfb2ae6fcda"
OFFICE = "io.github.bilarabiya.siyaq"

ARABIC = "سياق: يجد الكلمة الصحيحة في غير مكانها، في لايبر أوفيس"
ENGLISH = "Sentence: finds real words in the wrong place, in LibreOffice"
SIZE = 5


def fits():
    return office.tool() is not None


def present():
    return office.installed(OFFICE)


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    with tempfile.TemporaryDirectory(prefix="dabt-") as place:
        path = Path(place) / FILE
        path.write_bytes(data)
        office.add(record, OFFICE, path, python=True)
    return [("أعد تشغيل لايبر أوفيس", "Restart LibreOffice")]
