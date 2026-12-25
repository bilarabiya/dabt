import hashlib
import urllib.error
import urllib.request

LIMIT = 50_000_000


class Failed(Exception):
    lost = False

    def __init__(self, arabic, english):
        super().__init__(english)
        self.arabic, self.english = arabic, english


def read(link):
    request = urllib.request.Request(link, headers={"User-Agent": "dabt"})
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            return answer.read(LIMIT)
    except (OSError, ValueError):
        raise Failed("تعذر التنزيل. تحقق من الاتصال بالشبكة ثم أعد المحاولة", "The download failed. Check your connection and try again") from None


def fetch(link, checksum):
    data = read(link)
    if hashlib.sha256(data).hexdigest() != checksum:
        raise Failed("الملف الذي نزل ليس الملف المعروف، فلم أستعمله", "The downloaded file is not the known one, so it was not used")
    return data
