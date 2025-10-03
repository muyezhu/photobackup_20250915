import unittest
import os
import shutil
import tempfile
import time
import datetime
import sys

# Add project root to sys.path to allow direct import of media_server
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from media_server import database as db_utils


class TestDatabaseFilters(unittest.TestCase):
    """Test suite for database filtering methods."""
    
    def setUp(self):
        """Set up test database and sample data."""
        self.test_dir = tempfile.mkdtemp(prefix="db_filter_test_")
        self.db_path = db_utils.get_db_path(self.test_dir)
        db_utils.init_db(self.test_dir)
        
        # Create sample media data with various dates and locations
        self.now = time.time()
        self.today = datetime.datetime.now()
        self.yesterday = self.today - datetime.timedelta(days=1)
        self.last_week = self.today - datetime.timedelta(days=7)
        self.last_month = self.today - datetime.timedelta(days=30)
        
        # Sample media files
        self.media_files = [
            # Today's files
            {
                'sha256_hex': 'abc123today1',
                'filename': 'today1.jpg',
                'file_path': 'photos/today1.jpg',
                'last_modified': self.today.timestamp(),
                'original_creation_date': self.today.timestamp(),
                'city': 'New York',
                'country': 'United States',
                'latitude': 40.7128,
                'longitude': -74.0060,
                'mime_type': 'image/jpeg',
                'filesize': 1024
            },
            {
                'sha256_hex': 'abc123today2',
                'filename': 'today2.jpg',
                'file_path': 'photos/today2.jpg',
                'last_modified': self.today.timestamp() + 3600,  # 1 hour later
                'original_creation_date': self.today.timestamp() + 3600,
                'city': 'New York',
                'country': 'United States',
                'latitude': 40.7580,  # Different location in NYC
                'longitude': -73.9855,
                'mime_type': 'image/jpeg',
                'filesize': 2048
            },
            # Yesterday's files
            {
                'sha256_hex': 'def456yesterday1',
                'filename': 'yesterday1.jpg',
                'file_path': 'photos/yesterday1.jpg',
                'last_modified': self.yesterday.timestamp(),
                'original_creation_date': self.yesterday.timestamp(),
                'city': 'Los Angeles',
                'country': 'United States',
                'latitude': 34.0522,
                'longitude': -118.2437,
                'mime_type': 'image/jpeg',
                'filesize': 1536
            },
            # Last week's file
            {
                'sha256_hex': 'ghi789week1',
                'filename': 'week1.jpg',
                'file_path': 'photos/week1.jpg',
                'last_modified': self.last_week.timestamp(),
                'original_creation_date': self.last_week.timestamp(),
                'city': 'London',
                'country': 'United Kingdom',
                'latitude': 51.5074,
                'longitude': -0.1278,
                'mime_type': 'image/jpeg',
                'filesize': 2560
            },
            # Last month's file
            {
                'sha256_hex': 'jkl012month1',
                'filename': 'month1.jpg',
                'file_path': 'photos/month1.jpg',
                'last_modified': self.last_month.timestamp(),
                'original_creation_date': self.last_month.timestamp(),
                'city': 'Paris',
                'country': 'France',
                'latitude': 48.8566,
                'longitude': 2.3522,
                'mime_type': 'image/jpeg',
                'filesize': 3072
            },
            # File with no location data
            {
                'sha256_hex': 'mno345noloc',
                'filename': 'nolocation.jpg',
                'file_path': 'photos/nolocation.jpg',
                'last_modified': self.today.timestamp() - 7200,  # 2 hours ago
                'original_creation_date': self.today.timestamp() - 7200,
                'city': None,
                'country': None,
                'latitude': None,
                'longitude': None,
                'mime_type': 'image/jpeg',
                'filesize': 1280
            },
            # File with only city/country (no coordinates)
            {
                'sha256_hex': 'pqr678cityonly',
                'filename': 'cityonly.jpg',
                'file_path': 'photos/cityonly.jpg',
                'last_modified': self.yesterday.timestamp() - 3600,
                'original_creation_date': self.yesterday.timestamp() - 3600,
                'city': 'Tokyo',
                'country': 'Japan',
                'latitude': None,
                'longitude': None,
                'mime_type': 'image/jpeg',
                'filesize': 1792
            },
            # File with modified date different from creation date
            {
                'sha256_hex': 'stu901modified',
                'filename': 'modified.jpg',
                'file_path': 'photos/modified.jpg',
                'last_modified': self.today.timestamp(),  # Modified today
                'original_creation_date': self.last_week.timestamp(),  # Created last week
                'city': 'Sydney',
                'country': 'Australia',
                'latitude': -33.8688,
                'longitude': 151.2093,
                'mime_type': 'image/jpeg',
                'filesize': 2304
            },
            # File with NULL original_creation_date
            {
                'sha256_hex': 'vwx234nulldate',
                'filename': 'nulldate.jpg',
                'file_path': 'photos/nulldate.jpg',
                'last_modified': self.yesterday.timestamp() + 7200,
                'original_creation_date': None,  # NULL creation date
                'city': 'Berlin',
                'country': 'Germany',
                'latitude': 52.5200,
                'longitude': 13.4050,
                'mime_type': 'image/jpeg',
                'filesize': 1664
            }
        ]
        
        # Add all media files to the database
        for media_data in self.media_files:
            db_utils.add_or_update_media_file(self.db_path, media_data)
    
    def tearDown(self):
        """Clean up test database and directory."""
        db_utils.close_db_connection()
        time.sleep(0.1)  # Give time for SQLite to release file lock
        
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except PermissionError:
                # Retry after a short delay on Windows
                time.sleep(0.5)
                try:
                    os.remove(self.db_path)
                except Exception as e:
                    print(f"Warning: Could not remove test DB {self.db_path}: {e}")
        
        shutil.rmtree(self.test_dir)
    
    def test_get_media_files_by_date_today(self):
        """Test filtering by today's date using original creation date."""
        result = db_utils.get_media_files_by_date(self.db_path, self.today.timestamp())
        
        # Should get today's files plus the modified file (modified today)
        self.assertIn('abc123today1', result)
        self.assertIn('abc123today2', result)
        self.assertIn('mno345noloc', result)  # Created today
        self.assertNotIn('def456yesterday1', result)
        self.assertNotIn('ghi789week1', result)
        
        # Verify the data is complete
        self.assertEqual(result['abc123today1']['city'], 'New York')
        self.assertEqual(result['abc123today1']['country'], 'United States')
    
    def test_get_media_files_by_date_yesterday(self):
        """Test filtering by yesterday's date."""
        result = db_utils.get_media_files_by_date(self.db_path, self.yesterday.timestamp())
        
        self.assertIn('def456yesterday1', result)
        self.assertIn('pqr678cityonly', result)
        self.assertIn('vwx234nulldate', result)  # NULL creation date, falls back to last_modified
        self.assertNotIn('abc123today1', result)
        self.assertNotIn('ghi789week1', result)
    
    def test_get_media_files_by_date_use_last_modified(self):
        """Test filtering by date using last_modified instead of original_creation_date."""
        result = db_utils.get_media_files_by_date(
            self.db_path, self.today.timestamp(), use_original_date=False
        )
        
        # Should get files modified today
        self.assertIn('abc123today1', result)
        self.assertIn('abc123today2', result)
        self.assertIn('stu901modified', result)  # Modified today but created last week
        self.assertNotIn('def456yesterday1', result)
    
    def test_get_media_files_by_date_range_this_week(self):
        """Test filtering by date range for this week."""
        start_of_week = self.today - datetime.timedelta(days=7)
        end_of_week = self.today + datetime.timedelta(days=1)
        
        result = db_utils.get_media_files_by_date_range(
            self.db_path, start_of_week.timestamp(), end_of_week.timestamp()
        )
        
        # Should include today's, yesterday's, and last week's files
        self.assertIn('abc123today1', result)
        self.assertIn('abc123today2', result)
        self.assertIn('def456yesterday1', result)
        self.assertIn('ghi789week1', result)
        self.assertIn('stu901modified', result)  # Created last week
        self.assertIn('vwx234nulldate', result)  # Falls back to last_modified
        self.assertNotIn('jkl012month1', result)  # Too old
        
    def test_get_media_files_by_date_range_last_month(self):
        """Test filtering by date range for last month."""
        start_date = self.last_month - datetime.timedelta(days=1)
        end_date = self.last_month + datetime.timedelta(days=1)
        
        result = db_utils.get_media_files_by_date_range(
            self.db_path, start_date.timestamp(), end_date.timestamp()
        )
        
        # Should only include last month's file
        self.assertIn('jkl012month1', result)
        self.assertNotIn('abc123today1', result)
        self.assertNotIn('def456yesterday1', result)
        self.assertNotIn('ghi789week1', result)
    
    def test_get_media_files_by_date_range_empty(self):
        """Test date range with no matching files."""
        # Date range from 2 months ago
        start_date = self.today - datetime.timedelta(days=60)
        end_date = self.today - datetime.timedelta(days=59)
        
        result = db_utils.get_media_files_by_date_range(
            self.db_path, start_date.timestamp(), end_date.timestamp()
        )
        
        self.assertEqual(len(result), 0)
    
    def test_get_media_files_by_location_city(self):
        """Test filtering by city name."""
        result = db_utils.get_media_files_by_location(self.db_path, city='New York')
        
        self.assertIn('abc123today1', result)
        self.assertIn('abc123today2', result)
        self.assertNotIn('def456yesterday1', result)  # Los Angeles
        self.assertNotIn('ghi789week1', result)  # London
        
        # Test case-insensitive search
        result_lower = db_utils.get_media_files_by_location(self.db_path, city='new york')
        self.assertEqual(len(result), len(result_lower))
        self.assertIn('abc123today1', result_lower)
    
    def test_get_media_files_by_location_country(self):
        """Test filtering by country name."""
        result = db_utils.get_media_files_by_location(self.db_path, country='United States')
        
        self.assertIn('abc123today1', result)  # New York
        self.assertIn('abc123today2', result)  # New York
        self.assertIn('def456yesterday1', result)  # Los Angeles
        self.assertNotIn('ghi789week1', result)  # United Kingdom
        self.assertNotIn('jkl012month1', result)  # France
    
    def test_get_media_files_by_location_city_and_country(self):
        """Test filtering by both city and country."""
        result = db_utils.get_media_files_by_location(
            self.db_path, city='New York', country='United States'
        )
        
        self.assertIn('abc123today1', result)
        self.assertIn('abc123today2', result)
        self.assertNotIn('def456yesterday1', result)  # Different city
        
        # Test non-existent combination
        result_empty = db_utils.get_media_files_by_location(
            self.db_path, city='Paris', country='United States'
        )
        self.assertEqual(len(result_empty), 0)
    
    def test_get_media_files_by_location_coordinates(self):
        """Test filtering by exact coordinates."""
        # Search for exact NYC coordinates
        result = db_utils.get_media_files_by_location(
            self.db_path, latitude=40.7128, longitude=-74.0060
        )
        
        self.assertIn('abc123today1', result)
        self.assertNotIn('abc123today2', result)  # Different coordinates
        self.assertNotIn('def456yesterday1', result)
    
    def test_get_media_files_by_location_radius(self):
        """Test filtering by location with radius."""
        # Search within 10km of Times Square, NYC
        result = db_utils.get_media_files_by_location(
            self.db_path, 
            latitude=40.7580, 
            longitude=-73.9855,
            radius_km=10
        )
        
        # Both NYC locations should be within 10km
        self.assertIn('abc123today1', result)
        self.assertIn('abc123today2', result)
        self.assertNotIn('def456yesterday1', result)  # Los Angeles
        self.assertNotIn('ghi789week1', result)  # London
    
    def test_get_media_files_by_location_large_radius(self):
        """Test filtering with a large radius."""
        # Search within 500km of NYC (should include some East Coast cities)
        result = db_utils.get_media_files_by_location(
            self.db_path,
            latitude=40.7128,
            longitude=-74.0060,
            radius_km=500
        )
        
        self.assertIn('abc123today1', result)
        self.assertIn('abc123today2', result)
        # Los Angeles is about 4000km away, should not be included
        self.assertNotIn('def456yesterday1', result)
        # London is about 5500km away
        self.assertNotIn('ghi789week1', result)
    
    def test_get_media_files_by_location_no_filters(self):
        """Test getting all files with any location data."""
        result = db_utils.get_media_files_by_location(self.db_path)
        
        # Should include all files with location data
        self.assertIn('abc123today1', result)  # Has coordinates and city
        self.assertIn('def456yesterday1', result)  # Has coordinates and city
        self.assertIn('ghi789week1', result)  # Has coordinates and city
        self.assertIn('jkl012month1', result)  # Has coordinates and city
        self.assertIn('pqr678cityonly', result)  # Has city only
        self.assertIn('stu901modified', result)  # Has coordinates and city
        self.assertIn('vwx234nulldate', result)  # Has coordinates and city
        
        # Should NOT include files without location data
        self.assertNotIn('mno345noloc', result)  # No location data
    
    def test_get_media_files_by_location_city_only_no_coords(self):
        """Test filtering files that have city but no coordinates."""
        result = db_utils.get_media_files_by_location(self.db_path, city='Tokyo')
        
        self.assertIn('pqr678cityonly', result)
        self.assertEqual(result['pqr678cityonly']['city'], 'Tokyo')
        self.assertEqual(result['pqr678cityonly']['country'], 'Japan')
        self.assertIsNone(result['pqr678cityonly']['latitude'])
        self.assertIsNone(result['pqr678cityonly']['longitude'])
    
    def test_haversine_distance_calculation(self):
        """Test the Haversine distance calculation."""
        # Test distance between NYC and Los Angeles (approximately 3944 km)
        distance = db_utils._calculate_distance_km(
            40.7128, -74.0060,  # NYC
            34.0522, -118.2437  # LA
        )
        self.assertAlmostEqual(distance, 3944, delta=50)  # Allow 50km tolerance
        
        # Test distance between London and Paris (approximately 344 km)
        distance = db_utils._calculate_distance_km(
            51.5074, -0.1278,  # London
            48.8566, 2.3522    # Paris
        )
        self.assertAlmostEqual(distance, 344, delta=10)  # Allow 10km tolerance
        
        # Test same location (should be 0)
        distance = db_utils._calculate_distance_km(
            40.7128, -74.0060,
            40.7128, -74.0060
        )
        self.assertAlmostEqual(distance, 0, places=2)
    
    def test_date_filter_with_null_creation_date(self):
        """Test that files with NULL original_creation_date fall back to last_modified."""
        # The file with NULL creation date was modified yesterday
        result = db_utils.get_media_files_by_date(
            self.db_path, self.yesterday.timestamp(), use_original_date=True
        )
        
        # Should include the file with NULL creation date (falls back to last_modified)
        self.assertIn('vwx234nulldate', result)
        
        # Verify it's using the last_modified date
        file_data = result['vwx234nulldate']
        self.assertIsNone(file_data['original_creation_date'])
        self.assertIsNotNone(file_data['last_modified'])
    
    def test_combined_filters_integration(self):
        """Test that multiple filter methods can be used together effectively."""
        # Get all files from today
        today_files = db_utils.get_media_files_by_date(self.db_path, self.today.timestamp())
        
        # Get all files from New York
        ny_files = db_utils.get_media_files_by_location(self.db_path, city='New York')
        
        # Intersection should give us today's NYC files
        today_ny_files = set(today_files.keys()) & set(ny_files.keys())
        
        self.assertIn('abc123today1', today_ny_files)
        self.assertIn('abc123today2', today_ny_files)
        self.assertEqual(len(today_ny_files), 2)
    
    def test_empty_database(self):
        """Test filter methods on an empty database."""
        # Create a new empty database
        empty_test_dir = tempfile.mkdtemp(prefix="empty_db_test_")
        empty_db_path = db_utils.get_db_path(empty_test_dir)
        db_utils.init_db(empty_test_dir)
        
        try:
            # Test all filter methods on empty database
            result = db_utils.get_media_files_by_date(empty_db_path, self.today.timestamp())
            self.assertEqual(len(result), 0)
            
            result = db_utils.get_media_files_by_date_range(
                empty_db_path, self.yesterday.timestamp(), self.today.timestamp()
            )
            self.assertEqual(len(result), 0)
            
            result = db_utils.get_media_files_by_location(empty_db_path, city='New York')
            self.assertEqual(len(result), 0)
            
            result = db_utils.get_media_files_by_location(
                empty_db_path, latitude=40.7128, longitude=-74.0060, radius_km=10
            )
            self.assertEqual(len(result), 0)
            
        finally:
            db_utils.close_db_connection()
            if os.path.exists(empty_db_path):
                os.remove(empty_db_path)
            shutil.rmtree(empty_test_dir)
    
    def test_date_range_boundary_conditions(self):
        """Test edge cases for date range filtering."""
        # Test with start_date > end_date (should return empty)
        result = db_utils.get_media_files_by_date_range(
            self.db_path,
            self.today.timestamp(),
            self.yesterday.timestamp()  # End before start
        )
        self.assertEqual(len(result), 0)
        
        # Test with very small range (1 second)
        specific_time = self.today.replace(hour=12, minute=0, second=0, microsecond=0)
        result = db_utils.get_media_files_by_date_range(
            self.db_path,
            specific_time.timestamp(),
            specific_time.timestamp() + 1  # 1 second range
        )
        # Should not match any files (none created in that exact second)
        self.assertEqual(len(result), 0)
        
        # Test with very large range (should get all files)
        result = db_utils.get_media_files_by_date_range(
            self.db_path,
            0,  # Unix epoch
            time.time() + 86400  # Tomorrow
        )
        # Should get all files (9 total)
        self.assertEqual(len(result), 9)


if __name__ == '__main__':
    unittest.main()