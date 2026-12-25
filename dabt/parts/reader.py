import os
import shlex
import shutil
from pathlib import Path

from ..download import Failed, fetch
from ..system import run
from . import ready

VERSION = "26.12.0-2"
RELEASE = "26.12.0-2"
FILE = f"poppler-arabic-{RELEASE}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/poppler-arabic/releases/download/{RELEASE}/{FILE}"
CHECKSUM = "8be595fdf9bf563bca47de0977dcfe7194d0aca79090d8c1a02576b36f700cfc"

ARABIC = "قارئ: يجعل Papers و Okular و zathura تجد الكلمة العربية في ملفات PDF وتنسخها سليمة"
ENGLISH = "Reader: makes Papers, Okular and zathura find Arabic words in PDF files and copy them correctly"
SIZE = 2
FOLDERS = ("/usr/lib", "/usr/lib64")
READERS = {
    "papers": ("Papers", "papers/*/backends/*.so", ""),
    "okular": ("Okular", "qt6/plugins/okular_generators/okularGenerator_poppler.so", "libokular-arabic.so"),
    "zathura": ("zathura", "zathura/*.so", ""),
}

LAUNCHER = """#!/bin/sh
library=@library@
program=@program@
beside=@beside@
ready=yes
fits() {
	case $(LC_ALL=C LD_LIBRARY_PATH=$library ldd -r "$1" 2>&1) in
	*'undefined symbol: poppler_'* | *'not found'*) ready= ;;
	*"$2"*) ;;
	*) ready= ;;
	esac
}
for part in @parts@; do
	[ -e "$part" ] || continue
	if [ -z "$beside" ]; then
		fits "$part" "$library/libpoppler-glib.so.8 ("
	elif ! LC_ALL=C grep -q 'libOkular6Core[.]so[.][345]' "$part"; then
		ready=
	fi
done
if [ -n "$beside" ]; then
	[ -e "$beside" ] || ready=
	case $beside in *[\\ :]*) ready= ;; esac
	fits "$library/libpoppler-glib.so.8" 'libc.so.6 ('
fi
if [ "${1:-}" = --poppler-arabic ]; then
	[ -n "$ready" ]
	exit
fi
if [ -n "$ready" ] && [ -n "$beside" ]; then
	LD_PRELOAD="$beside${LD_PRELOAD:+:$LD_PRELOAD}" exec "$program" "$@"
elif [ -n "$ready" ]; then
	LD_LIBRARY_PATH="$library${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" exec "$program" "$@"
fi
text='توقف إصلاح البحث العربي بعد تحديث في النظام. شغل dabt update ليعود'
printf '%s\\n' "$text" >&2
command -v notify-send >/dev/null && notify-send "${program##*/}" "$text" 2>/dev/null
exec "$program" "$@"
"""


def command(name):
    return ready.command(name)


def theirs(name):
    mine = str(command(name).parent)
    places = [place for place in os.environ.get("PATH", "").split(":") if place and place != mine]
    return shutil.which(name, path=":".join(places)) if places else None


def plugins(name):
    _, pattern, beside = READERS[name]
    needed = b"libpoppler-qt6.so" if beside else b"libpoppler-glib.so.8"
    found = {file.resolve() for folder in FOLDERS for start in ("", "*/") for file in Path(folder).glob(start + pattern)}
    return sorted(str(file) for file in found if needed in file.read_bytes())


def readers():
    return [name for name in READERS if theirs(name) and plugins(name)]


def free():
    return [name for name in readers() if not os.path.lexists(command(name))]


def fits():
    return ready.intel() and ready.glibc((2, 38)) and bool(readers())


def useful():
    return any(theirs(name) for name in READERS)


def present():
    return bool(readers()) and not free()


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def prepare(folder, name):
    launcher, beside = folder / name, READERS[name][2]
    values = {"library": shlex.quote(str(folder)), "program": shlex.quote(theirs(name)), "parts": " ".join(map(shlex.quote, plugins(name))), "beside": shlex.quote(str(folder / beside)) if beside else "''"}
    text = LAUNCHER
    for key, value in values.items():
        text = text.replace(f"@{key}@", value)
    launcher.write_text(text, encoding="utf-8")
    launcher.chmod(0o755)
    if run(str(launcher), "--poppler-arabic") is None:
        launcher.unlink()
        return None
    return launcher


def add(record, data):
    folder = ready.place(record, "poppler-arabic", ready.unpack(data))
    names = free()
    launchers = {name: launcher for name in names if (launcher := prepare(folder, name))}
    if not launchers:
        raise Failed("المكتبة لا توافق قارئك على هذا النظام", "The library does not suit your reader on this system")
    notes = []
    for name in names:
        title = READERS[name][0]
        if name not in launchers:
            notes.append((f"المكتبة لا توافق {title} على هذا النظام، فبقي كما هو", f"The library does not suit {title} on this system, so it stays as it was"))
            continue
        record.link(command(name), launchers[name])
        if shutil.which(name) == str(command(name)):
            notes.append((f"أغلق {title} وافتحه من جديد، ثم ابحث كعادتك", f"Close {title} and open it again, then search as usual"))
        else:
            place = command(name).parent
            notes.append((f"ضع {place} في أول PATH ليعمل، أو اكتب: {command(name)}", f"Put {place} first in PATH for this to work, or type: {command(name)}"))
    return notes
