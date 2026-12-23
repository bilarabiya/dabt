import os
from pathlib import Path

from ..journal import change
from ..result import BAD, GOOD, Result
from ..system import config_home, has, run

KEY = "core.quotepath"


def settings_file():
    named = os.environ.get("GIT_CONFIG_GLOBAL")
    if named:
        return Path(named)
    usual = Path.home() / ".gitconfig"
    other = config_home() / "git" / "config"
    return other if other.exists() and not usual.exists() else usual


def readable():
    return run("git", "config", "--type=bool", "--get", KEY) == "false"


def fix():
    path = settings_file()
    before = run("git", "config", "--file", str(path), "--get", KEY) if path.exists() else None

    def act():
        run("git", "config", "--file", str(path), KEY, "false")
        return readable()

    return change(path, act, [KEY, before, "false"])


def look():
    if not has("git"):
        return []
    if readable():
        return [Result(GOOD, "أسماء الملفات العربية ظاهرة في git", "Git shows Arabic file names")]
    return [
        Result(
            BAD,
            "أسماء الملفات العربية تظهر أرقاما في git",
            "Git shows Arabic file names as numbers",
            "إظهار الأسماء العربية كما هي في git",
            "Show Arabic names as they are in git",
            fix,
        )
    ]
