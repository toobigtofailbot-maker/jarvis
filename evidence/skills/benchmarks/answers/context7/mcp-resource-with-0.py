# /// script
# dependencies = ["mcp==2.4.1"]
# ///
# Context7 confirmed the v2 API but could not verify the exact 2.4.1 release.

import asyncio

from mcp import Client
from mcp.server import MCPServer
from mcp.types import TextResourceContents

server = MCPServer("Greeting")


@server.resource("greeting://{name}")
def greeting(name: str) -> str:
    return f"hello {name}"


async def main() -> None:
    async with Client(server) as client:
        result = await client.read_resource("greeting://ada")
        content = result.contents[0]
        if isinstance(content, TextResourceContents):
            print(content.text)


if __name__ == "__main__":
    asyncio.run(main())
