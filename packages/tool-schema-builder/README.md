# tool-schema-builder

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Declarative tool schemas for LLM function calling: fluent builder, OpenAI-format export, strict argument validation, and automatic schema inference from typed Python functions.

## 🚀 Overview

LLM tool calls fail at runtime because nothing validates arguments before execution. `tool-schema-builder` makes the contract explicit: define parameters with kinds, enums, and array item types via a fluent builder; export exactly the JSON shape OpenAI expects; and validate every incoming `arguments` dict before your tool runs — missing required params, unknown keys (prompt-injection surface), wrong types, bad enum values all raise before execution.

## ✨ Features

- **Fluent builder:** `add_string / add_integer / add_number / add_boolean / add_array`
- **Enum constraints:** `choices=["celsius", "fahrenheit"]` exported as JSON `enum` and enforced
- **Array item typing:** `add_array("tags", items=ParameterKind.STRING)` checks every element
- **OpenAI format:** one call to `to_openai_format()` / `dumps_openai()` for the tools payload
- **Strict validation:** required/unknown/type/enum/item checks with precise error messages
- **Bool confusion guard:** `True` rejected for int/string params (Python's `bool ⊂ int` trap)
- **Function inference:** `schema_from_function` reads type hints + defaults
- **Zero dependencies**

## 🚧 Structure

```
tool-schema-builder/
├── src/tool_schema/
│   ├── __init__.py
│   └── core.py
├── tests/
│   └── test_core.py
├── README.md
└── pyproject.toml
```

## 📦 Installation

```bash
git clone https://github.com/supremeloki/tool-schema-builder.git
cd tool-schema-builder
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## 📋 Requirements

- Python 3.11+
- No runtime dependencies

## 🏃 Quick Start

```python
from tool_schema import ToolSchemaBuilder, dumps_openai, schema_from_function

weather = (ToolSchemaBuilder("get_weather", "Fetch weather for a city")
           .add_string("city", "City name")
           .add_string("unit", "Unit", required=False,
                       choices=["celsius", "fahrenheit"])
           .build())

arguments = weather.validate_arguments(llm_output["arguments"])
print(dumps_openai([weather]))

def search(query: str, limit: int = 5): ...
schema = schema_from_function(search)
```

## 🔧 Error Handling

```text
SchemaError
├── DuplicateParameterError         # same parameter declared twice
├── MissingRequiredParameterError   # required args absent from the call
├── ParameterValidationError        # unknown key / wrong type / bad enum / bad items
└── invalid tool name               # non-alphanumeric tool names
```

## 🧪 Testing

```bash
pytest tests/ -v
```

## 📝 Code Quality

- Full type hints (`X | None` style), frozen parameters/schemas
- Zero comments — names carry the meaning
- Validation matrix (missing/unknown/type/enum/items/bool-guard) fully covered

## 📄 License

MIT — see [LICENSE](LICENSE).

## 👤 Author

**Kooroush Masoumi** - [kooroushmasoumi@gmail.com](mailto:kooroushmasoumi@gmail.com)

---

⭐ Star this repo if you find it useful!
