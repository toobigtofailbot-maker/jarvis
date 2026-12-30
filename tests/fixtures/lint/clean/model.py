from dataclasses import dataclass, field


@dataclass
class Box:
    items: list = field(default_factory=list)

    def add(self, item):
        self.items.append(item)
        return self
