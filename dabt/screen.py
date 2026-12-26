import atexit
import json
import os
import sys

from .system import state_home

SIGNS = ("TERM", "TERM_PROGRAM", "TERM_PROGRAM_VERSION", "VTE_VERSION", "KONSOLE_VERSION", "KITTY_PID", "TMUX", "STY")
CHANGING = {"KITTY_PID", "TMUX", "STY"}
DETECT = 5800
turned = False


def place():
    return state_home() / "dabt" / "terminals.json"


def name():
    return " ".join(sign if sign in CHANGING else f"{sign}={os.environ[sign]}" for sign in SIGNS if os.environ.get(sign))


def load():
    try:
        found = json.loads(place().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def recall():
    answer = load().get(name())
    return answer if isinstance(answer, bool) else None


def remember(answer):
    try:
        place().parent.mkdir(parents=True, exist_ok=True)
        place().write_text(json.dumps({**load(), name(): answer}, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def forget():
    try:
        place().unlink(missing_ok=True)
        place().parent.rmdir()
    except OSError:
        pass


def command(text):
    line = "    " + text
    print(f"\033[?2501l\033[2 k{line}\n\033[0 k\033[?2501h" if turned else line + "\n", end="")


def right_to_left():
    global turned
    version = os.environ.get("VTE_VERSION", "")
    if not version.isdigit() or int(version) < DETECT or os.environ.get("TMUX") or os.environ.get("STY"):
        return
    turned = True
    print("\033[?2501h", end="", flush=True)
    atexit.register(lambda: print("\033[?2501l", end="", file=sys.__stdout__, flush=True))
