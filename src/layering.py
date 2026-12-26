# So like what if we merged content :right-pointing-hand::left-pointing-hand:

from typing import Any, Callable

from src.output import rp


def merge_mappings(side1: dict, side2: dict, context: str) -> dict:
    intersect = side1.keys() & side2.keys()
    result = side1 | side2
    for k in intersect:
        result[k] = merge_generic(side1[k], side2[k], f"{context}/{k}")
    return result


def merge_sequences(side1: list, side2: list, _: str) -> list:
    return side1 + side2


def merge_sets(side1: list, side2: list, _: str) -> list:
    return list(set(side1) | set(side2))


def merge_seq_value(sequence: list, value: Any, _: str) -> list:
    return [*sequence, value]


def merge_component_list(side1: list[dict], side2: list[dict], context: str) -> list[dict]:
    side1_types, side2_types = [x["type"] for x in side1], [x["type"] for x in side2]
    side1_map, side2_map = {x["type"]: x for x in side1}, {x["type"]: x for x in side2}
    side1k, side2k = side1_map.keys(), side2_map.keys()

    # try to keep ordering for components in common, shove everything else at the end
    return (
        [
            merge_generic(side1_map[k], side2_map[k], f"{context}/!{k}")
            for k in side1_types
            if k in side2_types
        ]
        + [side1_map[k] for k in side1k - side2k]
        + [side2_map[k] for k in side2k - side1k]
    )


def merge_generic(
    side1: Any,
    side2: Any,
    context: str,
    /,
    mappings: Callable[[dict, dict, str], dict] = merge_mappings,
    sequences: Callable[[list, list, str], list] = merge_sequences,
    sequence_mixed: Callable[[list, Any, str], list] = merge_seq_value,
) -> Any:
    if side1 == side2:
        return side1
    if side1 is None and side2 is not None:
        return side2
    if side2 is None and side1 is not None:
        return side1
    if isinstance(side1, dict) and isinstance(side2, dict):
        return mappings(side1, side2, context)
    if isinstance(side1, list) and isinstance(side2, list):
        return sequences(side1, side2, context)
    if isinstance(side1, list):
        return sequence_mixed(side1, side2, context)
    if isinstance(side2, list):
        return sequence_mixed(side2, side1, context)
    rp(f"[red][bold]Conflict[/] [cyan]{context}[/]: {side1} ({type(side1).__name__}) vs {side2} ({type(side2).__name__}), taking 2nd value")
    return side2


def try_merge_sets(side1: Any, side2: Any, context: str):
    return merge_generic(
        side1,
        side2,
        context,
        sequences=lambda a, b, _: list(set(a) | set(b)),
        sequence_mixed=lambda s, i, _: list(set(s) | {i}),
    )


def try_merge_component_list(side1: Any, side2: Any, context: str):
    def abort(_1, _2, ctx):
        raise ValueError(
            f"{ctx}: Mixing sequences and scalars is not supported for lists of components"
        )

    return merge_generic(
        side1, side2, context, sequences=merge_component_list, sequence_mixed=abort
    )


_proto_merge_strat = {"parent": try_merge_sets, "components": try_merge_component_list}


def merge_prototypes(side1: dict, side2: dict, context: str) -> dict:
    if side1 == side2:
        return side1
    # Special handling:
    #   parent -> set merge
    #   components -> merge by type
    intersect = side1.keys() & side2.keys()
    result = side1 | side2
    for k in intersect:
        result[k] = _proto_merge_strat.get(k, merge_generic)(side1[k], side2[k], f"{context}/{k}")
    return result


def merge_all(side1: list[dict], side2: list[dict]) -> list[dict]:
    # key on type & id
    side1_proto = {(x["type"], x["id"]): x for x in side1}
    side2_proto = {(x["type"], x["id"]): x for x in side2}

    side1k = side1_proto.keys()
    side2k = side2_proto.keys()

    return (
        [merge_prototypes(side1_proto[k], side2_proto[k], f"{k[0]}:{k[1]}") for k in side1k & side2k]
        + [side1_proto[k] for k in side1k - side2k]
        + [side2_proto[k] for k in side2k - side1k]
    )
