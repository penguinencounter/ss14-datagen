import gzip
import functools
import json
import os
import time
from pathlib import Path
from typing import Callable

import rich_click as click
import yaml
from rich.progress import (
    DownloadColumn,
    Progress,
    TimeElapsedColumn,
    MofNCompleteColumn,
)

import src.layering as layering
import src.yaml2json as yaml2json
from src.output import rp, console, supports_live_output

# Since the C# part of the codebase is doing most of the work resolving partials and
# inheritance
# we just have to convert everything to JSON. It's literally just !type.


def read_yaml(file: Path) -> list[dict]:
    if file.name.endswith(".gz"):
        context = gzip.open(file, "rt", encoding="utf-8")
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
                        f"[green]Parse[/] [cyan]{file.name}[/]: {context.tell()} / "
                        f"{eof} ({context.tell() / eof * 100:.2f}%)",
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
                f"[green]Convert [cyan]{file.name}",
                total=len(seq_content),
            )
            for i, itm in enumerate(seq_content):
                progress.update(tracker, advance=1)
                now = time.time()
                if not supports_live_output and now - last_upd_time > 0.5:
                    last_upd_time = now
                    rp(
                        f"[green]Convert[/] [cyan]{file.name}[/]: {i} / "
                        f"{len(seq_content)} ({i / len(seq_content) * 100:.2f}%)",
                    )
                converted.append(yaml2json.auto(itm))

        if not supports_live_output:
            rp(f"[green]Convert[/] [cyan]{file.name}[/]: [bold green]done[/]")

        return converted


def read_json(file: Path) -> list[dict]:
    if file.name.endswith(".gz"):
        context = gzip.open(file, "rt", encoding="utf-8")
    else:
        context = open(file, "r", encoding="utf-8")
    with context:
        rp(f"[green]Parse[/] [cyan]{file.name}[/]")
        return json.load(context)


def route_file(file: Path) -> Callable[[Path], list[dict]]:
    if file.name.endswith(".yml.gz") or file.name.endswith(".yml"):
        return read_yaml
    elif file.name.endswith(".json.gz") or file.name.endswith(".json"):
        return read_json
    else:
        raise TypeError(f"Unsupported file type for {file}")


@click.command()
@click.argument(
    "output_file",
    type=click.Path(exists=False, dir_okay=False, path_type=Path),
)
@click.argument(
    "source_files",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    nargs=-1,
)
def root(output_file: Path, source_files: tuple[Path, ...]):
    if not source_files:
        rp("[red][bold]Error[/] not enough input files")
        exit(2)
    rp(f"[green]Output[/] [cyan]{output_file}")
    rp(f"[green]Sources[/] [cyan]{" ".join(map(str, source_files))}")

    for file in source_files:
        route_file(file)

    sources: list[list[dict]] = []
    for file in source_files:
        rp(f"[bold blue]Loading[/] [magenta]{file}")
        parser = route_file(file)
        sources.append(parser(file))

    rp("[bold blue]Merging...")
    result = functools.reduce(layering.merge_all, sources)

    rp("[bold blue]Exporting...")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f)

    rp("[bold green]Complete!")


if __name__ == "__main__":
    root()
