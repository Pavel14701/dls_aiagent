from typing import Mapping, Sequence, TypeVar

T_Tool = TypeVar("T_Tool")
T_Node = TypeVar("T_Node", covariant=True)
T_Document = TypeVar("T_Document", contravariant=True)
ParamValue = str | int | float | Sequence[str | int | float]
Params = Mapping[str, ParamValue]
