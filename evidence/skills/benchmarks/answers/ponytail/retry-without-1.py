from functools import wraps


def retry(times, exceptions, delay, sleep):
    if times < 1:
        raise ValueError("times must be at least 1")

    if not isinstance(exceptions, type):
        exceptions = tuple(exceptions)

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            current_delay = delay
            for attempt in range(times):
                try:
                    return func(*args, **kwargs)
                except exceptions:
                    if attempt == times - 1:
                        raise
                    sleep(current_delay)
                    current_delay *= 2

        return wrapper

    return decorator
