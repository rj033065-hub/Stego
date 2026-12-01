"""Utility helpers for secure temporary file handling and path validation.

This module provides:
- `secure_temp_dir` – a context manager that creates a uniquely‑named temporary
  directory under the system temporary directory. The directory is automatically
  removed when the context exits.
- `sanitize_extension` – validates a file extension against an allowed set and
  rejects any path‑traversal characters.
- `is_safe_path` – checks that a resolved absolute path stays inside a given
  base directory (used to ensure temporary files are created inside the
  application‑controlled temporary directory).
"""

import os
import pathlib
import tempfile
from typing import Set

__all__ = [
    "secure_temp_dir",
    "sanitize_extension",
    "is_safe_path",
]


def secure_temp_dir(prefix: str = "stego_") -> tempfile.TemporaryDirectory:
    """Create a temporary directory that is automatically cleaned up.

    The directory is created inside the system temporary directory (`tempfile.gettempdir()`)
    and uses the provided ``prefix``.  Callers should use it as a context manager::

        with secure_temp_dir() as tmp_dir:
            # use tmp_dir
            ...

    The returned ``TemporaryDirectory`` instance guarantees removal on normal exit
    and on exception.
    """
    # ``dir`` defaults to the OS temp dir; the ``prefix`` makes the directory
    # identifiable in logs while still being random.
    return tempfile.TemporaryDirectory(prefix=prefix, dir=tempfile.gettempdir())


def sanitize_extension(ext: str, allowed: Set[str]) -> str:
    """Validate *ext* against *allowed* extensions.

    - ``ext`` is normalized to lower case.
    - Any path‑separator characters ("/", "\\", "..") cause a ``ValueError``.
    - The extension must be present in ``allowed``; otherwise a ``ValueError`` is raised.
    """
    normalized = ext.lower()
    if any(sep in normalized for sep in ("/", "\\", "..")):
        raise ValueError(f"Unsafe file extension '{ext}'.")
    if normalized not in allowed:
        raise ValueError(f"Extension '{ext}' is not supported.")
    return normalized


def is_safe_path(resolved_path: str, base_dir: str) -> bool:
    """Return ``True`` if *resolved_path* is within *base_dir*.

    Both arguments should be absolute paths. ``resolved_path`` is typically the
    result of ``os.path.realpath`` or ``pathlib.Path.resolve()``.  The function
    protects against ``..`` traversal and absolute‑path escape attempts.
    """
    # Resolve both paths to eliminate symlinks / ``..`` components.
    base = pathlib.Path(base_dir).resolve()
    try:
        target = pathlib.Path(resolved_path).resolve()
    except Exception:
        return False
    try:
        target.relative_to(base)
        return True
    except Exception:
        return False

