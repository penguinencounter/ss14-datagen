import os
import re
from pathlib import Path
from typing import NamedTuple


def resolve_env(match: re.Match) -> str:
    return os.environ[match.group(1)]


def inject_env(content: str) -> str:
    return re.sub(r"\$\{(\w+)\}", resolve_env, content)


class DatagenEnvironment(NamedTuple):
    base_path: Path
    prototype_roots: list[Path]
    partial_decl: Path | None
    partial_roots: list[Path]
    locale_roots: list[Path]


def rm_bom(content: str) -> str:
    # remove byte order mark
    return re.sub(r"^\ufeff", "", content)
