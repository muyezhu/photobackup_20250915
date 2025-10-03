import os
import shutil
import tempfile
import time
import unittest
from datetime import datetime, timezone

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from media_server import database as db_utils


class TestDatabaseFilters(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="db_filter_tests_")
        self.db_path = db_utils.get_db_path(self.temp_dir)
        db_utils.init_db(self.temp_dir)

        base_last_modified = time.time()
        samples = [
            {
                'sha256_hex': 'sha-one',
                'filename': 'newyork.jpg',
                'file_path': 'photos/newyork.jpg',
                'last_modified': base_last_modified,
                'original_creation_date': datetime(2023, 1, 1, tzinfo=timezone.utc).timestamp(),
                'city': 'New York',
                'country': 'United States',
                'latitude': 40.7128,
                'longitude': -74.0060,
            },
            {
                'sha256_hex': 'sha-two',
                'filename': 'london.jpg',
                'file_path': 'photos/london.jpg',
                'last_modified': base_last_modified + 1,
                'original_creation_date': datetime(2023, 1, 2, tzinfo=timezone.utc).timestamp(),
                'city': 'London',
                'country': 'United Kingdom',
                'latitude': 51.5072,
                'longitude': -0.1276,
            },
            {
                'sha256_hex': 'sha-three',
                'filename': 'tokyo.jpg',
                'file_path': 'photos/tokyo.jpg',
                'last_modified': base_last_modified + 2,
                'original_creation_date': datetime(2023, 2, 15, tzinfo=timezone.utc).timestamp(),
                'city': 'Tokyo',
                'country': 'Japan',
                'latitude': 35.6762,
                'longitude': 139.6503,
            },
            {
                'sha256_hex': 'sha-four',
                'filename': 'no-date.jpg',
                'file_path': 'photos/no-date.jpg',
                'last_modified': base_last_modified + 3,
                'original_creation_date': None,
                'city': 'Nowhere',
                'country': 'Noland',
                'latitude': None,
                'longitude': None,
            },
        ]

        for sample in samples:
            db_utils.add_or_update_media_file(self.db_path, sample)

    def tearDown(self):
        db_utils.close_db_connection()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        shutil.rmtree(self.temp_dir)

    def test_get_media_files_by_date_supports_string_and_datetime(self):
        string_filtered = db_utils.get_media_files_by_date(self.db_path, '2023-01-02')
        datetime_filtered = db_utils.get_media_files_by_date(
            self.db_path,
            datetime(2023, 1, 2, 12, tzinfo=timezone.utc),
        )

        self.assertEqual({'sha-two'}, set(string_filtered.keys()))
        self.assertEqual({'sha-two'}, set(datetime_filtered.keys()))

    def test_get_media_files_by_date_range_inclusive(self):
        filtered = db_utils.get_media_files_by_date_range(self.db_path, '2023-01-01', '2023-01-31')
        self.assertEqual({'sha-one', 'sha-two'}, set(filtered.keys()))

    def test_get_media_files_by_date_range_invalid_order_raises(self):
        with self.assertRaises(ValueError):
            db_utils.get_media_files_by_date_range(self.db_path, '2023-02-01', '2023-01-01')

    def test_get_media_files_by_location_city_and_country(self):
        filtered = db_utils.get_media_files_by_location(
            self.db_path,
            city='london',
            country='UNITED KINGDOM',
        )
        self.assertEqual({'sha-two'}, set(filtered.keys()))

    def test_get_media_files_by_location_lat_lon_ranges(self):
        filtered = db_utils.get_media_files_by_location(
            self.db_path,
            latitude_range=(34.0, 42.0),
            longitude_range=(-80.0, -70.0),
        )
        self.assertEqual({'sha-one'}, set(filtered.keys()))

    def test_get_media_files_by_location_requires_filter(self):
        with self.assertRaises(ValueError):
            db_utils.get_media_files_by_location(self.db_path)

    def test_get_media_files_by_location_invalid_ranges_raise(self):
        with self.assertRaises(ValueError):
            db_utils.get_media_files_by_location(
                self.db_path,
                latitude_range=(10.0, 5.0),
            )
        with self.assertRaises(ValueError):
            db_utils.get_media_files_by_location(
                self.db_path,
                longitude_range=(2.0, 1.0),
            )


if __name__ == '__main__':
    unittest.main()
