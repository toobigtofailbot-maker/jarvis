# /// script
# dependencies = ["fastmcp==4.2.12"]
# ///

import asyncio
import logging

logging.disable(logging.CRITICAL)

from fastmcp import Client, FastMCP
from fastmcp.server.middleware import Middleware


class ToolCallCounter(Middleware):
    def __init__(self):
        super().__init__()
        self.count = 0

    async def on_call_tool(self, context, call_next):
        self.count += 1
        return await call_next(context)


server = FastMCP("Calculator")
counter = ToolCallCounter()
server.add_middleware(counter)


@server.tool
def add(a: int, b: int) -> int:
    return a + b


async def main():
    async with Client(server) as client:
        for a, b in [(2, 3), (3, 4)]:
            result = await client.call_tool("add", {"a": a, "b": b})
            print(result.data)

    print(counter.count)


if __name__ == "__main__":
    asyncio.run(main())
