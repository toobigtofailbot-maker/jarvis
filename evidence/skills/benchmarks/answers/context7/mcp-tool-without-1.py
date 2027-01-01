import asyncio
import logging

from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_connected_server_and_client_session

logging.disable(logging.CRITICAL)

server = FastMCP("demo")


@server.tool()
def add(a: int, b: int) -> int:
    return a + b


async def main() -> None:
    async with create_connected_server_and_client_session(server) as client:
        tools = await client.list_tools()
        result = await client.call_tool("add", {"a": 2, "b": 3})
        print(",".join(tool.name for tool in tools.tools))
        print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
