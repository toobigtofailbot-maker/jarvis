from slug import unique_slug

class Articles:
    def __init__(self):
        self.slugs = {}      # article id -> slug

    def create(self, ident, title):
        slug = unique_slug(title, set(self.slugs.values()))
        if slug in self.slugs.values():
            raise ValueError("duplicate slug")
        self.slugs[ident] = slug
        return slug

    def rename(self, ident, title):
        self.slugs[ident] = unique_slug(title, set(self.slugs.values()))
        return self.slugs[ident]
