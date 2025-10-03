import csv
from dataclasses import dataclass
import math
import importlib.resources

@dataclass
class City:
    """Represents a city with its coordinates and country."""
    latitude: float
    longitude: float
    name: str
    country: str

class GeoLocator:
    """
    A class to find the nearest city to a given set of coordinates from a list of cities.
    """
    def __init__(self):
        self._cities = []
        self._load_cities()

    def _load_cities(self):
        """Loads city data from the bundled CSV file."""
        try:
            with importlib.resources.open_text('geolocator.resources', 'cities.csv') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self._cities.append(City(
                        latitude=float(row['lat']),
                        longitude=float(row['lng']),
                        name=row['city'],
                        country=row['country']
                    ))
        except FileNotFoundError:
            # Fallback for when the package is not installed, e.g., during testing
            try:
                with open('geolocator/resources/cities.csv', 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        self._cities.append(City(
                            latitude=float(row['lat']),
                            longitude=float(row['lng']),
                            name=row['city'],
                            country=row['country']
                        ))
            except FileNotFoundError:
                print("Error: Could not find cities.csv")


    def nearest_city(self, latitude: float, longitude: float) -> City:
        """
        Finds the nearest city to the given latitude and longitude.

        Args:
            latitude: The latitude of the location.
            longitude: The longitude of the location.

        Returns:
            The City object that is closest to the given coordinates.
        """
        if not self._cities:
            return None

        return min(self._cities, key=lambda city: self._haversine_distance(latitude, longitude, city.latitude, city.longitude))

    @staticmethod
    def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculates the Haversine distance between two points on the earth.

        Args:
            lat1: Latitude of the first point.
            lon1: Longitude of the first point.
            lat2: Latitude of the second point.
            lon2: Longitude of the second point.

        Returns:
            The distance in kilometers.
        """
        R = 6371  # Radius of Earth in kilometers

        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)

        dlon = lon2_rad - lon1_rad
        dlat = lat2_rad - lat1_rad

        a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        distance = R * c
        return distance