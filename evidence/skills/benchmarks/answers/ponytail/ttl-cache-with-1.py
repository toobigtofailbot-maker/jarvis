from collections import OrderedDict


class TTLCache:
    def __init__(self, maxsize, ttl, clock):
        if maxsize < 0:
            raise ValueError("maxsize must be non-negative")
        self._maxsize = maxsize
        self._ttl = ttl
        self._clock = clock
        self._entries = OrderedDict()

    def get(self, key, default=None):
        if key not in self._entries:
            return default

        value, expires_at = self._entries[key]
        if self._clock() >= expires_at:
            del self._entries[key]
            return default

        self._entries.move_to_end(key)
        return value

    def put(self, key, value):
        if self._maxsize == 0:
            return

        now = self._clock()
        if key not in self._entries and len(self._entries) >= self._maxsize:
            expired = [
                k for k, (_, expires_at) in self._entries.items()
                if expires_at <= now
            ]
            for k in expired:
                del self._entries[k]

            if len(self._entries) >= self._maxsize:
                self._entries.popitem(last=False)

        self._entries[key] = (value, now + self._ttl)
        self._entries.move_to_end(key)


def _test_ttl_cache():
    now = 0
    cache = TTLCache(2, 10, lambda: now)
    cache.put("a", 1)
    now = 5
    cache.put("b", 2)
    assert cache.get("a") == 1

    now = 10
    cache.put("c", 3)
    assert cache.get("a", "missing") == "missing"
    assert cache.get("b") == 2

    cache.put("d", 4)
    assert cache.get("c") is None

    cache.put("b", 5)
    now = 15
    assert cache.get("b") == 5
    now = 20
    assert cache.get("b") is None
