import os

from ..download import Failed, fetch
from ..system import has
from . import ready

VERSION = "5.4-1"
FILE = f"dmenu-arabic-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/dmenu-arabic/releases/download/{VERSION}/{FILE}"
CHECKSUM = "d5d9465e5c5a92a6ba56aaee86873082f9f46a8b0e0b38dfeb304a85f9656a7d"

ARABIC = "قائمة: dmenu تعرض العربية وتجدها، بجانب dmenu التي عندك"
ENGLISH = "Menu: a dmenu that shows and finds Arabic, beside the dmenu you have"
SIZE = 1


def fits():
    return ready.intel() and ready.glibc((2, 34))


def useful():
    return has("dmenu")


def command():
    return ready.command("dmenu-arabic")


def present():
    return has("dmenu-arabic") or os.path.lexists(command())


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    files = ready.unpack(data)
    folder = ready.place(record, "dmenu-arabic", files, "fonts/")
    if not ready.starts(folder / "dmenu-arabic", "-v", says="dmenu"):
        raise Failed("تنقص نظامك مكتبة تحتاجها القائمة: libX11 أو fontconfig أو freetype", "Your system is missing a library that the menu needs: libX11, fontconfig or freetype")
    ready.font(record, files)
    record.link(command(), folder / "dmenu-arabic")
    record.link(ready.command("dmenu-arabic-run"), folder / "dmenu-arabic-run")
    typed = ready.typed("dmenu-arabic-run")
    return [(f"ضع في اختصار لوحة المفاتيح مكان dmenu_run: {typed}", f"In your keyboard shortcut, put this in place of dmenu_run: {typed}")]
