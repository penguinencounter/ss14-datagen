import copy
import itertools
import os
from pathlib import Path
import re
from typing import Any

import rich_click as click

from yaml import (
    SequenceNode,
    safe_load,
    compose,
)
import json
from src.output import rp, track

import src.yaml2json as yaml2json
from src.util import inject_env


def mapping_strip_tags(mapping: dict) -> dict:
    return {
        k: v
        for k, v in mapping.items()
        if k in ["!type", "!tag"] or not k.startswith("!")
    }


def merge_mappings(bottom: dict, top: dict) -> dict:
    # Consider !Clear
    result = copy.deepcopy(bottom) if "!Clear" not in top else {}
    for k, v in mapping_strip_tags(top).items():
        if isinstance(v, dict):
            # Consider !Remove
            if "!Remove" in v:
                if k in result:
                    if "!repr" in v:
                        if result[k] == v["!repr"]:
                            del result[k]
                    else:
                        del result[k]
                continue
            if "!RemoveMapping" in v:
                if k in result:
                    if result[k] == mapping_strip_tags(v):
                        del result[k]
                continue
        if k in result:
            result[k] = merge_generic(result[k], v)
    return result


def merge_generic(bottom: Any, top: Any) -> Any:
    if isinstance(top, dict) and "!repr" not in top:
        pass


def resolve_inheritance(
    proto: str, raw: dict[str, dict], cache: dict[str, dict]
) -> dict:
    if proto in cache:
        return cache[proto]
    content = raw[proto]
    if "parent" not in content:
        cache[proto] = content
        return content
    parent_resolution = resolve_inheritance(content["parent"], raw, cache)
    return {}


@click.command()
@click.argument(
    "conf_file",
    type=click.Path(exists=True, readable=True, file_okay=True, dir_okay=False),
)
def main(conf_file: Path):
    with open(conf_file, "r", encoding="utf-8") as f:
        configuration = json.load(f)
    base_path = Path(inject_env(configuration["BasePath"])).resolve()
    rp("base path:", base_path)

    prototypes: list[Path] = [
        base_path / inject_env(subpath) for subpath in configuration["PrototypeLocations"]
    ]
    rp("prototypes:", *prototypes)

    if configuration["Partials"] is not None:
        with open(base_path / configuration["Partials"], "r", encoding="utf-8") as f:
            partials: list[Path] = [
                base_path / "Resources" / inject_env(subpath).removeprefix("/")
                for subpath in safe_load(f)
            ]
    else:
        partials = []
    rp("partials:", *partials)

    prototype_files: list[Path] = []
    for dirpath, dirnames, filenames in itertools.chain(
        *[p.walk() for p in prototypes]
    ):
        if any(dirpath.is_relative_to(x) for x in partials):
            continue
        prototype_files += [
            dirpath / file for file in filenames if file.endswith(".yml")
        ]

    partial_files: list[Path] = []
    for dirpath, dirnames, filenames in itertools.chain(*[p.walk() for p in partials]):
        partial_files += [dirpath / file for file in filenames if file.endswith(".yml")]

    rp(f"[green][bold]{len(prototype_files)}[/] prototype files, excluding partials[/]")

    all_the_prototypes = []
    n_protos_w = len(str(len(prototype_files)))

    for i, file in enumerate(track(prototype_files, description="Reading prototypes.")):
        rp(f"[magenta]{i+1:{n_protos_w}d}/{len(prototype_files)}:", file)
        with open(file, "r", encoding="utf-8") as f:
            data: SequenceNode = compose(f)
            if not isinstance(data, SequenceNode):
                rp("[yellow] skipping (wrong data type, file empty?)")
                continue
            all_the_prototypes += yaml2json.auto(data)

    all_the_partials = []
    n_partials_w = len(str(len(partial_files)))

    for i, file in enumerate(track(partial_files, description="Reading partials.")):
        rp(f"[magenta]{i+1:{n_partials_w}d}/{len(partial_files)}:", file)
        with open(file, "r", encoding="utf-8") as f:
            data: SequenceNode = compose(f)
            if not isinstance(data, SequenceNode):
                rp("[yellow] skipping (wrong data type, file empty?)")
                continue
            all_the_partials += yaml2json.auto(data)

    rp(f"[green][bold]{len(all_the_prototypes)}[/] prototypes[/]")
    rp(f"[green][bold]{len(all_the_partials)}[/] partials[/]")

    proto_by_id = {}
    proto_by_id_resolved = {}

    flattened_prototypes = []

    with open("export_raw.json", "w", encoding="utf-8") as f:
        json.dump(all_the_prototypes, f)

    with open("export_partials.json", "w", encoding="utf-8") as f:
        json.dump(all_the_partials, f)

    rp(f"[green][bold]Complete[/] into ./export.json[/]")


if __name__ == "__main__":
    main()
