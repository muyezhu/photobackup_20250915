import unittest
from geolocator.geolocator import GeoLocator, City

class TestGeoLocator(unittest.TestCase):

    def setUp(self):
        """Set up a GeoLocator instance for tests."""
        self.geolocator = GeoLocator()

    def test_city_data_loaded(self):
        """Test that the city data is loaded correctly."""
        # The dummy data has 5 cities
        self.assertEqual(len(self.geolocator._cities), 5)
        # Check if the first city is loaded correctly
        first_city = self.geolocator._cities[0]
        self.assertEqual(first_city.name, "London")
        self.assertEqual(first_city.country, "United Kingdom")
        self.assertAlmostEqual(first_city.latitude, 51.5074)
        self.assertAlmostEqual(first_city.longitude, -0.1278)

    def test_nearest_city_exact_location(self):
        """Test finding the nearest city when given its exact coordinates."""
        # Coordinates of Paris
        lat, lon = 48.8566, 2.3522
        nearest = self.geolocator.nearest_city(lat, lon)
        self.assertEqual(nearest.name, "Paris")

    def test_nearest_city_close_location(self):
        """Test finding the nearest city to a nearby location."""
        # A location very close to London
        lat, lon = 51.5, -0.1
        nearest = self.geolocator.nearest_city(lat, lon)
        self.assertEqual(nearest.name, "London")

    def test_nearest_city_midpoint(self):
        """Test finding the nearest city from a point roughly between two cities."""
        # A point roughly between London and Paris
        lat, lon = 50.1, 1.1
        nearest = self.geolocator.nearest_city(lat, lon)
        # This is closer to Paris
        self.assertEqual(nearest.name, "Paris")

    def test_nearest_city_far_location(self):
        """Test finding the nearest city from a location far from all cities."""
        # A location in the middle of the Pacific Ocean
        lat, lon = 0, -150
        nearest = self.geolocator.nearest_city(lat, lon)
        # This should be Sydney in our small dataset
        self.assertEqual(nearest.name, "Sydney")

    def test_nearest_city_zero_zero(self):
        """Test finding the nearest city from the point (0, 0)."""
        lat, lon = 0, 0
        nearest = self.geolocator.nearest_city(lat, lon)
        # This should be Paris in our small dataset
        self.assertEqual(nearest.name, "Paris")

    def test_nearest_city_south_pole(self):
        """Test finding the nearest city from the south poles."""
        lat, lon = -90, 0
        nearest = self.geolocator.nearest_city(lat, lon)
        # This should be Sydney in our small dataset
        self.assertEqual(nearest.name, "Sydney")

    def test_nearest_city_double_negative(self):
        """Test finding the nearest city from a random point with negative longitude and latitude"""
        lat, lon = -10.756, -85.01
        nearest = self.geolocator.nearest_city(lat, lon)
        # This should be New York in our small dataset
        self.assertEqual(nearest.name, "New York")

if __name__ == '__main__':
    unittest.main()