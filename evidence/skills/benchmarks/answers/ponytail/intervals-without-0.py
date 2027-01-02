def merge(intervals):
    """Merge overlapping or touching half-open integer intervals."""
    merged = []

    for start, end in sorted(intervals):
        if end < start:
            raise ValueError("Interval end must be greater than or equal to start")
        if start == end:
            continue

        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))

    return merged
