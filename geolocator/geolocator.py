import csv
from dataclasses import dataclass
from haversine import haversine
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

        return min(self._cities, key=lambda city: haversine((latitude, longitude), (city.latitude, city.longitude)))