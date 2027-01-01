import httpx
from huggingface_hub import model_info, set_client_factory


def mock_handler(request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200,
        json={"id": "org/demo", "downloads": 42},
    )


def client_factory() -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(mock_handler))


set_client_factory(client_factory)
info = model_info("org/demo")
print(info.id, info.downloads)
