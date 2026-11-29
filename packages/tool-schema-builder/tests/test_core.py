import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from tool_schema import (
    DuplicateParameterError,
    MissingRequiredParameterError,
    ParameterKind,
    ParameterValidationError,
    SchemaError,
    ToolSchemaBuilder,
    dumps_openai,
    schema_from_function,
)


@pytest.fixture
def weather_schema():
    return (ToolSchemaBuilder("get_weather", "Fetch weather for a city")
            .add_string("city", "City name")
            .add_string("unit", "Temperature unit", required=False,
                        choices=["celsius", "fahrenheit"])
            .build())


def test_builder_rejects_bad_names():
    with pytest.raises(SchemaError):
        ToolSchemaBuilder("bad-name!", "desc")


def test_duplicate_parameter_rejected():
    builder = ToolSchemaBuilder("t", "d").add_string("x")
    with pytest.raises(DuplicateParameterError):
        builder.add_integer("x")


def test_openai_format_shape(weather_schema):
    payload = weather_schema.to_openai_format()
    assert payload["type"] == "function"
    func = payload["function"]
    assert func["name"] == "get_weather"
    assert set(func["parameters"]["required"]) == {"city"}
    assert func["parameters"]["properties"]["city"]["type"] == "string"


def test_enum_exported_in_format(weather_schema):
    props = weather_schema.to_openai_format()["function"]["parameters"]["properties"]
    assert props["unit"]["enum"] == ["celsius", "fahrenheit"]


def test_validate_arguments_accepts_valid(weather_schema):
    cleaned = weather_schema.validate_arguments({"city": "Tehran", "unit": "celsius"})
    assert cleaned["city"] == "Tehran"


def test_missing_required_raises(weather_schema):
    with pytest.raises(MissingRequiredParameterError):
        weather_schema.validate_arguments({"unit": "celsius"})


def test_unknown_argument_rejected(weather_schema):
    with pytest.raises(ParameterValidationError):
        weather_schema.validate_arguments({"city": "X", "hacked": True})


def test_type_mismatch_rejected():
    schema = (ToolSchemaBuilder("scale", "d").add_number("factor")
              .add_boolean("round_off").build())
    with pytest.raises(ParameterValidationError):
        schema.validate_arguments({"factor": "big", "round_off": True})


def test_bool_not_accepted_for_int():
    schema = ToolSchemaBuilder("t", "d").add_integer("count").build()
    with pytest.raises(ParameterValidationError):
        schema.validate_arguments({"count": True})


def test_enum_value_enforced(weather_schema):
    with pytest.raises(ParameterValidationError):
        weather_schema.validate_arguments({"city": "X", "unit": "kelvin"})


def test_array_items_checked():
    schema = (ToolSchemaBuilder("tag", "d")
              .add_array("tags", items=ParameterKind.STRING).build())
    schema.validate_arguments({"tags": ["a", "b"]})
    with pytest.raises(ParameterValidationError):
        schema.validate_arguments({"tags": ["a", 3]})


def test_optional_defaults_sorted_last(weather_schema):
    names = [p.name for p in weather_schema.parameters]
    assert names[0] == "city"


def test_schema_from_function_basic():
    def search(query: str, limit: int, verbose: bool = False) -> list:
        return []

    schema = schema_from_function(search)
    assert schema.name == "search"
    assert "query" in schema.required_names
    assert "verbose" not in schema.required_names


def test_dumps_multiple_schemas(weather_schema):
    text = dumps_openai([weather_schema])
    assert '"get_weather"' in text
    assert '"function"' in text
