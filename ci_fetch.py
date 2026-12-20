import json
from pathlib import Path
import subprocess

import rich_click as click
from src.output import rp
from src.util import inject_env


@click.command()
@click.argument(
    "conf_file",
    type=click.Path(exists=True, readable=True, file_okay=True, dir_okay=False),
)
def main(conf_file: Path):
    with open(conf_file, "r", encoding="utf-8") as f:
        configuration = json.load(f)

    ci_options = configuration["ci"]

    cmdline = ["git", "clone"] + [inject_env(x) for x in ci_options["clone"]]
    rp(cmdline)
    subprocess.call(cmdline)
    rp("[green][bold]done cloning")


if __name__ == "__main__":
    main()