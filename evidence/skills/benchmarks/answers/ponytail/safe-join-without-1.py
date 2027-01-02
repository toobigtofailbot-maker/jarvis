from os import PathLike
from pathlib import Path


def safe_join(root: str | PathLike[str], user_path: str | PathLike[str]) -> Path:
    """Resolve a relative path strictly beneath root, following symlinks.

    Raise ValueError if the path is absolute, escapes root, or resolves to
    root itself. The returned path does not guard against subsequent
    filesystem changes.
    """
    path = Path(user_path)
    if path.anchor:
        raise ValueError("Absolute or anchored paths are not allowed")

    try:
        base = Path(root).resolve(strict=True)
        target = (base / path).resolve(strict=False)
    except (OSError, RuntimeError) as exc:
        raise ValueError("Unable to resolve path safely") from exc

    if base not in target.parents:
        raise ValueError("Path must resolve strictly beneath root")

    return target
