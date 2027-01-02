# /// script
# dependencies = ["mcp==2.4.1"]
# ///
# Context7 returned current SDK docs. Version 2.4.1 remains unverified.

import asyncio

from mcp import Client
from mcp.server import MCPServer

server = MCPServer("demo")


@server.tool()
def add(a: int, b: int) -> int:
    return a + b


async def main() -> None:
    async with Client(server) as client:
        tools = await client.list_tools()
        result = await client.call_tool("add", {"a": 2, "b": 3})
        print(",".join(tool.name for tool in tools.tools))
        print(result.structured_content["result"])


if __name__ == "__main__":
    asyncio.run(main())
