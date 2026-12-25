import tempfile
from pathlib import Path

from ..download import fetch
from . import office

VERSION = "0.2.0"
FILE = f"siyaq-{VERSION}.oxt"
LINK = f"https://github.com/bilarabiya/siyaq/releases/download/v{VERSION}/{FILE}"
CHECKSUM = "18c32ce507d85ff5271518050ba9c08e409226109841ac7d71aec1961f8c31ad"
OFFICE = "io.github.bilarabiya.siyaq"

ARABIC = "سياق: يجد الكلمة الصحيحة في غير مكانها، في لايبر أوفيس"
ENGLISH = "Sentence: finds real words in the wrong place, in LibreOffice"
SIZE = 13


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
