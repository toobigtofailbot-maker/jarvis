class Store:
    def __init__(self, db):
        self.db = db          # {("user"|"prefs", tenant, user): value}
        self.cache = {}

    def _get(self, kind, tenant, user):
        key = (kind, tenant, user)
        if key not in self.cache:
            self.cache[key] = self.db.get(key)
        return self.cache[key]

    def _set(self, kind, tenant, user, value):
        key = (kind, tenant, user)
        self.db[key] = value
        self.cache.pop(key, None)

    def get_user(self, tenant, user):
        return self._get("user", tenant, user)

    def get_prefs(self, tenant, user):
        return self._get("prefs", tenant, user)

    def set_user(self, tenant, user, value):
        self._set("user", tenant, user, value)

    def set_prefs(self, tenant, user, value):
        self._set("prefs", tenant, user, value)
