from __future__ import annotations

from typing import Any, Callable, Generic, Mapping, Protocol, TypeVar

K = TypeVar("K")
V = TypeVar("V")
XK = TypeVar("XK")
XV = TypeVar("XV")

R1 = TypeVar("R1")
R2 = TypeVar("R2")

T = TypeVar("T")
R = TypeVar("R")


class Mixer(Generic[T, R, XK, XV], Protocol):  # type: ignore
    def __call__(
        self, value: T, attachments: dict[XK, XV], passthrough: dict[Any, Any], /
    ) -> R: ...


class MixDict(Generic[K, V, XK, XV], dict[K, V]):
    secondary: dict[XK, XV]

    def __init__(self):
        super().__init__(self)
        self.secondary = {}

    @classmethod
    def combine(cls, primary: dict[K, V], secondary: dict[XK, XV]):
        obj = MixDict()
        obj.update(primary)
        obj.secondary.update(secondary)
        return obj

    def attach(self, k: XK, v: XV):
        self.secondary[k] = v

    def mix(self) -> dict[K | XK, V | XV]:
        return self.secondary | self

    def mapping(
        self, keys: Mixer[K, R1, XK, XV], values: Mixer[V, R2, XK, XV]
    ) -> MixDict[R1, R2, XK, XV]:
        result_attachments = self.secondary.copy()
        result_dict = {}
        for k, v in self.items():
            passthrough = {}
            the_k = keys(k, result_attachments, passthrough)
            the_v = values(v, result_attachments, passthrough)
            result_dict[the_k] = the_v
        return MixDict.combine(result_dict, result_attachments)
