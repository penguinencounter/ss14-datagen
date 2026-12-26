import json
from pathlib import Path

import rich_click as click

from mainv2 import read_and_convert

@click.command()
@click.argument(
    "output", type=click.Path(exists=False, dir_okay=False, path_type=Path)
)
@click.argument(
    "input", type=click.Path(exists=True, dir_okay=False, path_type=Path)
)
def root(output: Path, input: Path):
    with open(output, "w", encoding="utf-8") as f:
        json.dump(read_and_convert(input), f)


if __name__ == "__main__":
    root()