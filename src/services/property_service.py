
from typing import Any, Optional

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.database.connection import engine


def search_properties(
    location: Optional[str] = None,
    county: Optional[str] = None,
    property_type: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    keyword: Optional[str] = None,
    limit: int = 10,
) -> dict[str, Any]:
    """
    Search Waridi property listings.

    Searches properties and their structured locations.
    Prices are stored as text in the current database, so
    numeric conversion is performed safely in PostgreSQL.

    Note:
    Price values are treated as stored listing amounts.
    Their pricing basis (total vs per acre) is not assumed.
    """

    if limit < 1 or limit > 50:
        raise ValueError("limit must be between 1 and 50")

    if min_price is not None and min_price < 0:
        raise ValueError("min_price cannot be negative")

    if max_price is not None and max_price < 0:
        raise ValueError("max_price cannot be negative")

    if (
        min_price is not None
        and max_price is not None
        and min_price > max_price
    ):
        raise ValueError("min_price cannot exceed max_price")

    conditions = [
        """
        (
            NULLIF(
                regexp_replace(
                    COALESCE(p.land_price, p.apartment_price, ''),
                    '[^0-9.]',
                    '',
                    'g'
                ),
                ''
            ) ~ '^[0-9]+([.][0-9]+)?$'
        )
        """
    ]

    params: dict[str, Any] = {"limit": limit}

    if location:
        conditions.append(
            """
            (
                pl.city_town ILIKE :location
                OR pl.address ILIKE :location
                OR pl.location_description ILIKE :location
                OR p.apartment_location ILIKE :location
                OR p.address ILIKE :location
                OR p.apartment_name ILIKE :location
            )
            """
        )
        params["location"] = f"%{location.strip()}%"

    if county:
        conditions.append(
            """
            (
                pl.county ILIKE :county
                OR p.apartment_county ILIKE :county
            )
            """
        )
        params["county"] = f"%{county.strip()}%"

    if property_type:
        conditions.append(
            """
            (
                p.apartment_type ILIKE :property_type
                OR p.land_use ILIKE :property_type
            )
            """
        )
        params["property_type"] = f"%{property_type.strip()}%"

    if keyword:
        conditions.append(
            """
            (
                p.apartment_name ILIKE :keyword
                OR p.apartment_description ILIKE :keyword
                OR p.land_use ILIKE :keyword
                OR p.title_deed_status ILIKE :keyword
                OR p.road_access ILIKE :keyword
                OR p.utilities_available ILIKE :keyword
            )
            """
        )
        params["keyword"] = f"%{keyword.strip()}%"

    if min_price is not None:
        conditions.append(
            """
            CAST(
                NULLIF(
                    regexp_replace(
                        COALESCE(p.land_price, p.apartment_price, ''),
                        '[^0-9.]',
                        '',
                        'g'
                    ),
                    ''
                ) AS NUMERIC
            ) >= :min_price
            """
        )
        params["min_price"] = min_price

    if max_price is not None:
        conditions.append(
            """
            CAST(
                NULLIF(
                    regexp_replace(
                        COALESCE(p.land_price, p.apartment_price, ''),
                        '[^0-9.]',
                        '',
                        'g'
                    ),
                    ''
                ) AS NUMERIC
            ) <= :max_price
            """
        )
        params["max_price"] = max_price

    where_clause = " AND ".join(conditions)

    query = text(
        f"""
        SELECT
            p.id,
            p.agent_id,
            p.apartment_name,
            p.apartment_type,
            p.apartment_description,
            p.apartment_price,
            p.land_price,
            p.land_currency,
            p.land_size,
            p.land_size_unit,
            p.land_use,
            p.title_deed_status,
            p.road_access,
            p.utilities_available,
            p.plot_number,
            p.apartment_county,
            p.apartment_location,
            p.address,

            pl.country,
            pl.county AS location_county,
            pl.city_town,
            pl.address AS location_address,
            pl.location_description,
            pl.latitude,
            pl.longitude,

            pf.first_image,
            pf.second_image,
            pf.third_image,
            pf.fourth_image,
            pf.video_path

        FROM public.properties p

        LEFT JOIN LATERAL (
            SELECT *
            FROM public.property_locations location
            WHERE location.property_id = p.id
            ORDER BY
                (
                    NULLIF(location.city_town, '') IS NOT NULL
                    AND NULLIF(location.county, '') IS NOT NULL
                ) DESC,
                location."createdAt" DESC NULLS LAST
            LIMIT 1
        ) pl ON TRUE

        LEFT JOIN LATERAL (
            SELECT *
            FROM public.property_files files
            WHERE files.property_id = p.id
            ORDER BY files.id DESC
            LIMIT 1
        ) pf ON TRUE

        WHERE {where_clause}

        ORDER BY p."createdAt" DESC NULLS LAST, p.id DESC

        LIMIT :limit
        """
    )

    try:
        with engine.connect() as connection:
            result = connection.execute(query, params)

            properties = [
                dict(row)
                for row in result.mappings().all()
            ]

        return {
            "success": True,
            "count": len(properties),
            "filters": {
                "location": location,
                "county": county,
                "property_type": property_type,
                "min_price": min_price,
                "max_price": max_price,
                "keyword": keyword,
            },
            "properties": properties,
        }

    except SQLAlchemyError as error:
        raise RuntimeError(
            "Unable to search property listings in the database."
        ) from error


def get_property_details(property_id: int) -> Optional[dict[str, Any]]:
    """
    Retrieve one property by its database ID.
    """

    if property_id <= 0:
        raise ValueError("property_id must be positive")

    result = search_properties(limit=50)

    for property_data in result["properties"]:
        if property_data["id"] == property_id:
            return property_data

    return None

