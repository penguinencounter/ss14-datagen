from typing import Any

from yaml import MappingNode, Node, ScalarNode, SequenceNode

from src.funky_types import MixDict
from src.output import rp
from src.tags import RobustTags as RT, Tags as T


def handle_map(
    map: MappingNode, repr_hint: dict | None
) -> MixDict[Node, Node, str, Any]:
    DEFAULT = "tag:yaml.org,2002:map"
    content: list[tuple[Node, Node]] = map.value
    output: MixDict[Node, Node, str, Any] = MixDict()
    output.secondary |= repr_hint or {}
    for k, v in content:
        output[k] = v
    if map.tag != DEFAULT:
        if map.tag.startswith(RT.typeP):
            output.secondary[RT.type] = map.tag[len(RT.typeP) :]
        else:
            output.secondary[T.tag] = map.tag
    return output


def handle_seq(seq: SequenceNode) -> list[Node] | dict[str, Any]:
    DEFAULT = "tag:yaml.org,2002:seq"
    if seq.tag != DEFAULT:
        rp("[red]unknown seq tag", seq.tag)
        raise ValueError()
    return seq.value


booleans = {
    "true": True,
    "false": False,
    "yes": True,
    "no": False,
    "Yes": True,
    "No": False,
    "on": True,
    "off": False,
    "On": True,
    "Off": False,
    "True": True,
    "False": False,
    "TRUE": True,
    "FALSE": False,
}


def handle_scalar_inner(
    scalar: ScalarNode,
    is_lhs: bool = False,
) -> Any:
    match scalar.tag:
        case "tag:yaml.org,2002:str" | "!type:String":
            return scalar.value
        # If this is on the left, then we can't attach this metadata anyway.
        # If it's on the *right*, then it's a parser bug. (It should just be an '=' string, so treat it like one.)
        case "tag:yaml.org,2002:value":
            return scalar.value
        # Data consumer is responsible for parsing these. Sorry!
        case "tag:yaml.org,2002:timestamp":
            return scalar.value
        case "tag:yaml.org,2002:float" | "!type:Single":
            return float(scalar.value)
        case "tag:yaml.org,2002:int":
            return int(scalar.value)
        case "tag:yaml.org,2002:bool" | "!type:Bool":
            return booleans[scalar.value]
        case "tag:yaml.org,2002:null":
            return None
        case _ if is_lhs:
            rp(
                "[red][bold]bad[/] unexpected scalar node type:",
                scalar.tag,
                "[red]and value",
                scalar.value,
            )
            return {RT.type: "unknown!", T.repr: scalar.value}
        case _:
            result = {}
            if scalar.tag.startswith(RT.typeP):
                result[RT.type] = scalar.tag[len(RT.typeP) :]
            else:
                result[T.tag] = scalar.tag
            if scalar.value != "":
                result[T.repr] = scalar.value
            if T.tag in result or T.repr in result:
                rp(
                    "[yellow]unknown scalar node type:",
                    scalar.tag,
                    "[red]and value",
                    scalar.value,
                )
            return result


def handle_scalar(
    scalar: ScalarNode,
    repr_hint: dict | None = None,
    is_lhs: bool = False,
) -> Any:
    result = handle_scalar_inner(scalar, is_lhs)
    if not is_lhs and repr_hint:
        if isinstance(result, dict):
            return result | repr_hint
        else:
            return {T.repr: result} | repr_hint
    return result


def auto(
    node: Node,
    repr_hint: dict | None = None,
    is_lhs: bool = False,
) -> Any:
    if isinstance(node, MappingNode) and not is_lhs:
        return (
            handle_map(node, repr_hint=repr_hint)
            .mapping(
                lambda k, a, p: auto(k, repr_hint=p, is_lhs=True),
                lambda v, a, p: auto(v, repr_hint=p, is_lhs=False),
            )
            .mix()
        )
    if isinstance(node, SequenceNode) and not is_lhs:
        sequence = handle_seq(node)
        if isinstance(sequence, dict):
            sequence[T.repr] = list(map(auto, sequence[T.repr]))
        else:
            sequence = list(map(auto, sequence))
        return sequence
    if isinstance(node, ScalarNode):
        return handle_scalar(node, repr_hint=repr_hint, is_lhs=is_lhs)
    else:
        rp(f"[red]bad node type in context {'lhs' if is_lhs else 'rhs'}:", node)
        raise TypeError("Nothing appropriate to decode")
