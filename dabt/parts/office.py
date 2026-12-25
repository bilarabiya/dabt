import os
import subprocess
import zipfile
from glob import glob

from ..download import Failed
from ..system import families, has

PLACES = (
    "/usr/lib/libreoffice/program/unopkg",
    "/usr/lib64/libreoffice/program/unopkg",
    "/opt/libreoffice*/program/unopkg",
)

PYTHON = "sudo apt install python3-uno"

ARABIC = "io.github.bilarabiya.dabt"
COMPLEX = {"ar", "fa", "he", "ur", "ps", "sd", "ug", "ku", "ckb", "yi", "dv", "hi", "bn", "ta", "te", "th", "lo", "km", "my", "mr", "ne", "sa", "gu", "pa", "kn", "ml", "or", "si", "as", "bo", "dz"}
FILES = {
    "META-INF/manifest.xml": '''<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="http://openoffice.org/2001/manifest">
  <manifest:file-entry manifest:full-path="arabic.xcu" manifest:media-type="application/vnd.sun.star.configuration-data"/>
</manifest:manifest>
''',
    "arabic.xcu": '''<?xml version="1.0" encoding="UTF-8"?>
<oor:component-data xmlns:oor="http://openoffice.org/2001/registry" oor:name="Linguistic" oor:package="org.openoffice.Office">
  <node oor:name="General"><prop oor:name="DefaultLocale_CTL"><value>ar-SA</value></prop></node>
</oor:component-data>
''',
    "description.xml": f'''<?xml version="1.0" encoding="UTF-8"?>
<description xmlns="http://openoffice.org/extensions/description/2006">
  <identifier value="{ARABIC}"/>
  <version value="1"/>
  <display-name><name lang="en">Arabic text is Arabic</name><name lang="ar">النص العربي عربي</name></display-name>
</description>
''',
}


def tool():
    if has("unopkg"):
        return "unopkg"
    for place in PLACES:
        for found in sorted(glob(place), reverse=True):
            if os.access(found, os.X_OK):
                return found
    return None


def call(*arguments):
    program = tool()
    if program is None:
        return None
    try:
        done = subprocess.run([program, *arguments], capture_output=True, stdin=subprocess.DEVNULL, timeout=180, cwd="/", env={**os.environ, "LC_ALL": "C.UTF-8"})
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def installed(name):
    listed = call("list") or ""
    return any(line.split() == ["Identifier:", name] for line in listed.splitlines())


def add(record, name, path, python=False):
    if installed(name):
        return False
    record.keep({"kind": "extension", "id": name})
    if call("add", "--suppress-license", str(path)) is None or not installed(name):
        if python and set(families()) & {"debian", "ubuntu"}:
            raise Failed(f"ينقص لايبر أوفيس جزء منه. ثبته ثم أعد المحاولة: {PYTHON}", f"LibreOffice is missing a part. Install it and try again: {PYTHON}")
        raise Failed("لم يقبل لايبر أوفيس الإضافة", "LibreOffice did not accept the extension")
    return True


def guesses():
    locale = next((os.environ[name] for name in ("LC_ALL", "LC_CTYPE", "LANG") if os.environ.get(name)), "")
    return locale.replace("-", "_").split("_")[0].split(".")[0] not in COMPLEX


def arabic(record, folder):
    path = folder / "arabic.oxt"
    with zipfile.ZipFile(path, "w") as packed:
        for name, text in FILES.items():
            packed.writestr(name, text)
    return add(record, ARABIC, path)


def remove(name):
    if tool() is None or not installed(name):
        return True
    call("remove", name)
    return not installed(name)
