from pathlib import Path


def safe_join(root, user_path) -> Path:
    root = Path(root).resolve()
    path = Path(user_path)

    if path.anchor:
        raise ValueError("Path must be relative")

    resolved = (root / path).resolve()
    if root not in resolved.parents:
        raise ValueError("Path must be strictly inside root")

    return resolved
