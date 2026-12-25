import os
import shutil
import subprocess
from pathlib import Path


def has(program):
    return shutil.which(program) is not None


def run(*command):
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE")}
    try:
        done = subprocess.run(command, capture_output=True, cwd="/", env=env, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if done.returncode:
        return None
    return done.stdout.decode("utf-8", "replace").strip()


def folder(variable, default):
    value = os.environ.get(variable, "")
    return Path(value) if value.startswith("/") else Path.home() / default


def config_home():
    return folder("XDG_CONFIG_HOME", ".config")


def data_home():
    return folder("XDG_DATA_HOME", ".local/share")


def state_home():
    return folder("XDG_STATE_HOME", ".local/state")


def locale():
    value = next((os.environ[name] for name in ("LC_ALL", "LC_CTYPE", "LANG") if os.environ.get(name)), "")
    return value.replace("-", "_").split(".")[0].split("@")[0]


def short(path):
    try:
        return "~/" + str(Path(path).relative_to(Path.home()))
    except ValueError:
        return str(path)


def families():
    try:
        lines = Path("/etc/os-release").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    values = dict(line.split("=", 1) for line in lines if "=" in line)
    names = values.get("ID", "") + " " + values.get("ID_LIKE", "")
    return names.replace('"', "").replace("'", "").split()
