def merge(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping or touching half-open intervals, ignoring empty ones."""
    merged: list[tuple[int, int]] = []

    for start, end in sorted(intervals):
        if end < start:
            raise ValueError("Interval end must be greater than or equal to start")
        if start == end:
            continue

        if merged and start <= merged[-1][1]:
            previous_start, previous_end = merged[-1]
            merged[-1] = (previous_start, max(previous_end, end))
        else:
            merged.append((start, end))

    return merged
