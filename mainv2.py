import gzip
import json
import os
from pathlib import Path
import time

from rich.progress import (
    DownloadColumn,
    FileSizeColumn,
    Progress,
    TimeElapsedColumn,
    MofNCompleteColumn,
)
import rich_click as click
import yaml

from src.output import rp, console, supports_live_output
import src.yaml2json as yaml2json

# Since the C# part of the codebase is doing most of the work resolving partials and inheritance
# we just have to convert everything to JSON. It's literally just !type.


def read_and_convert(file: Path) -> list[dict]:
    if file.name.endswith(".gz"):
        context = gzip.open(file, "rt", encoding="utf-8")
        # total_size = gzip.
    else:
        context = open(file, "r", encoding="utf-8")
    with context:
        origin = context.tell()
        context.seek(0, os.SEEK_END)
        eof = context.tell()
        context.seek(origin)

        scan = yaml.Loader(context)

        def assertNext(*choices: type):
            assert scan.check_event(choices)
            scan.get_event()

        assertNext(yaml.StreamStartEvent)
        assertNext(yaml.DocumentStartEvent)
        assertNext(yaml.SequenceStartEvent)

        seq_content: list[yaml.Node] = []
        seq = yaml.SequenceNode(tag="tag:yaml.org,2002:seq", value=seq_content)
        index = 0

        last_upd_time = time.time()

        with Progress(
            *Progress.get_default_columns(),
            TimeElapsedColumn(),
            DownloadColumn(),
            console=console,
        ) as progress:
            if not supports_live_output:
                progress.stop()
            tracker = progress.add_task(f"[green]Parse [cyan]{file.name}", total=eof)
            while not scan.check_event(yaml.SequenceEndEvent):
                progress.update(tracker, completed=context.tell())
                now = time.time()
                if not supports_live_output and now - last_upd_time > 0.5:
                    last_upd_time = now
                    rp(
                        f"[green]Parse[/] [cyan]{file.name}[/]: {context.tell()} / {eof} ({context.tell()/eof*100:.2f}%)"
                    )

                resulting_node = scan.compose_node(seq, index)
                if resulting_node is None:
                    rp("[bold red]node is None[/]")
                    raise ValueError("oops")
                seq_content.append(resulting_node)
                index += 1

        if not supports_live_output:
            rp(f"[green]Parse[/] [cyan]{file.name}[/]: [bold green]done[/]")

        assertNext(yaml.SequenceEndEvent)
        assertNext(yaml.DocumentEndEvent)
        assertNext(yaml.StreamEndEvent)

        converted = []

        with Progress(
            *Progress.get_default_columns(),
            TimeElapsedColumn(),
            MofNCompleteColumn(),
            console=console,
        ) as progress:
            if not supports_live_output:
                progress.stop()
            tracker = progress.add_task(
                f"[green]Convert [cyan]{file.name}", total=len(seq_content)
            )
            for i, itm in enumerate(seq_content):
                progress.update(tracker, advance=1)
                now = time.time()
                if not supports_live_output and now - last_upd_time > 0.5:
                    last_upd_time = now
                    rp(
                        f"[green]Convert[/] [cyan]{file.name}[/]: {i} / {len(seq_content)} ({i/len(seq_content)*100:.2f}%)"
                    )
                converted.append(yaml2json.auto(itm))

        if not supports_live_output:
            rp(f"[green]Convert[/] [cyan]{file.name}[/]: [bold green]done[/]")

        return converted


@click.command()
@click.argument(
    "output_file", type=click.Path(exists=False, dir_okay=False, path_type=Path)
)
@click.argument(
    "yaml_files", type=click.Path(exists=True, dir_okay=False, path_type=Path), nargs=-1
)
def root(output_file: Path, yaml_files: tuple[Path, ...]):
    if not yaml_files:
        rp("[red][bold]Error[/] not enough input files")
        exit(2)
    rp(output_file)
    rp(yaml_files)
    for file in yaml_files:
        rp(file)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(read_and_convert(file), f)


if __name__ == "__main__":
    root()
