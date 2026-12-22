# layering rules (inheritance & partials)
# attach "!src" to mappings to declare what ID owns them (for developers)

import copy
from typing import Any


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