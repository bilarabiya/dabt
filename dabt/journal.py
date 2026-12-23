import base64
import json
import os
from pathlib import Path

from .system import run, state_home


def place():
    return state_home() / "dabt" / "changes.json"


def pack(data):
    return None if data is None else base64.b64encode(data).decode()


def unpack(text):
    return None if text is None else base64.b64decode(text)


def content(path):
    try:
        return Path(path).read_bytes()
    except FileNotFoundError:
        return None


def load():
    try:
        return json.loads(place().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []


def save(changes):
    path = place()
    if not changes:
        path.unlink(missing_ok=True)
        try:
            path.parent.rmdir()
        except OSError:
            pass
        return
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    new = path.with_suffix(".new")
    new.unlink(missing_ok=True)
    with open(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as file:
        json.dump(changes, file)
    os.replace(new, path)


def change(path, action, setting=None):
    path = Path(path)
    missing = []
    parent = path.parent
    while not parent.exists():
        missing.append(str(parent))
        parent = parent.parent
    entry = {"path": str(path), "before": pack(content(path)), "after": None, "folders": missing, "setting": setting}
    changes = load() + [entry]
    save(changes)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        done = action()
    except BaseException:
        restore(entry)
        save(changes[:-1])
        raise
    if done is False:
        restore(entry)
        save(changes[:-1])
        return False
    entry["after"] = pack(content(path))
    save(changes)
    return True


def restore(entry):
    path = Path(entry["path"])
    before = unpack(entry["before"])
    if before is None:
        path.unlink(missing_ok=True)
    elif content(path) != before:
        path.write_bytes(before)
    for name in entry["folders"]:
        try:
            Path(name).rmdir()
        except OSError:
            break


def undo():
    done, kept = [], []
    changes = load()
    left = []
    for entry in reversed(changes):
        now = content(entry["path"])
        if now == unpack(entry["after"]) or now == unpack(entry["before"]):
            restore(entry)
            done.append(entry["path"])
        elif entry["setting"] and now is not None:
            key, value, ours = entry["setting"]
            current = run("git", "config", "--file", entry["path"], "--get", key)
            if current == ours:
                if value is None:
                    run("git", "config", "--file", entry["path"], "--unset", key)
                else:
                    run("git", "config", "--file", entry["path"], key, value)
            done.append(entry["path"])
        elif now is None:
            done.append(entry["path"])
        else:
            kept.append(entry["path"])
            left.insert(0, entry)
    save(left)
    return done, kept
