# /// script
# requires-python = ">=3.10"
# dependencies = ["textual==8.2.8"]
# ///

import asyncio

from textual.app import App, ComposeResult
from textual.widgets import Button, Label


class CounterApp(App):
    def __init__(self) -> None:
        super().__init__()
        self.count = 0

    def compose(self) -> ComposeResult:
        yield Button("Press me", id="button")
        yield Label("Pressed 0 times", id="counter")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.count += 1
        self.query_one("#counter", Label).update(f"Pressed {self.count} times")


async def main() -> None:
    app = CounterApp()
    async with app.run_test(headless=True) as pilot:
        await pilot.click("#button")
        await pilot.click("#button")
        await pilot.pause()
        label = app.query_one("#counter", Label)

    print(label.content)


if __name__ == "__main__":
    asyncio.run(main())
