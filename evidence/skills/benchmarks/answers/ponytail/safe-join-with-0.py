from pathlib import Path


def safe_join(root: str | Path, user_path: str | Path) -> Path:
    root = Path(root).resolve()
    path = Path(user_path)

    if path.anchor:
        raise ValueError("Absolute or anchored paths are not allowed")

    resolved = (root / path).resolve()
    if root not in resolved.parents:
        raise ValueError("Path must be strictly inside root")

    return resolved


# Not tested. Symlink changes after validation can invalidate the result.
