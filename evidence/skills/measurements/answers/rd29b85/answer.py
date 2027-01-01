import click
from click.testing import CliRunner


@click.group()
def cli():
    pass


@cli.command()
@click.argument("name")
@click.option("--count", type=int, default=1, envvar="APP_COUNT")
def hello(name, count):
    for _ in range(count):
        click.echo(f"hi {name}")


runner = CliRunner()
first = runner.invoke(cli, ["hello", "ada"], env={"APP_COUNT": "2"})
second = runner.invoke(cli, ["hello", "bob", "--count", "1"])
click.echo(first.output + second.output, nl=False)
