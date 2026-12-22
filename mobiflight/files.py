"""The files the command line writes: each through a new file that takes its place once whole (replacing()), and the
commit of these files a release's source code names (version()).

A stamp in a project's name, as "Avionics Panel for the IFR-1: G1000 NXi (2026-11-14, 5d1c305)", says which commit
made it: the one version.py names in a release's files (VERSION), or any other text. The item GUIDs leave it out.
"""
import ast
import contextlib
import errno
import os
import secrets
import shutil
import stat
import time
from collections.abc import Iterator
from pathlib import Path
from typing import IO, Any, Literal, overload

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION_PY = os.path.join(HERE, "version.py")


def version(path=VERSION_PY):
    """The commit of these files as version.py names it ("2026-11-14, 5d1c305"), which git archive (a release's
    source code) fills in; None in a git checkout, which keeps the placeholder. The file is read, not run: its
    VERSION = "..." alone counts."""
    try:
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), path)
    except FileNotFoundError:
        return None
    text = next((node.value.value for node in tree.body
                 if isinstance(node, ast.Assign) and [getattr(t, "id", None) for t in node.targets] == ["VERSION"]
                 and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)), "$")
    return None if text.startswith("$") else text


VERSION = version()


RETRIES = 5                      # times replacing() tries to replace a file on Windows, RETRY_S apart
RETRY_S = 0.1


def _replace(new, path):
    """os.replace(), tried again on Windows while the file there is open in another program"""
    for attempt in range(RETRIES):
        try:
            return os.replace(new, path)
        except PermissionError:
            if os.name != "nt" or attempt == RETRIES - 1:
                raise
            time.sleep(RETRY_S)


def _sync_folder(folder):
    """The folder's entries on the disk, so the new file's name survives a crash as its contents do (not on
    Windows, where a folder cannot be opened for that, and NTFS logs the rename). The file is in place by then: a
    folder that cannot be read (write-only) or synced (some file systems) leaves the rename to the system, as a
    write without this would, and is no error."""
    if os.name == "nt":
        return
    with contextlib.suppress(OSError):
        fd = os.open(folder or ".", os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _destination(path):
    """Resolve links without silently skipping missing directories or replacing a link loop.
    Only the final file may be missing, including the target of a dangling link."""
    # Windows normalizes ".." before looking up the preceding directory.
    for parent in Path(path).parents:
        if parent.name == ".." and not stat.S_ISDIR(parent.parent.stat().st_mode):
            raise NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), path)
    try:
        mode = os.stat(path).st_mode
    except FileNotFoundError:
        if os.path.islink(path):
            return _destination(os.path.join(os.path.dirname(path), os.readlink(path)))
        parent, name = os.path.split(path)
        if not name or name in (".", "..") or not os.path.isdir(parent or "."):
            raise
        return os.path.join(os.path.realpath(parent or ".", strict=True), name)
    if not stat.S_ISREG(mode):
        reason = errno.EISDIR if stat.S_ISDIR(mode) else errno.EINVAL
        raise OSError(reason, os.strerror(reason), path)
    return os.path.realpath(path, strict=True)


@overload
def replacing(path: str, binary: Literal[False] = False) -> contextlib.AbstractContextManager[IO[str]]: ...
@overload
def replacing(path: str, binary: Literal[True]) -> contextlib.AbstractContextManager[IO[bytes]]: ...
@contextlib.contextmanager
def replacing(path: str, binary: bool = False) -> Iterator[IO[Any]]:
    """A file to write path through: a new file in its folder, which takes path's place once the block ends without
    an error and is removed after any other end, so nothing half written stays and a file already there is left as
    it was. A file there that may not be written is refused before, as opening it would be. A symbolic link is
    followed, so the file it points to is replaced, and a file there keeps its mode, where the file system lets it be
    set. (The new file needs the right to make files in the folder, which writing over a file there alone did not.)
    The new file, ".mobiflight-*.tmp", is on the disk before it takes path's place, so a crash leaves the old file or
    the new one at path, and may leave the new file under its own name beside it, to be removed by hand. On Windows,
    where a file another program has open (MobiFlight, an editor, a virus scanner) may not be replaced for a moment,
    it tries again a few times. An error in making the new file or in putting it in path's place names path as given,
    not the new file, which the user never asked for. Text goes out as written, its newlines untranslated (dumps())."""
    asked = path
    try:
        path = _destination(asked)
        if os.path.exists(path) and not os.access(path, os.W_OK):
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), asked)
        # not tempfile.mkstemp(), which on Windows tries up to 2^31 names in a folder that refuses the file (before
        # Python 3.13.13 and 3.14.4); with the mode open() gives a new file
        new = os.path.join(os.path.dirname(path), f".mobiflight-{secrets.token_hex(8)}.tmp")
        fd = os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o666)
    except FileNotFoundError as e:
        # Windows stat() uses the native system message. Keep the same ENOENT text as os.open().
        raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), asked) from e
    except OSError as e:
        raise OSError(e.errno, e.strerror, asked) from e
    try:
        with os.fdopen(fd, "wb") if binary else os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            yield f
            f.flush()
            os.fsync(f.fileno())
        if os.path.exists(path):
            with contextlib.suppress(OSError):       # some file systems refuse a change of mode
                shutil.copymode(path, new)
        try:
            _replace(new, path)
        except OSError as e:                         # as a file open in another program
            raise OSError(e.errno, e.strerror, asked) from e
        _sync_folder(os.path.dirname(path))
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(new)
        raise
