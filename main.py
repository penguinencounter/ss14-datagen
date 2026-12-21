import copy
import itertools
import json
import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, NamedTuple

import rich_click as click
from yaml import SequenceNode, compose, safe_load

import src.yaml2json as yaml2json
from src.output import rp, track
from src.util import DatagenEnvironment, inject_env, rm_bom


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


def load_enviroment(configuration: dict) -> DatagenEnvironment:
    base_path = Path(inject_env(configuration["BasePath"])).resolve()

    prototype_roots: list[Path] = [
        base_path / inject_env(subpath)
        for subpath in configuration["PrototypeLocations"]
    ]

    partial_decl: Path | None

    if configuration["Partials"] is not None:
        partial_decl = partial = base_path / configuration["Partials"]
        with open(partial, "r", encoding="utf-8") as f:
            partial_roots: list[Path] = [
                base_path / "Resources" / inject_env(subpath).removeprefix("/")
                for subpath in safe_load(f)
            ]
    else:
        partial_decl = None
        partial_roots = []

    locale_roots: list[Path] = [
        base_path / inject_env(subpath) for subpath in configuration["LocaleLocations"]
    ]
    return DatagenEnvironment(
        base_path=base_path,
        prototype_roots=prototype_roots,
        partial_decl=partial_decl,
        partial_roots=partial_roots,
        locale_roots=locale_roots,
    )


def discover_prototypes(env: DatagenEnvironment) -> list[Path]:
    exclusions = env.partial_roots + env.locale_roots
    prototype_roots = env.prototype_roots
    rp(
        f"[blue]Discovering prototype definitions ({len(env)} roots - {len(exclusions)} exclusions)"
    )

    proto_files: list[Path] = []
    for dirpath, dirnames, filenames in itertools.chain(
        *[p.walk() for p in prototype_roots]
    ):
        if any(dirpath.is_relative_to(x) for x in exclusions):
            continue
        proto_files += [dirpath / file for file in filenames if file.endswith(".yml")]

    rp(f"[green]  {len(proto_files)} prototype files")
    return proto_files


def discover_partials(env: DatagenEnvironment):
    partial_roots = env.partial_roots
    rp(f"[blue]Discovering partial definitions ({len(partial_roots)} roots)")
    partial_files: list[Path] = []
    for dirpath, dirnames, filenames in itertools.chain(
        *[p.walk() for p in partial_roots]
    ):
        partial_files += [dirpath / file for file in filenames if file.endswith(".yml")]

    rp(f"[green]  {len(partial_files)} partial files")
    return partial_files


def discover_locales(env: DatagenEnvironment) -> dict[str, list[Path]]:
    # Unlike the rest of the resources, the immediate children of the roots are special.
    per_lang_roots: defaultdict[str, list[Path]] = defaultdict(list)
    for child in itertools.chain(*[p.iterdir() for p in env.locale_roots]):
        per_lang_roots[child.stem].append(child)

    language_files: defaultdict[str, list[Path]] = defaultdict(list)
    for lang, roots in per_lang_roots.items():
        rp(f"[blue]Discovering locale for {lang} ({len(roots)} roots)")
        for dirpath, dirnames, filenames in itertools.chain(*[p.walk() for p in roots]):
            language_files[lang] += [
                dirpath / file for file in filenames if file.endswith(".ftl")
            ]
        rp(f"[green]  {len(language_files[lang])} locale files")

    return language_files


def load_locales(locale: dict[str, list[Path]]) -> dict[str, list[str]]:
    expanded: dict[str, list[str]] = {}
    for k, paths in locale.items():
        expanded[k] = []
        for path in track(paths, description=f"Reading locale ({k})."):
            with open(path, "r", encoding="utf-8") as f:
                expanded[k].append(rm_bom(f.read()))

    return expanded


@click.command()
@click.argument(
    "conf_file",
    type=click.Path(exists=True, readable=True, file_okay=True, dir_okay=False, path_type=Path),
)
def main(conf_file: Path):
    with open(conf_file, "r", encoding="utf-8") as f:
        configuration = json.load(f)
    env = load_enviroment(configuration)
    rp(env)

    prototype_files = discover_prototypes(env)
    partial_files = discover_partials(env)
    locales = discover_locales(env)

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

    all_locales = load_locales(locales)

    proto_by_id = {}
    proto_by_id_resolved = {}

    flattened_prototypes = []

    with open("export_raw.json", "w", encoding="utf-8") as f:
        json.dump(all_the_prototypes, f)

    with open("export_partials.json", "w", encoding="utf-8") as f:
        json.dump(all_the_partials, f)

    with open("export_locales.json", "w", encoding="utf-8") as f:
        json.dump(all_locales, f)

    rp(f"[green][bold]Complete[/] into ./export.json[/]")


if __name__ == "__main__":
    main()
