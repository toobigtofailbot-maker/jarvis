from os import PathLike
from pathlib import Path


def safe_join(root: str | PathLike[str], user_path: str | PathLike[str]) -> Path:
    """Resolve a relative path strictly inside root, following symlinks."""
    root = Path(root).resolve()
    path = Path(user_path)

    if path.anchor:
        raise ValueError("Absolute or anchored paths are not allowed")

    try:
        resolved = (root / path).resolve()
    except (OSError, RuntimeError) as exc:
        raise ValueError("Cannot safely resolve path") from exc

    if resolved == root or not resolved.is_relative_to(root):
        raise ValueError("Path must be strictly inside root")

    return resolved
