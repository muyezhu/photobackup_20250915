import math

import pytest

from media_server.geo_locator import GeoLocator, LocationEntry


def test_geo_locator_loads_packaged_data():
    locator = GeoLocator()

    # Ensure the packaged data was loaded and contains the expected dummy entries.
    cities = {entry.city for entry in locator._entries}
    assert {
        "New York",
        "Los Angeles",
        "London",
        "Sydney",
        "Tokyo",
        "Rio de Janeiro",
    }.issubset(cities)


def test_nearest_city_returns_expected_location():
    locator = GeoLocator()

    # Coordinates near central London should return London as the nearest city.
    london_entry = locator.NearestCity(51.509, -0.118)

    assert isinstance(london_entry, LocationEntry)
    assert london_entry.city == "London"
    assert london_entry.country == "United Kingdom"


def test_nearest_city_with_custom_entries():
    entries = [
        LocationEntry(latitude=0.0, longitude=0.0, city="Origin", country="Nowhere"),
        LocationEntry(
            latitude=0.0,
            longitude=90.0,
            city="East",
            country="Nowhere",
        ),
    ]
    locator = GeoLocator(entries=entries)

    nearest = locator.NearestCity(0.0, 1.0)
    assert nearest.city == "Origin"


def test_geo_locator_requires_entries():
    with pytest.raises(ValueError):
        GeoLocator(entries=[])


def test_haversine_distance_matches_expected_value():
    locator = GeoLocator()
    new_york = locator.NearestCity(40.7128, -74.0060)

    # Distance between New York and London is roughly 5570 km.
    london = next(entry for entry in locator._entries if entry.city == "London")
    distance = locator._haversine_distance(
        new_york.latitude,
        new_york.longitude,
        london.latitude,
        london.longitude,
    )

    assert math.isclose(distance, 5570, rel_tol=0.05)
