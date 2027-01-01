# Requires mcp==2.4.1
# Context7 returned current SDK documentation without confirming the exact version.

import asyncio

from mcp.client import Client
from mcp.server import MCPServer
from mcp.server.mcpserver import Context

server = MCPServer("Progress")


@server.tool()
async def work(ctx: Context) -> str:
    await ctx.report_progress(1, total=2)
    await ctx.report_progress(2, total=2)
    return "ok"


async def on_progress(
    progress: float, total: float | None, message: str | None
) -> None:
    print(f"{progress:.0f}/{total:.0f}")


async def main() -> None:
    async with Client(server) as client:
        result = await client.call_tool("work", {}, progress_callback=on_progress)
        print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
