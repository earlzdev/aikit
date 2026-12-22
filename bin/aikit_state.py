"""Small, atomic local records shared by the command line gates."""
import fcntl
import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identifier(name):
    require(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name),
            f"invalid identifier: {name!r}")
    return name


APPROVED = re.compile(r"(?i)(approved|утвержд[её]н[аоы]?)\s+(\d{4}-\d\d-\d\d|\d\d\.\d\d\.\d{4})\b")


def owner_approved(heading):
    """The owner's yes is a dated part of the heading: `· approved 2026-12-22`."""
    return any(APPROVED.match(part.strip()) for part in heading.split("·")[1:])


def inside(root, name):
    root = root.resolve()
    path = root / name
    require(root in path.resolve().parents and path.absolute() == path.resolve(),
            f"expected a real path inside {root}: {name}")
    return path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as f:
        try:
            f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=2) + "\n")
            f.flush()
            os.fsync(f.fileno())
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


@contextmanager
def lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def snapshot(root, guards):
    result = {}
    for guard in guards:
        path = inside(root, guard)
        for p in [path, *sorted(path.rglob("*"))]:
            require(not p.is_symlink(), f"guard includes symlink: {p}")
            key = p.relative_to(root).as_posix()
            if p.is_file():
                result[key] = hashlib.sha256(p.read_bytes()).hexdigest()
            else:
                result[key] = "directory" if p.is_dir() else "missing"
    return result
