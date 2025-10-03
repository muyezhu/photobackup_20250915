"""Utilities for locating the nearest city to a given set of coordinates."""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from importlib import resources
from typing import Iterable, List, Optional


@dataclass(frozen=True)
class LocationEntry:
    """Represents a single geographic location entry."""

    latitude: float
    longitude: float
    city: str
    country: str


class GeoLocator:
    """Locate the city closest to a given latitude and longitude."""

    def __init__(
        self,
        entries: Optional[Iterable[LocationEntry]] = None,
        resource_path: Optional[str] = None,
    ) -> None:
        """Initialise the locator either from explicit entries or a packaged CSV.

        Args:
            entries: Optional iterable of :class:`LocationEntry` objects. When
                provided, these entries will be used instead of loading from the
                packaged CSV file. This is primarily useful for testing.
            resource_path: Optional relative path to the CSV file within the
                package. When omitted, ``data/cities.csv`` is used.
        """

        if entries is not None:
            self._entries: List[LocationEntry] = list(entries)
        else:
            resolved_path = resource_path or "data/cities.csv"
            self._entries = self._load_entries(resolved_path)

        if not self._entries:
            raise ValueError("GeoLocator requires at least one location entry")

    def _load_entries(self, resource_path: str) -> List[LocationEntry]:
        """Load entries from a CSV resource bundled with the package."""

        csv_path = resources.files(__package__) / resource_path
        entries: List[LocationEntry] = []
        with csv_path.open("r", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                try:
                    latitude = float(row["lat"])
                    longitude = float(row["lng"])
                except (TypeError, ValueError, KeyError) as exc:
                    raise ValueError(
                        f"Invalid latitude/longitude values in row: {row}"
                    ) from exc

                try:
                    city = row["city"].strip()
                    country = row["country"].strip()
                except (AttributeError, KeyError) as exc:
                    raise ValueError(f"Missing city or country in row: {row}") from exc

                entries.append(
                    LocationEntry(
                        latitude=latitude,
                        longitude=longitude,
                        city=city,
                        country=country,
                    )
                )

        return entries

    def NearestCity(self, latitude: float, longitude: float) -> LocationEntry:
        """Return the entry closest to the supplied coordinates."""

        return min(
            self._entries,
            key=lambda entry: self._haversine_distance(
                latitude, longitude, entry.latitude, entry.longitude
            ),
        )

    # Provide a PEP-8 compliant alias for callers who prefer snake_case.
    def nearest_city(self, latitude: float, longitude: float) -> LocationEntry:
        return self.NearestCity(latitude, longitude)

    @staticmethod
    def _haversine_distance(
        lat1: float, lon1: float, lat2: float, lon2: float
    ) -> float:
        """Calculate the great-circle distance between two coordinates."""

        radius_km = 6371.0

        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = (
            math.sin(delta_phi / 2) ** 2
            + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return radius_km * c


__all__ = ["GeoLocator", "LocationEntry"]
