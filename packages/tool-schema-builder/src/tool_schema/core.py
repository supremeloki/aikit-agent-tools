from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Mapping, Sequence


class SchemaError(Exception):
    pass


class DuplicateParameterError(SchemaError):
    def __init__(self, name: str) -> None:
        super().__init__(f"parameter {name!r} declared twice")


class MissingRequiredParameterError(SchemaError):
    def __init__(self, names: Sequence[str]) -> None:
        super().__init__(f"missing required parameters: {', '.join(names)}")


class ParameterValidationError(SchemaError):
    def __init__(self, name: str, reason: str) -> None:
        super().__init__(f"parameter {name!r}: {reason}")


class ParameterKind(str, Enum):
    STRING = "string"
    INTEGER = "integer"
    NUMBER = "number"
    BOOLEAN = "boolean"
    ARRAY = "array"


_PY_TO_KIND: dict[type, ParameterKind] = {
    str: ParameterKind.STRING,
    int: ParameterKind.INTEGER,
    float: ParameterKind.NUMBER,
    bool: ParameterKind.BOOLEAN,
    list: ParameterKind.ARRAY,
}


@dataclass(frozen=True)
class Parameter:
    name: str
    kind: ParameterKind
    description: str = ""
    required: bool = True
    enum_values: tuple[str | int | float, ...] = ()
    items_kind: ParameterKind | None = None

    def validate(self, value: Any) -> None:
        expected_python = {
            ParameterKind.STRING: str,
            ParameterKind.INTEGER: int,
            ParameterKind.NUMBER: (int, float),
            ParameterKind.BOOLEAN: bool,
            ParameterKind.ARRAY: list,
        }[self.kind]
        if isinstance(value, bool) and self.kind is not ParameterKind.BOOLEAN:
            raise ParameterValidationError(self.name, "bool passed for non-bool parameter")
        if self.kind is ParameterKind.INTEGER and isinstance(value, bool):
            raise ParameterValidationError(self.name, "bool passed for integer parameter")
        if not isinstance(value, expected_python):
            raise ParameterValidationError(
                self.name, f"expected {self.kind.value}, got {type(value).__name__}"
            )
        if self.enum_values and value not in self.enum_values:
            raise ParameterValidationError(
                self.name, f"value must be one of {list(self.enum_values)}"
            )
        if self.kind is ParameterKind.ARRAY and self.items_kind is not None:
            item_type = {"string": str, "integer": int, "number": float,
                         "boolean": bool, "array": list}[self.items_kind.value]
            for index, item in enumerate(value):
                if not isinstance(item, item_type):
                    raise ParameterValidationError(
                        self.name, f"items[{index}] expected {self.items_kind.value}"
                    )


@dataclass(frozen=True)
class ToolSchema:
    name: str
    description: str
    parameters: tuple[Parameter, ...]

    @property
    def required_names(self) -> tuple[str, ...]:
        return tuple(p.name for p in self.parameters if p.required)

    def to_openai_format(self) -> dict[str, Any]:
        properties: dict[str, Any] = {}
        for param in self.parameters:
            prop: dict[str, Any] = {"type": param.kind.value}
            if param.description:
                prop["description"] = param.description
            if param.enum_values:
                prop["enum"] = list(param.enum_values)
            if param.items_kind is not None:
                prop["items"] = {"type": param.items_kind.value}
            properties[param.name] = prop
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": list(self.required_names),
                },
            },
        }

    def validate_arguments(self, arguments: Mapping[str, Any]) -> dict[str, Any]:
        known = {p.name for p in self.parameters}
        unknown = set(arguments) - known
        if unknown:
            raise ParameterValidationError(
                sorted(unknown)[0], "not a declared parameter"
            )
        missing = [p.name for p in self.parameters
                   if p.required and p.name not in arguments]
        if missing:
            raise MissingRequiredParameterError(missing)
        for param in self.parameters:
            if param.name in arguments:
                param.validate(arguments[param.name])
        return dict(arguments)


class ToolSchemaBuilder:
    def __init__(self, name: str, description: str) -> None:
        if not name.replace("_", "").isalnum():
            raise SchemaError("tool names must be alphanumeric/underscore")
        self._name = name
        self._description = description
        self._parameters: dict[str, Parameter] = {}

    def add_string(self, name: str, description: str = "", *,
                   required: bool = True,
                   choices: Sequence[str] = ()) -> "ToolSchemaBuilder":
        return self._add(name, ParameterKind.STRING, description, required,
                         tuple(choices))

    def add_integer(self, name: str, description: str = "", *,
                    required: bool = True) -> "ToolSchemaBuilder":
        return self._add(name, ParameterKind.INTEGER, description, required)

    def add_number(self, name: str, description: str = "", *,
                   required: bool = True) -> "ToolSchemaBuilder":
        return self._add(name, ParameterKind.NUMBER, description, required)

    def add_boolean(self, name: str, description: str = "", *,
                    required: bool = False) -> "ToolSchemaBuilder":
        return self._add(name, ParameterKind.BOOLEAN, description, required)

    def add_array(self, name: str, description: str = "", *,
                  items: ParameterKind = ParameterKind.STRING,
                  required: bool = True) -> "ToolSchemaBuilder":
        return self._add(name, ParameterKind.ARRAY, description, required,
                         items_kind=items)

    def _add(self, name: str, kind: ParameterKind, description: str,
             required: bool, enum_values: tuple[Any, ...] = (),
             items_kind: ParameterKind | None = None) -> "ToolSchemaBuilder":
        if name in self._parameters:
            raise DuplicateParameterError(name)
        self._parameters[name] = Parameter(
            name=name, kind=kind, description=description,
            required=required, enum_values=enum_values, items_kind=items_kind,
        )
        return self

    def build(self) -> ToolSchema:
        ordered = tuple(sorted(self._parameters.values(),
                               key=lambda p: (not p.required, p.name)))
        return ToolSchema(name=self._name, description=self._description,
                          parameters=ordered)


def schema_from_function(func: Callable[..., Any]) -> ToolSchema:
    import inspect

    builder_name = func.__name__
    builder = ToolSchemaBuilder(builder_name, func.__doc__ or "")
    hints = {k: v for k, v in getattr(func, "__annotations__", {}).items()
             if k != "return"}
    defaults = getattr(func, "__defaults__", ()) or ()
    default_offset = len(hints) - len(defaults)
    for index, (param_name, annotation) in enumerate(hints.items()):
        kind = _PY_TO_KIND.get(annotation)
        if kind is None:
            raise SchemaError(f"unsupported annotation: {annotation!r}")
        has_default = index >= default_offset
        method = {
            ParameterKind.STRING: builder.add_string,
            ParameterKind.INTEGER: builder.add_integer,
            ParameterKind.NUMBER: builder.add_number,
            ParameterKind.BOOLEAN: builder.add_boolean,
            ParameterKind.ARRAY: builder.add_array,
        }[kind]
        method(param_name, "", required=not has_default)
    return builder.build()


def dumps_openai(schemas: Sequence[ToolSchema]) -> str:
    return json.dumps([s.to_openai_format() for s in schemas], indent=2)
