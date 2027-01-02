def merge(intervals):
    """Merge overlapping or touching half-open integer intervals.

    >>> merge([(5, 8), (1, 3), (3, 6), (9, 9)])
    [(1, 8)]
    >>> merge([])
    []
    >>> merge([(3, 1)])
    Traceback (most recent call last):
        ...
    ValueError: end must be >= start
    """
    result = []
    for start, end in sorted(intervals):
        if end < start:
            raise ValueError("end must be >= start")
        if start == end:
            continue
        if result and start <= result[-1][1]:
            previous_start, previous_end = result[-1]
            result[-1] = (previous_start, max(previous_end, end))
        else:
            result.append((start, end))
    return result
