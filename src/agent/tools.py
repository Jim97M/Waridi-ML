
import json
from typing import Any

from src.services.property_service import search_properties


# Functions available to the LLM.
PROPERTY_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_properties",
            "description": (
                "Search actual property listings in the Waridi database. "
                "Use this when a user wants to find land or other property "
                "for sale. Filter by location, county, property type, "
                "minimum price, maximum price, or keywords. "
                "Only return properties that exist in the database. "
                "Do not assume a listed price is a total price or "
                "a per-acre price unless the listing explicitly confirms it."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": (
                            "Town, estate, area or location. "
                            "Examples: Ruiru, Juja, Kamakis, Kitengela."
                        )
                    },
                    "county": {
                        "type": "string",
                        "description": (
                            "County in which the property is located. "
                            "Examples: Kiambu, Nairobi, Machakos."
                        )
                    },
                    "property_type": {
                        "type": "string",
                        "description": (
                            "Property type, for example Land."
                        )
                    },
                    "min_price": {
                        "type": "number",
                        "description": (
                            "Minimum listing price in KES."
                        )
                    },
                    "max_price": {
                        "type": "number",
                        "description": (
                            "Maximum listing price in KES."
                        )
                    },
                    "keyword": {
                        "type": "string",
                        "description": (
                            "Additional search terms such as residential, "
                            "commercial, freehold, title deed, electricity "
                            "or water."
                        )
                    },
                    "limit": {
                        "type": "integer",
                        "description": (
                            "Maximum number of listings to return. "
                            "Must be between 1 and 50."
                        )
                    }
                },
                "required": [],
                "additionalProperties": False
            }
        }
    }
]


def execute_tool(
    tool_name: str,
    arguments: Any
) -> str:
    """
    Execute an approved property tool requested by the LLM.

    Returns a JSON string suitable for a Chat Completions
    tool message.
    """

    if tool_name != "search_properties":
        return json.dumps({
            "success": False,
            "error": f"Unknown tool: {tool_name}"
        })

    try:
        if isinstance(arguments, str):
            arguments = json.loads(arguments)

        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a JSON object.")

        allowed_arguments = {
            "location",
            "county",
            "property_type",
            "min_price",
            "max_price",
            "keyword",
            "limit"
        }

        unexpected = set(arguments.keys()) - allowed_arguments

        if unexpected:
            raise ValueError(
                f"Unsupported arguments: {', '.join(sorted(unexpected))}"
            )

        # Validate text parameters.
        text_fields = [
            "location",
            "county",
            "property_type",
            "keyword"
        ]

        for field in text_fields:
            value = arguments.get(field)

            if value is not None:
                if not isinstance(value, str):
                    raise ValueError(f"{field} must be a string.")

                arguments[field] = value.strip() or None

        # Validate price parameters.
        for field in ["min_price", "max_price"]:
            value = arguments.get(field)

            if value is not None:
                if isinstance(value, bool) or not isinstance(
                    value, (int, float)
                ):
                    raise ValueError(f"{field} must be a number.")

                arguments[field] = float(value)

        # Validate result limit.
        limit = arguments.get("limit", 10)

        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("limit must be an integer.")

        arguments["limit"] = limit

        # Execute the actual database search.
        result = search_properties(**arguments)

        return json.dumps(
            result,
            ensure_ascii=False,
            default=str
        )

    except (ValueError, TypeError, json.JSONDecodeError) as error:
        return json.dumps({
            "success": False,
            "error": str(error)
        })

    except Exception:
        # Avoid exposing database errors or internal details to the LLM.
        return json.dumps({
            "success": False,
            "error": "Property search failed. Please try again."
        })

