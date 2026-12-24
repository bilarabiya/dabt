import os
import subprocess
import sys
import tempfile
from pathlib import Path

from ..download import Failed, fetch
from ..system import data_home, families, has

VERSION = "0.1.0"
FILE = "naskh-0.1.0-py3-none-any.whl"
LINK = "https://github.com/bilarabiya/naskh/releases/download/v0.1.0/" + FILE
CHECKSUM = "fdfec6b08f544c463bcbe22175ab7ea5664f48893b8625e7a0416f19b24e59d8"
LIBRARIES = Path(__file__).with_name("pdf.txt")

ARABIC = "نسخ: يستخرج النص العربي السليم من ملفات PDF"
ENGLISH = "PDF: takes correct Arabic text out of PDF files"
SIZE = 50


def fits():
    return sys.version_info >= (3, 10)


def command():
    return Path.home() / ".local/bin/naskh"


def present():
    return has("naskh") or os.path.lexists(command())


def other():
    return None


def run(*arguments):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "PIP_", "VIRTUAL_ENV"))}
    try:
        return subprocess.run([str(a) for a in arguments], capture_output=True, stdin=subprocess.DEVNULL, timeout=900, cwd="/", env=env).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    folder = data_home() / "dabt/naskh"
    if folder.exists():
        raise Failed(f"المجلد موجود من قبل: {folder}", f"This folder already exists: {folder}")
    record.tree(folder)
    python = folder / "bin/python"
    if not run(sys.executable, "-m", "venv", folder) or not run(python, "-m", "pip", "--version"):
        if set(families()) & {"debian", "ubuntu"}:
            raise Failed("ينقص بايثون جزء منه. ثبته ثم أعد المحاولة: sudo apt install python3-venv", "Python is missing a part. Install it and try again: sudo apt install python3-venv")
        raise Failed("تعذر تجهيز مجلد بايثون", "Python could not prepare its folder")
    pip = (python, "-m", "pip", "--isolated", "install", "--quiet", "--disable-pip-version-check", "--no-deps")
    if not run(*pip, "--only-binary=:all:", "--require-hashes", "-r", LIBRARIES):
        raise Failed("تعذر تنزيل المكتبات التي يحتاجها نسخ", "The libraries that Naskh needs could not be downloaded")
    with tempfile.TemporaryDirectory(prefix="dabt-") as place:
        path = Path(place) / FILE
        path.write_bytes(data)
        if not run(*pip, "--no-index", path) or not run(folder / "bin/naskh", "--help"):
            raise Failed("تعذر تثبيت نسخ", "Naskh could not be installed")
    record.link(command(), folder / "bin/naskh")
    if str(command().parent) not in os.environ.get("PATH", "").split(":"):
        return [(f"شغله هكذا: {command()} file.pdf", f"Run it like this: {command()} file.pdf")]
    return [("شغله هكذا: naskh file.pdf", "Run it like this: naskh file.pdf")]
