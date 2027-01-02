# /// script
# dependencies = ["huggingface_hub==2.9.0"]
# ///

from huggingface_hub import model_info, set_client_factory
from huggingface_hub.utils import httpx


def handler(request):
    return httpx.Response(200, json={"id": "org/demo", "downloads": 42})


def client_factory():
    return httpx.Client(transport=httpx.MockTransport(handler), trust_env=False)


set_client_factory(client_factory)
info = model_info("org/demo")
print(info.id, info.downloads)
