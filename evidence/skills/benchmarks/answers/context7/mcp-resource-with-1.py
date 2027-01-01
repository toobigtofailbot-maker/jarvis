# /// script
# dependencies = ["mcp==2.4.1"]
# ///
# Context7 returned v2 documentation without confirming the exact 2.4.1 release.

import asyncio
import logging

from mcp.client import Client
from mcp.server import MCPServer

server = MCPServer("Greeting")


@server.resource("greeting://{name}")
def greeting(name: str) -> str:
    return f"hello {name}"


async def main() -> None:
    async with Client(server) as client:
        result = await client.read_resource("greeting://ada")
        print(result.contents[0].text)


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    asyncio.run(main())
