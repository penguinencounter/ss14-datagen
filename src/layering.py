# layering rules (inheritance & partials)
# attach "!src" to mappings to declare what ID owns them (for developers)

import copy
from typing import Any
from src.output import rp
from src.tags import RobustTags as RT, Tags as T


def mapping_strip_tags(mapping: dict) -> dict:
    return {
        k: v
        for k, v in mapping.items()
        if k in ["!type", "!tag"] or not k.startswith("!")
    }


def value_or_repr(item: Any) -> Any:
    if isinstance(item, dict) and T.repr in item:
        return item[T.repr]
    return item


def merge_mappings(bottom: dict, top: dict, inheritance: bool) -> dict:
    # Consider !Clear
    result = copy.deepcopy(bottom) if "!Clear" not in top else {}
    for k, v in mapping_strip_tags(top).items():
        if isinstance(v, dict):
            # Consider !Remove
            if RT.Remove in v:
                if k in result:
                    if T.repr in v:
                        if result[k] == v[T.repr]:
                            del result[k]
                    else:
                        del result[k]
                continue
            if T.RemoveMapping in v:
                if k in result:
                    if result[k] == mapping_strip_tags(v):
                        del result[k]
                continue
        if k in result:
            result[k] = merge_generic(result[k], v)
    if inheritance:
        if "id" in bottom:
            if T.inheritance not in result:
                result[T.inheritance] = []
            result[T.inheritance].append(value_or_repr(bottom["id"]))
        else:
            rp("[yellow]inheritance w/ no id?")
    if T.partial_source in top:
        if T.partials not in result:
            result[T.partials] = []
        result[T.partials].append(top[T.partial_source])
    return result


def merge_generic(bottom: Any, top: Any) -> Any:
    if isinstance(top, dict) and T.repr not in top:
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
