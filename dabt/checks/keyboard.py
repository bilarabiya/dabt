import re

from ..result import GOOD, NOTE, Result
from ..system import config_home, has, run

ARABIC = {"ara", "eg", "iq", "ma", "dz", "sy", "ae", "sa", "jo", "ly", "tn"}


def layouts():
    found = []
    if has("gsettings"):
        text = run("gsettings", "get", "org.gnome.desktop.input-sources", "sources") or ""
        found += re.findall(r"\('xkb', '([a-z]+)", text)
    try:
        text = (config_home() / "kxkbrc").read_text(encoding="utf-8")
        found += re.findall(r"[a-z]+", "".join(re.findall(r"^LayoutList=(.*)$", text, re.M)))
    except OSError:
        pass
    if has("setxkbmap"):
        text = run("setxkbmap", "-query") or ""
        found += re.findall(r"[a-z]+", "".join(re.findall(r"^layout:(.*)$", text, re.M)))
    if not found and has("localectl"):
        text = run("localectl", "status") or ""
        found += re.findall(r"[a-z]+", "".join(re.findall(r"X11 Layout:(.*)$", text, re.M)))
    return found


def look():
    found = layouts()
    if not found:
        return [Result(NOTE, "لم أستطع معرفة لغات لوحة المفاتيح", "Could not tell the keyboard languages")]
    if ARABIC.intersection(found):
        return [Result(GOOD, "لوحة المفاتيح فيها العربية", "The keyboard has Arabic")]
    return [
        Result(
            NOTE,
            "لوحة المفاتيح ليس فيها العربية، أضفها من إعدادات سطح المكتب",
            "The keyboard has no Arabic. Add it in your desktop settings",
        )
    ]
