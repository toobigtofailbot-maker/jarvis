# /// script
# dependencies = ["textual==8.2.8"]
# ///

import asyncio

from textual.app import App, ComposeResult
from textual.widgets import Button, Label


class CounterApp(App):
    count = 0

    def compose(self) -> ComposeResult:
        yield Button("Press me")
        yield Label("Pressed 0 times")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.count += 1
        self.query_one(Label).update(f"Pressed {self.count} times")


async def main() -> None:
    app = CounterApp()
    async with app.run_test(headless=True) as pilot:
        await pilot.click(Button)
        await pilot.click(Button)
        await pilot.pause()
        text = app.query_one(Label).content
    print(text)


if __name__ == "__main__":
    asyncio.run(main())
