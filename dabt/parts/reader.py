import os
import shlex
import shutil
from pathlib import Path

from ..download import Failed, fetch
from ..system import run
from . import ready

VERSION = "26.12.0-1"
FILE = f"poppler-arabic-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/poppler-arabic/releases/download/{VERSION}/{FILE}"
CHECKSUM = "9b4ad419410ca6dd2a5c0f73b4102abec97640ddc7c399e5c9b282a28ea1a1f8"

ARABIC = "قارئ: يجعل zathura يجد الكلمة العربية في ملفات PDF وينسخها سليمة"
ENGLISH = "Reader: makes zathura find Arabic words in PDF files and copy them correctly"
SIZE = 2
FOLDERS = ("/usr/lib", "/usr/lib64")

LAUNCHER = """#!/bin/sh
library=@library@
program=@program@
ready=yes
for part in @parts@; do
	[ -e "$part" ] || continue
	case $(LC_ALL=C LD_LIBRARY_PATH=$library ldd -r "$part" 2>&1) in
	*'undefined symbol: poppler_'* | *'not found'*) ready= ;;
	*"$library/libpoppler-glib.so.8 ("*) ;;
	*) ready= ;;
	esac
done
if [ "${1:-}" = --poppler-arabic ]; then
	[ -n "$ready" ]
	exit
fi
if [ -n "$ready" ]; then
	LD_LIBRARY_PATH="$library${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" exec "$program" "$@"
fi
text='توقف إصلاح البحث العربي بعد تحديث في النظام. شغل dabt update ليعود'
printf '%s\\n' "$text" >&2
command -v notify-send >/dev/null && notify-send "${program##*/}" "$text" 2>/dev/null
exec "$program" "$@"
"""


def command():
    return ready.command("zathura")


def theirs():
    mine = str(command().parent)
    places = [place for place in os.environ.get("PATH", "").split(":") if place and place != mine]
    return shutil.which("zathura", path=":".join(places)) if places else None


def plugins():
    found = {file.resolve() for folder in FOLDERS for pattern in ("zathura/*.so", "*/zathura/*.so") for file in Path(folder).glob(pattern)}
    return sorted(str(file) for file in found if b"libpoppler-glib.so.8" in file.read_bytes())


def fits():
    return ready.intel() and ready.glibc((2, 38)) and bool(theirs() and plugins())


def useful():
    return theirs() is not None


def present():
    return os.path.lexists(command())


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    folder = ready.place(record, "poppler-arabic", ready.unpack(data))
    launcher = folder / "zathura"
    values = {"library": shlex.quote(str(folder)), "program": shlex.quote(theirs()), "parts": " ".join(map(shlex.quote, plugins()))}
    text = LAUNCHER
    for name, value in values.items():
        text = text.replace(f"@{name}@", value)
    launcher.write_text(text, encoding="utf-8")
    launcher.chmod(0o755)
    if run(str(launcher), "--poppler-arabic") is None:
        raise Failed("المكتبة لا توافق zathura على هذا النظام", "The library does not suit zathura on this system")
    record.link(command(), launcher)
    if shutil.which("zathura") == str(command()):
        return [("أغلق zathura وافتحه من جديد، ثم ابحث كعادتك", "Close zathura and open it again, then search as usual")]
    place = command().parent
    return [(f"ضع {place} في أول PATH ليعمل، أو اكتب: {command()}", f"Put {place} first in PATH for this to work, or type: {command()}")]
