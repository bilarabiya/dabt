import hashlib
import json
import os
import shutil
from pathlib import Path

from .system import state_home


def place():
    return state_home() / "dabt" / "added.json"


def load():
    try:
        return json.loads(place().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def save(parts):
    path = place()
    if not parts:
        path.unlink(missing_ok=True)
        try:
            path.parent.rmdir()
        except OSError:
            pass
        return
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    new = path.with_suffix(".new")
    new.write_text(json.dumps(parts), encoding="utf-8")
    os.replace(new, path)


def digest(path):
    path = Path(path)
    if path.is_symlink():
        return "link:" + os.readlink(path)
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def shared(step, name):
    return any(step in entry["steps"] for other, entry in load().items() if other != name)


class Record:
    def __init__(self, name, version):
        self.name, self.entry = name, {"version": version, "steps": []}
        self.folders(place().parent.parent)

    def keep(self, step):
        self.entry["steps"].append(step)
        self.save()

    def save(self):
        parts = load()
        parts[self.name] = self.entry
        save(parts)

    def folders(self, path):
        parent = Path(path)
        missing = []
        while not parent.exists():
            missing.append(parent)
            parent = parent.parent
        for folder in reversed(missing):
            folder.mkdir(exist_ok=True)
            self.entry["steps"].append({"kind": "folder", "path": str(folder)})
        if missing:
            self.save()

    def file(self, path, data):
        path = Path(path)
        step = {"kind": "file", "path": str(path), "digest": hashlib.sha256(data).hexdigest()}
        if os.path.lexists(path):
            if digest(path) == step["digest"] and shared(step, self.name):
                self.keep(step)
            return False
        self.folders(path.parent)
        self.keep(step)
        new = path.with_name(path.name + ".dabt")
        new.write_bytes(data)
        os.replace(new, path)
        return True

    def link(self, path, target):
        path = Path(path)
        if os.path.lexists(path):
            return False
        self.folders(path.parent)
        self.keep({"kind": "file", "path": str(path), "digest": "link:" + str(target)})
        path.symlink_to(target)
        return True

    def tree(self, path):
        path = Path(path)
        self.folders(path.parent)
        self.keep({"kind": "tree", "path": str(path)})
        return path


def clear(folders):
    left = []
    for folder in folders:
        try:
            Path(folder).rmdir()
        except FileNotFoundError:
            pass
        except OSError:
            left.append(folder)
    return left


def remove(name, extensions):
    parts = load()
    entry = parts.get(name)
    if entry is None:
        return []
    kept, left, folders = [], [], []
    for step in reversed(entry["steps"]):
        kind, path = step["kind"], step.get("path")
        if kind == "extension":
            if not extensions(step["id"]):
                kept.append(step["id"])
                left.insert(0, step)
        elif kind == "tree":
            shutil.rmtree(path, ignore_errors=True)
        elif kind == "folder":
            folders.append(path)
        elif not os.path.lexists(path) or shared(step, name):
            pass
        elif digest(path) == step["digest"]:
            Path(path).unlink()
        else:
            kept.append(path)
    folders = clear(folders)
    if left:
        parts[name] = {"version": entry["version"], "steps": left}
    else:
        parts.pop(name)
    if parts:
        heir = next(iter(parts.values()))
        heir["steps"][:0] = [{"kind": "folder", "path": folder} for folder in reversed(folders)]
    save(parts)
    if not parts:
        clear(folders)
    return kept
