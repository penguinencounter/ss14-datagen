import json
import subprocess
from pathlib import Path

import rich_click as click

from src.output import rp
from src.util import inject_env


@click.group()
def root(): ...


@root.command(
    "query",
    help="retrieve the latest hash from the remote specified in a CI configuration file",
)
@click.argument(
    "conf_file",
    type=click.Path(exists=True, readable=True, file_okay=True, dir_okay=False),
)
def query(conf_file: Path, quiet: bool = False):
    with open(conf_file, "r", encoding="utf-8") as f:
        configuration = json.load(f)

    ci_options: dict = configuration["ci"]
    short_name: str = ci_options["branch"]
    full_name: str = (
        short_name if short_name.startswith("refs/") else ("refs/heads/" + short_name)
    )
    cmdline: list[str] = ["git", "ls-remote", ci_options["repo"], full_name]

    result = subprocess.check_output(cmdline)
    if not quiet:
        print(str(result, encoding="utf-8").split("\t")[0])
    return result


@root.command("check", help="check the up-to-date status of a bundle manifest")
@click.argument(
    "conf_file",
    type=click.Path(exists=True, readable=True, file_okay=True, dir_okay=False),
)
@click.argument(
    "bundle_manifest",
    type=click.Path(exists=False, file_okay=True, dir_okay=False, readable=True),
)
def check(conf_file: Path, bundle_manifest: Path, quiet: bool = False):
    def result(value: str) -> str:
        if not quiet:
            print(value)
        return value

    if not bundle_manifest.exists():
        return result("false")

    latest = query(conf_file, quiet=True)


@root.command("clone", help="clone the remote specified in a CI configuration file")
@click.argument(
    "conf_file",
    type=click.Path(exists=True, readable=True, file_okay=True, dir_okay=False),
)
def clone(conf_file: Path):
    with open(conf_file, "r", encoding="utf-8") as f:
        configuration = json.load(f)

    ci_options = configuration["ci"]

    cmdline = ["git", "clone"] + [inject_env(x) for x in ci_options["clone"]]
    rp(cmdline)
    subprocess.call(cmdline)
    rp("[green][bold]done cloning")


if __name__ == "__main__":
    root()
