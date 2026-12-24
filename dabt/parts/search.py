import os

from ..download import Failed, fetch
from ..system import data_home, has, run
from . import ready

VERSION = "0.1.0"
FILE = f"yusr-{VERSION}-x86_64.tar.gz"
LINK = f"https://github.com/bilarabiya/yusr/releases/download/v{VERSION}/{FILE}"
CHECKSUM = "80fcf76d04bb1fb73017b29cd06c8b5dd642f85a6c80ba6b302d60519c6ca461"

ARABIC = "يسر: يبحث في ملفاتك فيجد الكلمة العربية كيفما كتبت، في الطرفية ونيوفيم"
ENGLISH = "Search: finds an Arabic word in your files however it was written, in the terminal and Neovim"
SIZE = 2


def fits():
    return ready.intel()


def command():
    return ready.command("yusr")


def present():
    return has("yusr") or os.path.lexists(command())


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    files = ready.unpack(data)
    program = ready.place(record, "yusr", files, "nvim/") / "yusr"
    if not ready.starts(program, "--help", says="yusr"):
        raise Failed("تعذر تشغيل يسر على هذا النظام", "Yusr could not start on this system")
    record.link(command(), program)
    typed = ready.typed("yusr")
    notes = [(f"شغله هكذا: {typed} احمد ~/Documents", f"Run it like this: {typed} احمد ~/Documents")]
    if has("nvim"):
        notes.append(editor(record, files))
    return notes


def recent():
    words = (run("nvim", "--version") or "").split()
    numbers = words[1].lstrip("v").split("-")[0].split(".") if len(words) > 1 else []
    return [int(n) for n in numbers if n.isdigit()] >= [0, 9]


def editor(record, files):
    if not recent():
        return ("إضافة نيوفيم تحتاج إلى نيوفيم 0.9 أو أحدث", "The Neovim plugin needs Neovim 0.9 or later")
    home = data_home() / "nvim"
    if (home / "lazy/yusr").exists() or (home / "site/pack/dabt/start/yusr").exists():
        return ("إضافة نيوفيم عندك من قبل", "You already have the Neovim plugin")
    if (home / "lazy").exists():
        return ('لنيوفيم أضف هذا السطر إلى إضافات lazy.nvim: { "bilarabiya/yusr", lazy = false }', 'For Neovim, add this line to your lazy.nvim plugins: { "bilarabiya/yusr", lazy = false }')
    folder = record.tree(home / "site/pack/dabt/start/yusr")
    for name, (content, _) in files.items():
        if name.startswith("nvim/"):
            path = folder / name[5:]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    return ("في نيوفيم ابحث بالمفتاح / كعادتك. ويوقفه الأمر :Yusr off", "In Neovim, search with / as usual. :Yusr off turns it off")
