"""Serialized, recoverable publication of the Markdown archive and its JSON indices."""
import base64
import contextlib
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import tempfile
import time


JOURNAL = "change/.pending-archive.json"


def project_archive_root(project):
    """Use the tooling directory for working copies that opt in to local archives."""
    tools = project / ".unity-tools"
    marker = tools / "LOCAL-ARCHIVE.md"
    if not marker.is_file():
        return project
    for path in (tools, marker):
        info = path.lstat()
        if path.is_symlink() or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Linked local archive configuration: " + str(path))
    return tools


def retry_io(operation, *args, **kwargs):
    """Windows may briefly deny reads, renames or cleanup on newly published files."""
    deadline = time.monotonic() + 3
    delay = .02
    while True:
        try:
            return operation(*args, **kwargs)
        except PermissionError as exc:
            if (os.name != "nt" or getattr(exc,"winerror",None) not in (None,5,32,33)
                    or time.monotonic() >= deadline):
                raise
            time.sleep(delay)
            delay = min(.2, delay*2)


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def encoded_json(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


DEVICE_NAMES = {"con", "prn", "aux", "nul"} | {
    prefix + digit for prefix in ("com", "lpt") for digit in "0123456789¹²³"}


def label(value, field):
    reserved = DEVICE_NAMES if field == "id" else DEVICE_NAMES | {"readme", "tasks", "version", "versions"}
    if (not isinstance(value, str) or not 1 <= len(value) <= 100 or
            not (value[0].isalnum() or field != "id" and value == "_misc") or
            any(not (c.isalnum() or c in "-_") for c in value) or
            value.casefold() in reserved):
        raise ValueError("Unsafe or reserved {}: {!r}".format(field, value))
    return value


def checked(root, rel):
    parts = PurePosixPath(rel).parts
    if not parts or parts[0] not in ("change", "spec", "knowledge", "docs", "AI工具链"):
        raise ValueError("Unexpected archive path: " + rel)
    if any(p in (".", "..") or ":" in p or "\\" in p for p in parts):
        raise ValueError("Invalid path: " + rel)
    current = root
    for i, part in enumerate(parts):
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Refusing linked archive entry: " + str(current))
        if i < len(parts)-1 and not stat.S_ISDIR(info.st_mode):
            raise ValueError("Expected directory: " + str(current))
    return current


def read_file(path):
    try:
        return retry_io(path.read_bytes)
    except FileNotFoundError:
        return None


def publish(path, content):
    if content is None:
        retry_io(path.unlink,missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=str(path.parent), prefix=".udt-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        retry_io(os.replace,name,path)
    finally:
        retry_io(Path(name).unlink,missing_ok=True)


@contextlib.contextmanager
def exclusive(root):
    # OS releases this lock when its process dies. Keep the inode stable for waiting processes.
    key = hashlib.sha256(os.fsencode(os.path.normcase(str(root)))).hexdigest()
    lockfile = Path(tempfile.gettempdir()) / ("udt-archive-" + key + ".lock")
    with lockfile.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            if stream.seek(0, 2) == 0:
                stream.write(b"\0")
                stream.flush()
            deadline = time.monotonic() + 30
            while True:
                try:
                    stream.seek(0)
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise ValueError("Archive busy; retry after the current writer.")
                    time.sleep(.04)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        yield


def apply(root, entries):
    writes = []
    for item in entries:
        rel = item["path"]
        parts = PurePosixPath(rel).parts
        if not parts or (parts[0] not in ("change", "spec", "knowledge") and not (
                len(parts) == 2 and parts[0] == "docs" and parts[1].startswith("WorkPlan_")
                and parts[1].endswith(".md"))) or rel == JOURNAL:
            raise ValueError("Invalid transaction target " + rel)
        path = checked(root, rel)
        new = None if item["data"] is None else base64.b64decode(item["data"], validate=True)
        current = read_file(path)
        if current != new:
            if digest(current) != item["before"]:
                raise ValueError("Archive file changed externally; reconcile before retry: " + rel)
            writes.append((path, new))
    for path, new in writes:
        publish(path, new)
    for item in entries:
        parts = PurePosixPath(item["path"]).parts
        if item["data"] is None and len(parts)==4 and parts[2:]==("_tmp",".iteration.json"):
            work = checked(root,"/".join(parts[:3]))
            for child in sorted(work.rglob("*"), key=lambda p:len(p.parts), reverse=True):
                checked(root,child.relative_to(root).as_posix())
                if child.is_dir():
                    try:
                        child.rmdir()  # Only empty subdirectories, keep _tmp itself.
                    except OSError as exc:
                        if exc.errno not in (errno.ENOTEMPTY,errno.EEXIST,errno.ENOENT):
                            raise


def recover(root, readonly=False):
    path = checked(root, JOURNAL)
    pending = read_file(path)
    if pending is None:
        return
    if readonly:
        raise ValueError("An interrupted archive awaits recovery. Run the recover command.")
    apply(root, json.loads(pending))
    retry_io(path.unlink)


class Transaction:
    def __init__(self, root):
        self.root = root
        self.before = {}
        self.after = {}

    def read(self, rel):
        if rel not in self.before:
            self.before[rel] = read_file(checked(self.root, rel))
        return self.after.get(rel, self.before[rel])

    def text(self, rel):
        value = self.read(rel)
        return "" if value is None else value.decode("utf-8-sig").replace("\r\n", "\n")

    def put(self, rel, data):
        self.read(rel)
        self.after[rel] = data.encode("utf-8") if isinstance(data, str) else data

    def commit(self):
        changes = []
        for rel, data in self.before.items():
            if data != read_file(checked(self.root, rel)):
                raise ValueError("Archive input changed; rerun against the current files: " + rel)
        for rel, data in self.after.items():
            if self.before[rel] != data:
                changes.append({"path": rel, "before": digest(self.before[rel]),
                                "data": None if data is None else base64.b64encode(data).decode("ascii")})
        if changes:
            journal = checked(self.root, JOURNAL)
            publish(journal, encoded_json(changes))
            apply(self.root, changes)
            retry_io(journal.unlink)
