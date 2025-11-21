import unittest
import os
import time
import tempfile
from media_server import database

class TestDatabase(unittest.TestCase):
    def setUp(self):
        # Create a temporary directory for the test database
        self.test_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.test_dir.name, database.DATABASE_NAME)

        # Initialize the database
        database.init_db(self.test_dir.name)

        # Populate with test data
        self.test_data = [
            {
                'sha256_hex': '1', 'filename': 'a.jpg', 'file_path': '/a.jpg', 
                'last_modified': time.time(), 'original_creation_date': 1698300000, # 2023-10-26
                'city': 'New York', 'country': 'USA'
            },
            {
                'sha256_hex': '2', 'filename': 'b.jpg', 'file_path': '/b.jpg', 
                'last_modified': time.time(), 'original_creation_date': 1698386400, # 2023-10-27
                'city': 'New York', 'country': 'USA'
            },
            {
                'sha256_hex': '3', 'filename': 'c.jpg', 'file_path': '/c.jpg', 
                'last_modified': time.time(), 'original_creation_date': 1698472800, # 2023-10-28
                'city': 'London', 'country': 'UK'
            },
            {
                'sha256_hex': '4', 'filename': 'd.jpg', 'file_path': '/d.jpg', 
                'last_modified': time.time(), 'original_creation_date': 1698472800, # 2023-10-28
                'city': 'Paris', 'country': 'France'
            },
            {
                'sha256_hex': '5', 'filename': 'e.jpg', 'file_path': '/e.jpg', 
                'last_modified': time.time(), 'original_creation_date': 1698559200, # 2023-10-29
                'city': 'Paris', 'country': 'France'
            }
        ]
        
        for item in self.test_data:
            database.add_or_update_media_file(self.db_path, item)

    def tearDown(self):
        database.close_db_connection()
        self.test_dir.cleanup()

    def test_get_media_files_by_date(self):
        # Test for a date with one file
        results = database.get_media_files_by_date(self.db_path, 1698300000) # 2023-10-26
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['sha256_hex'], '1')

        # Test for a date with two files
        results = database.get_media_files_by_date(self.db_path, 1698472800) # 2023-10-28
        self.assertEqual(len(results), 2)
        shas = {r['sha256_hex'] for r in results}
        self.assertEqual(shas, {'3', '4'})

        # Test for a date with no files
        results = database.get_media_files_by_date(self.db_path, 1698213600) # 2023-10-25
        self.assertEqual(len(results), 0)

    def test_get_media_files_by_date_range(self):
        # Test range including two dates
        results = database.get_media_files_by_date_range(self.db_path, 1698300000, 1698386400) # 2023-10-26 to 2023-10-27
        self.assertEqual(len(results), 2)
        shas = {r['sha256_hex'] for r in results}
        self.assertEqual(shas, {'1', '2'})

        # Test range including all dates
        results = database.get_media_files_by_date_range(self.db_path, 1698300000, 1698559200) # 2023-10-26 to 2023-10-29
        self.assertEqual(len(results), 5)

        # Test range with no files
        results = database.get_media_files_by_date_range(self.db_path, 1698000000, 1698100000) # 2023-10-22 to 2023-10-23
        self.assertEqual(len(results), 0)

    def test_get_media_files_by_location(self):
        # Test by city with multiple files
        results = database.get_media_files_by_location(self.db_path, city='New York')
        self.assertEqual(len(results), 2)
        shas = {r['sha256_hex'] for r in results}
        self.assertEqual(shas, {'1', '2'})

        # Test by city and country
        results = database.get_media_files_by_location(self.db_path, city='London', country='UK')
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['sha256_hex'], '3')

        # Test by city with specific country, expecting to filter out others
        results = database.get_media_files_by_location(self.db_path, city='Paris', country='France')
        self.assertEqual(len(results), 2)
        shas = {r['sha256_hex'] for r in results}
        self.assertEqual(shas, {'4', '5'})

        # Test for a location with no files
        results = database.get_media_files_by_location(self.db_path, city='Tokyo')
        self.assertEqual(len(results), 0)

        # Test for a city that exists but with wrong country
        results = database.get_media_files_by_location(self.db_path, city='New York', country='UK')
        self.assertEqual(len(results), 0)
        
    def test_date_range_inclusive(self):
        a = {'sha256_hex': 'a', 'filename': 'a.jpg', 'file_path': '/a.jpg',
             'last_modified': time.time(), 'original_creation_date': 1000,
             'city': None, 'country': None}
        b = {'sha256_hex': 'b', 'filename': 'b.jpg', 'file_path': '/b.jpg',
             'last_modified': time.time(), 'original_creation_date': 2000,
             'city': None, 'country': None}
        database.add_or_update_media_file(self.db_path, a)
        database.add_or_update_media_file(self.db_path, b)
        rows = database.get_media_files_by_date_range(self.db_path, 1000, 2000)
        shas = {r['sha256_hex'] for r in rows}
        self.assertEqual(shas, {'a', 'b'})
if __name__ == '__main__':
    unittest.main()