import io
import zipfile

from ..download import fetch
from ..system import data_home, has, run

VERSION = "2.37"
FILE = f"dejavu-fonts-ttf-{VERSION}.zip"
LINK = f"https://github.com/dejavu-fonts/dejavu-fonts/releases/download/version_2_37/{FILE}"
CHECKSUM = "7576310b219e04159d35ff61dd4a4ec4cdba4f35c00e002a136f00e96a908b0a"
FAMILY = "DejaVu Sans Mono"
WANTED = ("ttf/DejaVuSansMono.ttf", "ttf/DejaVuSansMono-Bold.ttf", "LICENSE")

ARABIC = "خط: خط ثابت العرض فيه العربية، للطرفية ومحرر الشفرة"
ENGLISH = "Font: a fixed width font with Arabic, for terminals and code editors"
SIZE = 6


def fits():
    return has("fc-list")


def useful():
    return False


def present():
    return bool(run("fc-list", FAMILY))


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def add(record, data):
    packed = zipfile.ZipFile(io.BytesIO(data))
    for name in WANTED:
        record.file(data_home() / "fonts/dejavu-sans-mono" / name.rpartition("/")[2], packed.read(f"dejavu-fonts-ttf-{VERSION}/{name}"))
    return [("لاستعماله للعربية شغل dabt fix", "Run dabt fix to use it for Arabic")]
