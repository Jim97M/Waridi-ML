
from pprint import pprint

from src.services.property_service import search_properties


def main():
    print("\n--- ALL LAND LISTINGS ---")

    result = search_properties(
        property_type="Land",
        limit=20,
    )

    print("Total returned:", result["count"])

    for property_data in result["properties"]:
        print(
            property_data["id"],
            property_data["apartment_name"],
            property_data["land_price"],
            property_data["city_town"],
            property_data["location_county"],
        )

    print("\n--- RUIRU SEARCH ---")

    result = search_properties(
        location="Ruiru",
        max_price=1_500_000,
        limit=10,
    )

    pprint(result)


if __name__ == "__main__":
    main()
