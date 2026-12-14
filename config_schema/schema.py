"""Schema-driven validation of a settings mapping.

Types are checked strictly. ``True`` is not an ``int`` here even though Python
says it is, because a device that receives ``debug: 1`` should hear about it
rather than quietly accept a number where a flag belongs. A ``float`` field does
accept an ``int``, since ``10`` and ``10.0`` mean the same setting.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dataclass_field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

KINDS = ("int", "float", "bool", "str", "enum")


def _type_name(value: Any) -> str:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    if isinstance(value, (list, tuple)):
        return "list"
    if isinstance(value, dict):
        return "dict"
    if value is None:
        return "null"
    return type(value).__name__


@dataclass(frozen=True)
class Field:
    """One setting."""

    name: str
    kind: str
    required: bool = True
    default: Any = None
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    choices: Tuple[str, ...] = ()
    max_len: Optional[int] = None

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("field name must not be empty")
        if self.kind not in KINDS:
            raise ValueError(
                "unknown kind %r for %s, known: %s"
                % (self.kind, self.name, ", ".join(KINDS))
            )
        if self.kind == "enum" and not self.choices:
            raise ValueError("enum field %s needs choices" % self.name)
        if self.kind != "enum" and self.choices:
            raise ValueError("choices only apply to enum fields (%s)" % self.name)
        if (
            self.minimum is not None
            and self.maximum is not None
            and self.minimum > self.maximum
        ):
            raise ValueError("minimum above maximum for %s" % self.name)
        if self.max_len is not None and self.max_len < 0:
            raise ValueError("max_len must not be negative for %s" % self.name)
        if self.default is not None and not self._accepts(self.default):
            raise ValueError(
                "default %r is not a valid %s for %s"
                % (self.default, self.kind, self.name)
            )

    def _accepts(self, value: Any) -> bool:
        if self.kind == "int":
            return isinstance(value, int) and not isinstance(value, bool)
        if self.kind == "float":
            return isinstance(value, (int, float)) and not isinstance(value, bool)
        if self.kind == "bool":
            return isinstance(value, bool)
        if self.kind == "str":
            return isinstance(value, str)
        if self.kind == "enum":
            return isinstance(value, str) and value in self.choices
        return False

    def check(self, value: Any) -> Optional[str]:
        """Return an error message for a value, or None when it is acceptable."""
        if not self._accepts(value):
            if self.kind == "enum":
                return "expected one of %s, got %s" % (
                    ", ".join(self.choices),
                    _type_name(value),
                )
            return "expected %s, got %s" % (self.kind, _type_name(value))
        if self.kind in ("int", "float"):
            if self.minimum is not None and value < self.minimum:
                return "must be >= %s, got %s" % (self.minimum, value)
            if self.maximum is not None and value > self.maximum:
                return "must be <= %s, got %s" % (self.maximum, value)
        if self.kind == "str" and self.max_len is not None and len(value) > self.max_len:
            return "must be at most %d characters, got %d" % (self.max_len, len(value))
        return None


@dataclass(frozen=True)
class Error:
    field: str
    message: str

    def __str__(self) -> str:
        return "%s: %s" % (self.field, self.message)


@dataclass
class Report:
    """The outcome of one validation pass."""

    values: Dict[str, Any] = dataclass_field(default_factory=dict)
    errors: List[Error] = dataclass_field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def __bool__(self) -> bool:
        return self.ok

    def messages(self) -> List[str]:
        return [str(error) for error in self.errors]

    def __str__(self) -> str:
        if self.ok:
            return "valid, %d setting(s)" % len(self.values)
        return "invalid, %d problem(s): %s" % (
            len(self.errors),
            "; ".join(str(error) for error in self.errors),
        )


class Schema:
    """An ordered list of fields, validated in one pass."""

    def __init__(self, fields: Iterable[Field], allow_unknown: bool = False) -> None:
        self._fields: List[Field] = list(fields)
        if not self._fields:
            raise ValueError("a schema needs at least one field")
        seen = set()
        for item in self._fields:
            if not isinstance(item, Field):
                raise TypeError("schema entries must be Field instances")
            if item.name in seen:
                raise ValueError("duplicate field %r" % item.name)
            seen.add(item.name)
        self.allow_unknown = bool(allow_unknown)

    @property
    def fields(self) -> List[Field]:
        return list(self._fields)

    def names(self) -> List[str]:
        return [item.name for item in self._fields]

    def validate(self, data: Dict[str, Any]) -> Report:
        """Check ``data`` and return the usable settings plus any errors.

        The input mapping is never modified, and the returned values contain only
        fields the schema declares.
        """
        if not isinstance(data, dict):
            raise TypeError("config must be a dict")
        report = Report()
        for item in self._fields:
            if item.name not in data:
                if item.default is not None:
                    report.values[item.name] = item.default
                elif item.required:
                    report.errors.append(Error(item.name, "is required"))
                continue
            value = data[item.name]
            problem = item.check(value)
            if problem is None:
                report.values[item.name] = value
            else:
                report.errors.append(Error(item.name, problem))
        if not self.allow_unknown:
            known = set(self.names())
            for key in sorted(data):
                if key not in known:
                    report.errors.append(Error(str(key), "is not a known setting"))
        return report
