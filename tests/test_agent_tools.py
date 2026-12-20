
import json

from src.agent.tools import PROPERTY_TOOLS, execute_tool


def main():
    print("\n--- AVAILABLE TOOLS ---")

    for tool in PROPERTY_TOOLS:
        print(tool["function"]["name"])

    print("\n--- TEST PROPERTY SEARCH TOOL ---")

    arguments = {
        "location": "Ruiru",
        "max_price": 1500000,
        "property_type": "Land",
        "limit": 10
    }

    response = execute_tool(
        "search_properties",
        arguments
    )

    result = json.loads(response)

    print("Success:", result["success"])
    print("Count:", result["count"])

    for property_data in result["properties"]:
        print(
            property_data["id"],
            property_data["apartment_name"],
            property_data["land_price"],
            property_data["city_town"]
        )

    print("\n--- TEST INVALID TOOL ---")

    invalid_response = execute_tool(
        "delete_properties",
        {}
    )

    print(json.loads(invalid_response))


if __name__ == "__main__":
    main()

