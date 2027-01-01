from collections import OrderedDict


class TTLCache:
    def __init__(self, maxsize, ttl, clock):
        self._maxsize = maxsize
        self._ttl = ttl
        self._clock = clock
        self._entries = OrderedDict()

    def get(self, key, default=None):
        if key not in self._entries:
            return default

        value, expires = self._entries[key]
        if self._clock() >= expires:
            del self._entries[key]
            return default

        self._entries.move_to_end(key)
        return value

    def put(self, key, value):
        if self._maxsize <= 0:
            return

        now = self._clock()
        if key not in self._entries and len(self._entries) >= self._maxsize:
            expired = [
                k for k, (_, expires) in self._entries.items()
                if now >= expires
            ]
            for k in expired:
                del self._entries[k]

            if len(self._entries) >= self._maxsize:
                self._entries.popitem(last=False)

        self._entries[key] = (value, now + self._ttl)
        self._entries.move_to_end(key)
