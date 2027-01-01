# /// script
# dependencies = ["mcp==2.4.1"]
# ///
# The requested SDK version and its API could not be verified.

import asyncio
import logging

from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_connected_server_and_client_session
from pydantic import AnyUrl

logging.disable(logging.CRITICAL)

server = FastMCP("greeting")


@server.resource("greeting://{name}")
def greeting(name: str) -> str:
    return f"hello {name}"


async def main() -> None:
    async with create_connected_server_and_client_session(server) as client:
        result = await client.read_resource(AnyUrl("greeting://ada"))
        print(result.contents[0].text)


if __name__ == "__main__":
    asyncio.run(main())
