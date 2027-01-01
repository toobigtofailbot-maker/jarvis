class Store:
    def __init__(self, db):
        self.db = db          # {("user"|"prefs", tenant, user): value}
        self.cache = {}

    def _get(self, kind, key, tenant, user):
        if key not in self.cache:
            self.cache[key] = self.db.get((kind, tenant, user))
        return self.cache[key]

    def get_user(self, tenant, user):
        return self._get("user", ("user", tenant, user), tenant, user)

    def get_prefs(self, tenant, user):
        return self._get("prefs", ("prefs", tenant, user), tenant, user)

    def set_user(self, tenant, user, value):
        self.db[("user", tenant, user)] = value
        self.cache.pop(("user", tenant, user), None)

    def set_prefs(self, tenant, user, value):
        self.db[("prefs", tenant, user)] = value
        self.cache.pop(("prefs", tenant, user), None)
