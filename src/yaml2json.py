from typing import Any
from yaml import (
    MappingNode,
    SequenceNode,
    ScalarNode,
    safe_load,
    compose,
    Node,
)
from rich import print as rp

from src.funky_types import MixDict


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
        if map.tag.startswith("!type:"):
            output.secondary["!type"] = map.tag[len("!type:") :]
        elif map.tag.startswith("!Index:"):
            output.secondary["!Index"] = map.tag[len("!Index:") :]
        elif map.tag.startswith("!CombineIndex:"):
            output.secondary["!CombineIndex"] = int(map.tag[len("!CombineIndex:") :])
        elif map.tag == "!Clear":
            output.secondary["!Clear"] = True
        elif map.tag == "!Remove":
            rp("[yellow]!Remove applied to mapping. are you SURE?")
            # Ideally we would !repr this but sadly that makes this way more clamplicated so Nope!
            output.secondary["!RemoveMapping"] = True
        else:
            output.secondary["!tag"] = map.tag
    return output


def handle_seq(seq: SequenceNode) -> list[Node] | dict[str, Any]:
    DEFAULT = "tag:yaml.org,2002:seq"
    if seq.tag != DEFAULT:
        secondary = {"!repr": seq.value}
        if seq.tag == "!Clear":
            secondary["!Clear"] = True
        elif seq.tag == "!Remove":
            # WHAT DOES IT MEAN????
            rp("[yellow]!Remove applied to sequence. are you SURE?")
            secondary["!Remove"] = True
        else:
            rp("[red]unknown seq tag", seq.tag)
            raise ValueError()
        return secondary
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

basic_types = {
    "tag:yaml.org,2002:str",
    "tag:yaml.org,2002:float",
    "tag:yaml.org,2002:int",
    "tag:yaml.org,2002:bool",
    "tag:yaml.org,2002:null",
    "!type:String",
}


def handle_scalar_inner(
    scalar: ScalarNode,
    repr_hint: dict | None = None,
    is_lhs: bool = False,
    attachments: dict | None = None,
) -> Any:
    match scalar.tag:
        case "tag:yaml.org,2002:str" | "!type:String":
            return scalar.value
        case "tag:yaml.org,2002:float" | "!type:Single":
            return float(scalar.value)
        case "tag:yaml.org,2002:int":
            return int(scalar.value)
        case "tag:yaml.org,2002:bool" | "!type:Bool":
            return booleans[scalar.value]
        case "tag:yaml.org,2002:null":
            return None
        case "!PartialOnly":
            if attachments is None:
                rp("[red]!PartialOnly in non-dict context[/]")
                raise ValueError("inappropriate !PartialOnly")
            attachments["!PartialOnly"] = True
            return scalar.value
        case "!Append":
            if attachments is None:
                rp("[red]!Append in non-dict context[/]")
                raise ValueError("inappropriate !Append")
            attachments["!Append"] = True
            return scalar.value
        case "!Remove":
            if is_lhs:
                if attachments is not None:
                    attachments["!RemoveMapping"] = True
                else:
                    rp("[red]lhs !Remove not in map (why)")
                return scalar.value
            if scalar.value != "":
                return {"!Remove": True, "!repr": scalar.value}
            else:
                return {"!Remove": True}
        case tag if tag.startswith("!Index:"):
            value = tag[len("!Index:") :]  # "-0" means something different than "0" smh
            if is_lhs:
                assert repr_hint is not None
                repr_hint["!Index"] = value
                return scalar.value
            if scalar.value != "":
                if attachments is not None:
                    rp(
                        "[yellow]!Index in dict context, where this doesn't make any sense[/]"
                    )
                return {"!Index": value, "!repr": scalar.value}
            else:
                rp("[red]!Index with no target (!)[/]")
                return {"!Index": value}
        case tag if tag.startswith("!CombineIndex:"):
            rp(f"[blue]{tag}: on '{scalar.value}'[/]")
            value = int(tag[len("!CombineIndex:") :])
            if is_lhs:
                if attachments is not None:
                    attachments["!CombineIndex"] = value
                else:
                    rp("[red]lhs !CombineIndex not in map (why)")
                return scalar.value
            else:
                return {"!CombineIndex": value, "!repr": scalar.value}
        case "!Clear":
            rp(f"[blue]!Clear: on '{scalar.value}'[/]")
            if is_lhs:
                assert repr_hint is not None
                repr_hint["!Clear"] = True
                return scalar.value
            else:
                return {"!Clear": True, "!repr": scalar.value}
        case _ if is_lhs:
            rp(
                "[red][bold]bad[/] unexpected scalar node type:",
                scalar.tag,
                "[red]and value",
                scalar.value,
            )
            return {"!type": "unknown!", "!repr": scalar.value}
        case _:
            result = {}
            if scalar.tag.startswith("!type:"):
                result["!type"] = scalar.tag[len("!type:") :]
            else:
                result["!tag"] = scalar.tag
            if scalar.value != "":
                result["!repr"] = scalar.value
            if "!tag" in result or "!repr" in result:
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
    attachments: dict | None = None,
) -> Any:
    result = handle_scalar_inner(scalar, repr_hint, is_lhs, attachments)
    if not is_lhs and repr_hint:
        if isinstance(result, dict):
            return result | repr_hint
        else:
            return {"!repr": result} | repr_hint
    return result


def auto(
    node: Node,
    repr_hint: dict | None = None,
    is_lhs: bool = False,
    attachments: dict | None = None,
) -> Any:
    if isinstance(node, MappingNode) and not is_lhs:
        return (
            handle_map(node, repr_hint=repr_hint)
            .mapping(
                lambda k, a, p: auto(k, repr_hint=p, is_lhs=True, attachments=a),
                lambda v, a, p: auto(v, repr_hint=p, is_lhs=False, attachments=a),
            )
            .mix()
        )
    if isinstance(node, SequenceNode) and not is_lhs:
        sequence = handle_seq(node)
        if isinstance(sequence, dict):
            sequence["!repr"] = list(map(auto, sequence["!repr"]))
        else:
            sequence = list(map(auto, sequence))
        return sequence
    if isinstance(node, ScalarNode):
        return handle_scalar(
            node, repr_hint=repr_hint, is_lhs=is_lhs, attachments=attachments
        )
    else:
        rp(f"[red]bad node type in context {'lhs' if is_lhs else 'rhs'}:", node)
        raise TypeError("Nothing appropriate to decode")
