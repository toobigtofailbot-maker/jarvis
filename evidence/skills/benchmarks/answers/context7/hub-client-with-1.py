# /// script
# dependencies = ["huggingface_hub==2.9.0"]
# ///

# Context7 confirmed the factory API for 2.8.0. Version 2.9.0 was unavailable.
import httpx2
from huggingface_hub import model_info, set_client_factory


def handler(request):
    return httpx2.Response(200, json={"id": "org/demo", "downloads": 42})


def client_factory():
    return httpx2.Client(transport=httpx2.MockTransport(handler))


set_client_factory(client_factory)
info = model_info("org/demo")
print(info.id, info.downloads)
