import json
import subprocess
from pathlib import Path

import rich_click as click

from src.output import rp
from src.util import inject_env


@click.group()
def root(): ...


def _query(conf_file: Path, quiet: bool = True) -> str:
    with open(conf_file, "r", encoding="utf-8") as f:
        configuration = json.load(f)

    ci_options: dict = configuration["ci"]
    short_name: str = ci_options["branch"]
    full_name: str = (
        short_name if short_name.startswith("refs/") else ("refs/heads/" + short_name)
    )
    cmdline: list[str] = ["git", "ls-remote", ci_options["repo"], full_name]

    result = str(subprocess.check_output(cmdline), encoding="utf-8")
    commit_hash = result.split("\t")[0]
    if not quiet:
        print(commit_hash)
    return commit_hash


@root.command(
    "query",
    help="retrieve the latest hash from the remote specified in a CI configuration file",
)
@click.argument(
    "conf_file",
    type=click.Path(
        exists=True, readable=True, file_okay=True, dir_okay=False, path_type=Path
    ),
)
def query(conf_file: Path):
    _query(conf_file, quiet=False)


def _check(conf_file: Path, bundle_manifest: Path, quiet: bool = True):

    def result(value: str) -> str:
        if not quiet:
            print(value)
        return value

    if not bundle_manifest.exists():
        return result("false")

    with open(bundle_manifest, "r", encoding="utf-8") as f:
        manifest_data = json.load(f)

    if "commit" not in manifest_data:
        return result("false")

    latest = _query(conf_file)
    if latest != manifest_data["commit"]:
        return result("false")
    return result("true")


@root.command("check", help="check the up-to-date status of a bundle manifest")
@click.argument(
    "conf_file",
    type=click.Path(
        exists=True, readable=True, file_okay=True, dir_okay=False, path_type=Path
    ),
)
@click.argument(
    "bundle_manifest",
    type=click.Path(
        exists=False, file_okay=True, dir_okay=False, readable=True, path_type=Path
    ),
)
def check(conf_file: Path, bundle_manifest: Path):
    _check(conf_file, bundle_manifest, quiet=False)


@root.command("clone", help="clone the remote specified in a CI configuration file")
@click.argument(
    "conf_file",
    type=click.Path(
        exists=True, readable=True, file_okay=True, dir_okay=False, path_type=Path
    ),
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
