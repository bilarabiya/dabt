import os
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


def lam():
    env = os.environ.get
    locale = env("LC_ALL") or env("LC_CTYPE") or env("LANG") or ""
    wayland = env("WAYLAND_DISPLAY") or env("XDG_SESSION_TYPE") == "wayland"
    helped = "GNOME" in (env("XDG_CURRENT_DESKTOP") or "") or (env("XMODIFIERS") or "@im=none") not in ("@im=none", "@im=local")
    if wayland or helped or not env("DISPLAY") or "utf" not in locale.lower():
        return []
    chosen = env("GTK_IM_MODULE")
    if chosen == "xim":
        return [Result(GOOD, "مفتاح «لا» يكتب لاما وألفا", "The لا key types lam and alef")]
    if chosen:
        return []
    return [
        Result(
            NOTE,
            "مفتاح «لا» يكتب في Firefox و Chromium وبعض البرامج حرفا واحدا قديما لا يجده البحث. أضف هذا السطر إلى ملف بدء سطح المكتب، مثل ~/.xinitrc أو ~/.xprofile، ثم اخرج وادخل من جديد",
            "The لا key types one old character in Firefox, Chromium and some programs, so searching misses it. Add this line to the file that starts your desktop, such as ~/.xinitrc or ~/.xprofile, then log out and in",
            command="export GTK_IM_MODULE=xim",
        )
    ]


def look():
    found = layouts()
    if not found:
        return [Result(NOTE, "لم أستطع معرفة لغات لوحة المفاتيح", "Could not tell the keyboard languages")]
    if ARABIC.intersection(found):
        return [Result(GOOD, "لوحة المفاتيح فيها العربية", "The keyboard has Arabic")] + lam()
    return [
        Result(
            NOTE,
            "لوحة المفاتيح ليس فيها العربية، أضفها من إعدادات سطح المكتب",
            "The keyboard has no Arabic. Add it in your desktop settings",
        )
    ]
