# /// script
# dependencies = ["textual==8.2.8"]
# ///

import asyncio

from textual.app import App, ComposeResult
from textual.widgets import Button, Label


class CounterApp(App[None]):
    count = 0

    def compose(self) -> ComposeResult:
        yield Button("Press me", id="press")
        yield Label("0", id="count")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.count += 1
        self.query_one("#count", Label).update(str(self.count))


async def main() -> None:
    app = CounterApp()
    async with app.run_test(headless=True) as pilot:
        await pilot.click("#press")
        await pilot.pause(0.5)
        await pilot.click("#press")
        await pilot.pause()
        text = app.query_one("#count", Label).render().plain

    print(text)


if __name__ == "__main__":
    asyncio.run(main())
