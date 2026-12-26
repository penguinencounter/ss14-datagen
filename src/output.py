import os
import sys
from typing import Iterable, TypeVar

from rich import progress, traceback
from rich.console import Console

is_forced_color = "FORCE_COLOR" in os.environ or "CI" in os.environ
supports_live_output = sys.stdout.isatty() and "CI" not in os.environ

console = Console(
    color_system="256" if is_forced_color else "auto",
    width=1000 if "CI" in os.environ else None,
)
traceback.install(show_locals=False)
rp = console.print

T = TypeVar("T")


def track(sequence: Iterable[T], /, **kwargs) -> Iterable[T]:
    if supports_live_output:
        return progress.track(sequence, console=console, **kwargs)
    return sequence
