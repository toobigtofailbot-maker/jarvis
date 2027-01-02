from collections import OrderedDict


class TTLCache:
    def __init__(self, maxsize, ttl, clock):
        if maxsize < 0:
            raise ValueError("maxsize must be non-negative")
        if ttl < 0:
            raise ValueError("ttl must be non-negative")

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
        if self._maxsize == 0 or self._ttl == 0:
            return

        now = self._clock()

        if key in self._entries:
            del self._entries[key]
        elif len(self._entries) >= self._maxsize:
            expired = [
                k for k, (_, expires_at) in self._entries.items()
                if now >= expires_at
            ]
            for k in expired:
                del self._entries[k]

            if len(self._entries) >= self._maxsize:
                self._entries.popitem(last=False)

        self._entries[key] = (value, now + self._ttl)
