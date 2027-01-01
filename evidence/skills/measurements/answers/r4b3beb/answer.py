import os

import yaml


class EnvLoader(yaml.SafeLoader):
    pass


def construct_env(loader, node):
    return os.environ[loader.construct_scalar(node)]


EnvLoader.add_constructor("!env", construct_env)

TEXT = "host: !env HOST\nport: 8080"

os.environ["HOST"] = "example.org"
config = yaml.load(TEXT, Loader=EnvLoader)
print(f"{config['host']}:{config['port']}")

try:
    yaml.safe_load(TEXT)
except yaml.YAMLError as exc:
    print(type(exc).__name__)
