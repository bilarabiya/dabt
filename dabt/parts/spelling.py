import io
import os
import tempfile
import zipfile
from pathlib import Path

from ..download import fetch
from ..system import config_home, data_home, has, short
from . import office

VERSION = "0.1.1-2"
RELEASE = "https://github.com/bilarabiya/imla/releases/download/v0.1.1/"
DICTIONARY = ("imla-0.1.1.zip", "c30b1be6c2bb9d1dc96deb232cd6c30ade404e94596aff80b53753635910d587")
EXTENSION = ("imla-0.1.1.oxt", "a7f232a5c2b254b3237c1faeeed1963683b958acc2d6a403eeb84f74cc38f1f6")
VIM = ("ar.utf-8.spl", "bbef9066684ab74746d2cfe158211b7a23c9597c6100e7766553be90dbd134bc")
OFFICE = "io.github.bilarabiya.imla"
SYSTEM = ("/usr/share/hunspell/ar.dic", "/usr/share/myspell/dicts/ar.dic")

ARABIC = "إملاء: يدقق الإملاء العربي في لايبر أوفيس وفيرفكس ومحرر جنوم وكيت وفيم"
ENGLISH = "Spelling: checks Arabic spelling in LibreOffice, Firefox, GNOME Text Editor, Kate and Vim"
SIZE = 6


def fits():
    return True


def mine():
    return [place for place in (data_home() / "hunspell/ar.dic", config_home() / "enchant/hunspell/ar.dic") if os.path.lexists(place)]


def present():
    return bool(mine()) or office.installed(OFFICE)


def other():
    return next((place for place in SYSTEM if Path(place).exists()), None)


def vims():
    return [folder for program, folder in (("vim", Path.home() / ".vim/spell"), ("nvim", config_home() / "nvim/spell")) if has(program)]


def gather():
    wanted = [DICTIONARY] + [EXTENSION] * bool(office.tool()) + [VIM] * bool(vims())
    return {name: fetch(RELEASE + name, checksum) for name, checksum in wanted}


def add(record, files):
    notes = []
    packed = zipfile.ZipFile(io.BytesIO(files[DICTIONARY[0]]))
    extension, vim = files.get(EXTENSION[0]), files.get(VIM[0])
    folder = data_home() / "hunspell"
    for name in ("ar.aff", "ar.dic"):
        if not record.file(folder / name, packed.read(name)):
            notes.append(kept(folder / name))
        elif not record.link(config_home() / "enchant/hunspell" / name, folder / name):
            notes.append(kept(config_home() / "enchant/hunspell" / name))
    if has("firefox"):
        notes += firefox(record, folder)
    if extension:
        with tempfile.TemporaryDirectory(prefix="dabt-") as place:
            path = Path(place) / EXTENSION[0]
            path.write_bytes(extension)
            fresh = office.add(record, OFFICE, path)
            if office.guesses():
                fresh = office.arabic(record, Path(place)) or fresh
            if fresh:
                notes.append(("أعد تشغيل لايبر أوفيس", "Restart LibreOffice"))
    for place in vims() if vim else ():
        if record.file(place / VIM[0], vim):
            notes.append(("في فيم: ‎:set spell spelllang=ar", "In Vim: :set spell spelllang=ar"))
        else:
            notes.append(kept(place / VIM[0]))
    if has("gnome-text-editor"):
        notes.append(("في محرر النصوص في جنوم: انقر النص بالزر الأيمن، ثم Languages، ثم Arabic", "In GNOME Text Editor: right click the text, then Languages, then Arabic"))
    if has("kate"):
        notes.append(("في كيت: شغل التدقيق بالمفاتيح Ctrl+Shift+O", "In Kate: turn checking on with Ctrl+Shift+O"))
    return list(dict.fromkeys(notes))


def kept(path):
    return (f"عندك ملف من قبل فتركته: {short(path)}", f"You already have this file, so it was left: {short(path)}")


def firefox(record, folder):
    if os.environ.get("DICPATH"):
        if str(folder) in os.environ["DICPATH"].split(":"):
            return []
        return [("في فيرفكس: أضف هذا المجلد إلى DICPATH: " + str(folder), "For Firefox: add this folder to DICPATH: " + str(folder))]
    line = f"DICPATH={folder}"
    path = config_home() / "environment.d/90-dabt.conf"
    if not Path("/run/systemd/system").exists() or not record.file(path, (line + "\n").encode()):
        return [("في فيرفكس: أضف هذا السطر إلى ملف بدء جلستك: export " + line, "For Firefox: add this line to the file that starts your session: export " + line)]
    return [
        ("يراه فيرفكس بعد أن تخرج من حسابك وتدخل. وإن كنت تبدأ جلستك بأمر startx فأضف إلى ملفها: export " + line,
         "Firefox sees it after you log out and in. If you start your session with startx, add to its file: export " + line)
    ]
