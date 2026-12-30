def f():
    try:
        return 1
    except (ValueError, ValueError):
        return 2
