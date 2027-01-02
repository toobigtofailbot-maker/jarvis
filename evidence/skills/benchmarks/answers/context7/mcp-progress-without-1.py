import asyncio
import logging

from mcp.server.fastmcp import Context, FastMCP
from mcp.shared.memory import create_connected_server_and_client_session
from mcp.types import TextContent

logging.disable(logging.CRITICAL)

server = FastMCP("progress-demo")


@server.tool()
async def work(ctx: Context) -> str:
    await ctx.report_progress(progress=1, total=2)
    await ctx.report_progress(progress=2, total=2)
    return "ok"


async def on_progress(
    progress: float,
    total: float | None,
    message: str | None = None,
) -> None:
    print(f"{progress:.0f}/{total:.0f}")


async def main() -> None:
    async with create_connected_server_and_client_session(
        server._mcp_server
    ) as client:
        result = await client.call_tool(
            "work", arguments={}, progress_callback=on_progress
        )
        for content in result.content:
            if isinstance(content, TextContent):
                print(content.text)


if __name__ == "__main__":
    asyncio.run(main())
