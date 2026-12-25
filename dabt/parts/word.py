import struct
from pathlib import Path

from ..checks import fonts
from ..download import fetch
from ..system import config_home, data_home, has, run, short
from . import ready

VERSION = "0.1.0"
FILE = f"qiyas-{VERSION}.tar.gz"
LINK = f"https://github.com/bilarabiya/qiyas/releases/download/v{VERSION}/{FILE}"
CHECKSUM = "a9b120e28c00a9c4129fd5120361e40b099ee9144a2ba23d0a21aa352bc1fe28"

ARABIC = "قياس: خطوط تعرض ملفات وورد العربية بحجمها، مكان الخطوط التي تنقص لينكس"
ENGLISH = "Word: fonts that show Arabic Word files at their size, in place of the ones Linux lacks"
SIZE = 3
PROGRAMS = ("libreoffice", "soffice", "onlyoffice-desktopeditors", "desktopeditors", "abiword", "calligrawords")
STANDS_FOR = {"QiyasNaskh": "Traditional Arabic", "QiyasMubassat": "Simplified Arabic", "QiyasJarida": "Sakkal Majalla"}
RULES = "61-qiyas.conf"
FAMILY, WINDOWS, UNICODE, IN_ARABIC = 1, 3, 1, 0x401
MAGIC = 0xB1B0AFBA


def fits():
    return has("fc-match")


def useful():
    return any(has(name) for name in PROGRAMS)


def present():
    return all(run("fc-list", name) for name in STANDS_FOR.values())


def other():
    return None


def gather():
    return fetch(LINK, CHECKSUM)


def folder():
    return data_home() / "fonts/qiyas"


def checksum(data):
    data += b"\0" * (-len(data) % 4)
    return sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xFFFFFFFF


def add_name(table, name):
    _, count, start = struct.unpack(">3H", table[:6])
    records = [struct.unpack(">6H", table[6 + 12 * n:18 + 12 * n]) for n in range(count)]
    texts = {(*r[:4], table[start + r[5]:start + r[5] + r[4]]) for r in records}
    texts.add((WINDOWS, UNICODE, IN_ARABIC, FAMILY, name.encode("utf-16-be")))
    head, body = b"", b""
    for *keys, text in sorted(texts):
        head += struct.pack(">6H", *keys, len(text), len(body))
        body += text
    return struct.pack(">3H", 0, len(texts), 6 + 12 * len(texts)) + head + body


def also_known_as(font, name):
    count = struct.unpack(">H", font[4:6])[0]
    tables = {}
    for number in range(count):
        tag, _, offset, length = struct.unpack(">4s3I", font[12 + 16 * number:28 + 16 * number])
        tables[tag] = font[offset:offset + length]
    tables[b"name"] = add_name(tables[b"name"], name)
    tables[b"head"] = tables[b"head"][:8] + b"\0" * 4 + tables[b"head"][12:]
    place, directory, body, head = 12 + 16 * count, b"", b"", 0
    for tag in sorted(tables):
        data = tables[tag]
        if tag == b"head":
            head = place + len(body)
        directory += struct.pack(">4s3I", tag, checksum(data), place + len(body), len(data))
        body += data + b"\0" * (-len(data) % 4)
    made = font[:12] + directory + body
    return made[:head + 8] + struct.pack(">I", (MAGIC - checksum(made)) & 0xFFFFFFFF) + made[head + 12:]


def hidden():
    for name in STANDS_FOR.values():
        shown = run("fc-match", "-f", "%{file}", f"{name}:lang=ar")
        if shown and Path(shown).parent != folder():
            return True
    return False


def add(record, data):
    for name, (content, _) in ready.unpack(data).items():
        path = Path(name)
        if path.suffix == ".ttf":
            family = STANDS_FOR.get(path.stem.partition("-")[0])
            record.file(folder() / path.name, also_known_as(content, family) if family else content)
        elif name == "OFL.txt":
            record.file(folder() / name, content)
        elif name == RULES:
            record.file(config_home() / "fontconfig/conf.d" / name, content)
    if has("fc-cache"):
        run("fc-cache", str(folder()))
    notes = [("أغلق برنامج المكتب وافتحه من جديد", "Close your office program and open it again")]
    if hidden():
        files = [path for path in fonts.own_files() if path.name != RULES]
        where = f" ({short(files[0])})" if files else ""
        notes.append((
            f"في إعدادات خطوطك قاعدة تفرض خطا آخر على العربية{where}، فقد لا تظهر خطوط قياس في بعض البرامج",
            f"A rule in your font settings forces another font on Arabic{where}, so some programs may not show the Qiyas fonts",
        ))
    return notes
