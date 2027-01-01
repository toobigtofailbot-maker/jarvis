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
for args, env in (
    (["hello", "ada"], {"APP_COUNT": "2"}),
    (["hello", "bob", "--count", "1"], None),
):
    result = runner.invoke(cli, args, env=env, catch_exceptions=False)
    click.echo(result.output, nl=False)
