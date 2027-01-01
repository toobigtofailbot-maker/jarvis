import os

import yaml


class EnvLoader(yaml.SafeLoader):
    pass


def env_constructor(loader, node):
    return os.environ[loader.construct_scalar(node)]


EnvLoader.add_constructor("!env", env_constructor)

os.environ["HOST"] = "example.org"
text = "host: !env HOST\nport: 8080"

config = yaml.load(text, Loader=EnvLoader)
print(f"{config['host']}:{config['port']}")

try:
    yaml.safe_load(text)
except yaml.YAMLError as exc:
    print(type(exc).__name__)
