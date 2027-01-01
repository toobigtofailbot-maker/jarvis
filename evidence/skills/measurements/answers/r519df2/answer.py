from jinja2 import Environment, StrictUndefined


def money(cents):
    sign = "-" if cents < 0 else ""
    dollars, remainder = divmod(abs(cents), 100)
    return f"{sign}{dollars}.{remainder:02d}"


env = Environment(undefined=StrictUndefined)
env.filters["money"] = money

items = [{"cents": 1200}, {"cents": 50}]
print(env.from_string('{{ items|sum(attribute="cents")|money }}').render(items=items))

try:
    env.from_string("{{ missing }}").render()
except Exception as exc:
    print(type(exc).__name__)
