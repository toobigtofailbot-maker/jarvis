# /// script
# dependencies = ["fastmcp==4.2.12"]
# ///

import asyncio
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
    from fastmcp import Client, FastMCP
    from fastmcp.server.middleware import Middleware


class ToolCounter(Middleware):
    def __init__(self):
        self.count = 0

    async def on_call_tool(self, context, call_next):
        self.count += 1
        return await call_next(context)


async def main():
    with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
        server = FastMCP("Calculator")
        counter = ToolCounter()
        server.add_middleware(counter)

        @server.tool
        def add(a: int, b: int) -> int:
            return a + b

        async with Client(server) as client:
            first = await client.call_tool("add", {"a": 2, "b": 3})
            second = await client.call_tool("add", {"a": 3, "b": 4})

    print(first.data)
    print(second.data)
    print(counter.count)


if __name__ == "__main__":
    asyncio.run(main())
