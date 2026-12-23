from dataclasses import dataclass
from typing import Callable, Optional

GOOD = "good"
BAD = "bad"
NOTE = "note"


@dataclass
class Result:
    state: str
    arabic: str
    english: str
    offer_arabic: str = ""
    offer_english: str = ""
    fix: Optional[Callable] = None
    command: str = ""

    def text(self, language):
        return self.arabic if language == "ar" else self.english

    def offer(self, language):
        return self.offer_arabic if language == "ar" else self.offer_english
