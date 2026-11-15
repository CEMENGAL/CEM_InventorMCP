"""Cemengal: where this repo's logs and temporary artefacts go (root decision 0031, docs/decisions/0004).

Copied from CEM_AutocadMCP's autocad_mcp/temp_files.py without its exports rule (this server writes no exports).
Never beside a script or under ACC: %TEMP%\\Cemengal\\InventorMCP\\<name>-yyyyMMdd.log, and
%TEMP%\\Cemengal\\InventorMCP\\<Kind>\\ for artefacts. The folder prunes itself on the first write of each
process: files older than 7 days, then the oldest until it is under 50 MB. Locked files are skipped and
pruning never raises.

The prune never follows, and never deletes through, a reparse point (a junction or a symlink): other accounts may
be able to write in %TEMP%\\Cemengal (SEC-1, CWE-59).
"""
import os
import re
import stat
import tempfile
import time
from datetime import date
from pathlib import Path

APP = "InventorMCP"
MAX_AGE_DAYS = 7.0
MAX_BYTES = 50 * 1024 * 1024

_pruned_roots = set()  # once per process, whichever instance writes first
REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


def _reparse(info) -> bool:
    return bool(getattr(info, "st_file_attributes", 0) & REPARSE_POINT) or stat.S_ISLNK(info.st_mode)


def is_reparse(path) -> bool:
    """A junction, a symlink or any other reparse point (SEC-1, CWE-59). A path that cannot be read counts as one."""
    try:
        return _reparse(os.lstat(path))
    except FileNotFoundError:
        return False
    except OSError:
        return True


def under_acc(path) -> bool:
    """A path with an ACCDocs segment is synced by the Desktop Connector to every colleague (root 0031/0042).
    Compared the way Windows names folders: case-insensitive, trailing dots and spaces ignored ("ACCDocs. ").
    This looks at the path as given; resolve_path gives the form to check as well (docs/decisions/0003)."""
    return any(part.rstrip(". ").lower() == "accdocs" for part in re.split(r"[\\/]+", str(path)))


def resolve_path(path: str) -> str:
    """The file a path really names: absolute against the working directory and normalized the Windows way
    (GetFullPathName: separators, '..', trailing dots and spaces), then with junctions, symlinks and 8.3 short
    names resolved on the part that exists (os.path.realpath, GetFinalPathNameByHandle underneath)."""
    absolute = os.path.abspath(path)
    try:
        return os.path.realpath(absolute)
    except (OSError, ValueError):
        return absolute


class TempFolder:
    def __init__(self, app: str = APP, base=None, max_age_days: float = MAX_AGE_DAYS, max_bytes: int = MAX_BYTES):
        self.root = Path(base or tempfile.gettempdir()) / "Cemengal" / app
        self.max_age_days = max_age_days
        self.max_bytes = max_bytes

    def log_path(self, name: str, ext: str = ".log", day: date = None) -> Path:
        """The day's log file, e.g. server-20261115.log. Append to it; the folder exists."""
        self._prepare(self.root)
        return self.root / f"{name}-{(day or date.today()):%Y%m%d}{ext}"

    def artefact_dir(self, kind: str) -> Path:
        """A subfolder for one kind of temporary artefact."""
        folder = self.root / kind
        self._prepare(folder)
        return folder

    def prune(self, now: float = None) -> None:
        """Delete files older than max_age_days, then the oldest until under max_bytes. Never follows or deletes
        through a reparse point (SEC-1). Never raises."""
        try:
            now = now or time.time()
            if not self._safe_root():
                return
            files, folders = self._walk(self.root)
            files.sort()
            kept = []
            for mtime, size, path in files:
                if now - mtime > self.max_age_days * 86400 and self._delete(path):
                    continue
                kept.append((mtime, size, path))
            total = sum(size for _, size, _ in kept)
            for mtime, size, path in kept:
                if total < self.max_bytes:
                    break
                if self._delete(path):
                    total -= size
            for folder in sorted(folders, reverse=True):
                if self._safe(folder):
                    try:
                        folder.rmdir()  # only succeeds when empty
                    except OSError:
                        pass
        except Exception:
            pass

    def _safe_root(self) -> bool:
        """The root and its Cemengal parent are real folders, not junctions or links to somewhere else."""
        return self.root.is_dir() and not is_reparse(self.root.parent) and not is_reparse(self.root)

    def _safe(self, path: Path) -> bool:
        """No reparse point from the root's parent down to path, checked again just before a delete."""
        try:
            relative = path.relative_to(self.root)
        except ValueError:
            return False
        current = self.root
        if is_reparse(self.root.parent) or is_reparse(current):
            return False
        for part in relative.parts:
            current = current / part
            if is_reparse(current):
                return False
        return True

    @staticmethod
    def _walk(folder: Path):
        """(files as (mtime, size, path), subfolders) under folder; reparse points are neither listed nor entered."""
        files, folders, pending = [], [], [folder]
        while pending:
            current = pending.pop()
            try:
                entries = list(os.scandir(current))
            except OSError:
                continue
            for entry in entries:
                try:
                    info = entry.stat(follow_symlinks=False)
                except OSError:
                    continue
                if _reparse(info):
                    continue
                path = Path(entry.path)
                if stat.S_ISDIR(info.st_mode):
                    folders.append(path)
                    pending.append(path)
                elif stat.S_ISREG(info.st_mode):
                    files.append((info.st_mtime, info.st_size, path))
        return files, folders

    def _prepare(self, folder: Path) -> None:
        if under_acc(folder):
            raise ValueError(f"Refusing to write under ACC: {folder}")
        self._refuse_reparse(folder)
        key = str(self.root).lower()
        if key not in _pruned_roots:
            _pruned_roots.add(key)
            self.prune()
        folder.mkdir(parents=True, exist_ok=True)
        self._refuse_reparse(folder)  # again: one may have been swapped in meanwhile

    def _refuse_reparse(self, folder: Path) -> None:
        """Never write through a junction or link at Cemengal, the root or the artefact folder."""
        for path in dict.fromkeys((self.root.parent, self.root, folder)):
            if is_reparse(path):
                raise ValueError(f"Refusing to write through a junction or link: {path} "
                                 "(it may point outside the temp folder; remove it, then retry)")

    def _delete(self, path: Path) -> bool:
        if not self._safe(path):  # never through a junction or link, even one swapped in since the walk
            return False
        try:
            path.unlink()
            return True
        except Exception:  # locked, in use, or gone: skip it
            return False
