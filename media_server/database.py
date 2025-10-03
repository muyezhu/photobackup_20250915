import sqlite3
import os
import threading
import math
from typing import Dict, Optional, List, Any, Tuple
from absl import logging

DATABASE_NAME = "media_cache.sqlite3"
# Use a thread-local storage for database connections
thread_local = threading.local()

def get_db_path(storage_dir: Optional[str] = None) -> str:
    """
    Constructs the absolute path to the SQLite database file.

    This function determines the database path based on the provided `storage_dir`.
    If `storage_dir` is not given, it attempts to fall back to a thread-local
    path or the current working directory, which is not ideal for production.

    Args:
        storage_dir: The directory where the database file is stored. If None,
                     the function will try to find a fallback path.

    Returns:
        The absolute path to the database file.
    """
    if not storage_dir:
        # This is a fallback, ideally storage_dir is always provided
        # from the application's configuration.
        # Trying to infer from a common location if not provided.
        # This might need adjustment based on how server.py sets it up.
        if hasattr(thread_local, 'db_path_for_current_thread') and thread_local.db_path_for_current_thread: # Check specific attribute
            return thread_local.db_path_for_current_thread
        logging.warning("storage_dir not provided to get_db_path, trying to use current dir for DB.")
        # Fallback to a generic name if no storage_dir and no thread-local path available
        # This situation should be rare in a configured application
        return os.path.join(os.getcwd(), DATABASE_NAME)

    # If storage_dir is provided, always use it to construct the path
    return os.path.join(storage_dir, DATABASE_NAME)


def get_db_connection(db_path: str) -> sqlite3.Connection:
    """
    Establishes and returns a database connection for the current thread.

    It uses a thread-local storage to ensure that each thread gets its own
    database connection. If a connection for the current thread and database
    path does not exist, it creates a new one.

    Args:
        db_path: The absolute path to the database file.

    Returns:
        A sqlite3.Connection object for the current thread.
    """
    # Check if the current thread already has a connection, and if it's for the same db_path
    if not hasattr(thread_local, 'connection') or \
       not hasattr(thread_local, 'db_path_for_current_thread') or \
       thread_local.db_path_for_current_thread != db_path:

        logging.info(f"Creating new SQLite connection for thread {threading.get_ident()} to {db_path}")
        # Ensure the directory for the database exists before connecting
        db_dir = os.path.dirname(db_path)
        if db_dir: # Check if db_dir is not empty (i.e., not just a filename in current dir)
             os.makedirs(db_dir, exist_ok=True)

        # Using check_same_thread=False can be risky if connections are shared across threads
        # without external serialization. However, thread_local aims to give each thread its own connection.
        # If using a true connection pool, check_same_thread might be False, but pool handles safety.
        # For direct thread_local usage, check_same_thread=True is safer if each thread strictly owns its conn.
        # Let's assume for now that db_utils is the sole manager of these thread-local conns.
        # If a conn object from thread_local is passed to another thread, issues can occur.
        # Sticking to `check_same_thread=False` as per original plan, but with caution.
        thread_local.connection = sqlite3.connect(db_path, check_same_thread=False)
        thread_local.connection.row_factory = sqlite3.Row # Access columns by name
        thread_local.db_path_for_current_thread = db_path # Store the path for which this connection was made
    return thread_local.connection

def close_db_connection() -> None:
    """
    Closes the database connection for the current thread.

    If a connection exists in the thread-local storage, this function will
    close it and remove the connection attributes from the storage.
    """
    if hasattr(thread_local, 'connection'):
        logging.info(f"Closing SQLite connection for thread {threading.get_ident()} from {getattr(thread_local, 'db_path_for_current_thread', 'N/A')}")
        thread_local.connection.close()
        del thread_local.connection
        if hasattr(thread_local, 'db_path_for_current_thread'):
            del thread_local.db_path_for_current_thread

def init_db(storage_dir: str) -> None:
    """
    Initializes the database by creating the necessary tables and indexes.

    This function should be called at application startup. It ensures that
    the `media_files` table and its indexes are created if they do not exist.

    Args:
        storage_dir: The directory where the database file will be created.
    """
    # This function will be called by the main thread typically at startup.
    # It should establish its own connection, perform setup, and close it.
    # It should not rely on a pre-existing flask_g or shared thread_local connection from elsewhere
    # for its setup task, as it might run before any requests or other threads have started.

    db_path = get_db_path(storage_dir) # Use storage_dir to get the correct path

    # Ensure the directory for the database exists
    db_dir = os.path.dirname(db_path)
    if db_dir: # If db_path includes a directory part
        os.makedirs(db_dir, exist_ok=True)

    # Use a temporary connection for init, not necessarily the thread_local one,
    # or ensure thread_local is correctly setup for the main thread here.
    # For simplicity, let's use a direct connection for this setup task.
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS media_files (
                    sha256_hex TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    original_filename TEXT,
                    file_path TEXT NOT NULL UNIQUE,
                    last_modified REAL NOT NULL,
                    original_creation_date REAL,
                    thumbnail_file TEXT,
                    width INTEGER,
                    height INTEGER,
                    latitude REAL,
                    longitude REAL,
                    city TEXT,
                    country TEXT,
                    mime_type TEXT,
                    filesize INTEGER
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_file_path ON media_files (file_path)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_last_modified ON media_files (last_modified)")
            logging.info(f"Database initialized and media_files table ensured at {db_path}")
    except sqlite3.Error as e:
        logging.error(f"Error initializing database at {db_path}: {e}")
        raise
    finally:
        conn.close()


def add_or_update_media_file(db_path: str, media_data: Dict[str, Any]) -> None:
    """
    Adds a new media file record to the database or updates an existing one.

    This function uses `INSERT OR REPLACE` to manage media file records, using
    the SHA256 hash as the primary key. It also handles cases where a file path
    is associated with a new SHA, deleting the old record.

    Args:
        db_path: The path to the database file.
        media_data: A dictionary containing the media file's metadata.
    """
    conn = get_db_connection(db_path)
    required_fields = ['sha256_hex', 'filename', 'file_path', 'last_modified']
    for field in required_fields:
        if field not in media_data or media_data[field] is None:
            logging.error(f"Required field {field} missing or None in media_data for add_or_update. Data: {media_data}")
            raise ValueError(f"Required field {field} missing or None in media_data")
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("SELECT sha256_hex FROM media_files WHERE file_path = ? AND sha256_hex != ?",
                           (media_data['file_path'], media_data['sha256_hex']))
            existing_sha_for_path = cursor.fetchone()
            if existing_sha_for_path:
                logging.warning(f"File path {media_data['file_path']} was previously associated with SHA {existing_sha_for_path[0]}. Deleting old entry.")
                conn.execute("DELETE FROM media_files WHERE sha256_hex = ?", (existing_sha_for_path[0],))
            columns = [
                'sha256_hex', 'filename', 'original_filename', 'file_path',
                'last_modified', 'original_creation_date', 'thumbnail_file',
                'width', 'height', 'latitude', 'longitude', 'city', 'country',
                'mime_type', 'filesize'
            ]
            values = [media_data.get(col) for col in columns]
            sql = f"INSERT OR REPLACE INTO media_files ({', '.join(columns)}) VALUES ({', '.join(['?'] * len(columns))})"
            conn.execute(sql, values)
    except sqlite3.IntegrityError as e:
        logging.error(f"Integrity error adding/updating media file {media_data.get('file_path')} (SHA: {media_data.get('sha256_hex')}): {e}")
        raise
    except sqlite3.Error as e:
        logging.error(f"Database error adding/updating media file {media_data.get('file_path')}: {e}")
        raise

def get_media_file_by_sha(db_path: str, sha256_hex: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves a media file's metadata from the database by its SHA256 hash.

    Args:
        db_path: The path to the database file.
        sha256_hex: The SHA256 hash of the media file.

    Returns:
        A dictionary containing the media file's metadata, or None if not found.
    """
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM media_files WHERE sha256_hex = ?", (sha256_hex,))
        row = cursor.fetchone()
        return dict(row) if row else None
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving media file by SHA {sha256_hex}: {e}")
        return None

def get_media_file_by_path(db_path: str, file_path: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves a media file's metadata from the database by its file path.

    Args:
        db_path: The path to the database file.
        file_path: The relative path of the media file within the storage directory.

    Returns:
        A dictionary containing the media file's metadata, or None if not found.
    """
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM media_files WHERE file_path = ?", (file_path,))
        row = cursor.fetchone()
        return dict(row) if row else None
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving media file by path {file_path}: {e}")
        return None

def get_all_media_files(db_path: str) -> Dict[str, Dict[str, Any]]:
    """
    Retrieves all media file records from the database.

    Args:
        db_path: The path to the database file.

    Returns:
        A dictionary mapping SHA256 hashes to media file metadata dictionaries.
    """
    conn = get_db_connection(db_path)
    media_dict = {}
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM media_files ORDER BY original_creation_date DESC, filename ASC")
        for row in cursor.fetchall():
            media_dict[row['sha256_hex']] = dict(row)
        return media_dict
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving all media files: {e}")
        return {}

def get_all_file_paths_and_last_modified(db_path: str) -> Dict[str, float]:
    """
    Retrieves a mapping of all file paths to their last modified timestamps.

    Args:
        db_path: The path to the database file.

    Returns:
        A dictionary mapping file paths to their last modified timestamps.
    """
    conn = get_db_connection(db_path)
    paths = {}
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT file_path, last_modified FROM media_files")
        for row in cursor.fetchall():
            paths[row['file_path']] = row['last_modified']
        return paths
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving file paths and last modified times: {e}")
        return {}

def delete_media_file_by_sha(db_path: str, sha256_hex: str) -> bool:
    """
    Deletes a media file record from the database by its SHA256 hash.

    Args:
        db_path: The path to the database file.
        sha256_hex: The SHA256 hash of the media file to delete.

    Returns:
        True if the record was deleted, False otherwise.
    """
    conn = get_db_connection(db_path)
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM media_files WHERE sha256_hex = ?", (sha256_hex,))
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        logging.error(f"Database error deleting media file by SHA {sha256_hex}: {e}")
        return False

def delete_media_file_by_path(db_path: str, file_path: str) -> bool:
    """
    Deletes a media file record from the database by its file path.

    Args:
        db_path: The path to the database file.
        file_path: The relative path of the media file to delete.

    Returns:
        True if the record was deleted, False otherwise.
    """
    conn = get_db_connection(db_path)
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM media_files WHERE file_path = ?", (file_path,))
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        logging.error(f"Database error deleting media file by path {file_path}: {e}")
        return False

def get_file_last_modified(db_path: str, file_path: str) -> Optional[float]:
    """
    Retrieves the last modified timestamp for a specific file path.

    Args:
        db_path: The path to the database file.
        file_path: The relative path of the media file.

    Returns:
        The last modified timestamp as a float, or None if not found.
    """
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT last_modified FROM media_files WHERE file_path = ?", (file_path,))
        row = cursor.fetchone()
        return row['last_modified'] if row else None
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving last_modified for path {file_path}: {e}")
        return None

def get_all_db_file_paths(db_path: str) -> List[str]:
    """
    Retrieves a list of all file paths stored in the database.

    Args:
        db_path: The path to the database file.

    Returns:
        A list of all file paths.
    """
    conn = get_db_connection(db_path)
    paths = []
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT file_path FROM media_files")
        for row in cursor.fetchall():
            paths.append(row['file_path'])
        return paths
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving all file paths: {e}")
        return []

def get_all_shas_and_thumbnails(db_path: str) -> Dict[str, Optional[str]]:
    """
    Retrieves a mapping of all SHA256 hashes to their thumbnail file paths.

    Args:
        db_path: The path to the database file.

    Returns:
        A dictionary mapping SHA256 hashes to their thumbnail file paths.
    """
    conn = get_db_connection(db_path)
    shas_and_thumbnails = {}
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT sha256_hex, thumbnail_file FROM media_files")
        for row in cursor.fetchall():
            shas_and_thumbnails[row['sha256_hex']] = row['thumbnail_file']
        return shas_and_thumbnails
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving SHAs and thumbnail paths: {e}")
        return {}

def update_media_file_fields(db_path: str, sha256_hex: str, fields_to_update: Dict[str, Any]) -> bool:
    """
    Updates specific fields for a media file record in the database.

    Args:
        db_path: The path to the database file.
        sha256_hex: The SHA256 hash of the media file to update.
        fields_to_update: A dictionary of fields and their new values.

    Returns:
        True if the update was successful, False otherwise.
    """
    if not fields_to_update:
        return False
    conn = get_db_connection(db_path)
    valid_columns = [
        'filename', 'original_filename', 'file_path', 'last_modified',
        'original_creation_date', 'thumbnail_file', 'width', 'height',
        'latitude', 'longitude', 'city', 'country', 'mime_type', 'filesize'
    ]
    update_clauses = []
    update_values = []
    for col, val in fields_to_update.items():
        if col in valid_columns:
            update_clauses.append(f"{col} = ?")
            update_values.append(val)
    if not update_clauses:
        return False
    update_values.append(sha256_hex)
    sql = f"UPDATE media_files SET {', '.join(update_clauses)} WHERE sha256_hex = ?"
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute(sql, tuple(update_values))
            return cursor.rowcount > 0 or (cursor.execute("SELECT 1 FROM media_files WHERE sha256_hex = ?", (sha256_hex,)).fetchone() is not None)
    except sqlite3.Error as e:
        logging.error(f"Database error updating fields for SHA {sha256_hex}: {e}")
        return False

def get_all_shas_in_db(db_path: str) -> List[str]:
    """
    Retrieves a list of all SHA256 hashes stored in the database.

    Args:
        db_path: The path to the database file.

    Returns:
        A list of all SHA256 hashes.
    """
    conn = get_db_connection(db_path)
    shas = []
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT sha256_hex FROM media_files")
        for row in cursor.fetchall():
            shas.append(row['sha256_hex'])
        return shas
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving all SHAs: {e}")
        return []

def get_media_files_by_date(db_path: str, target_date: float, use_original_date: bool = True) -> Dict[str, Dict[str, Any]]:
    """
    Retrieves media files from the database that were created on a specific date.
    
    Args:
        db_path: The path to the database file.
        target_date: Unix timestamp representing the target date (will match same calendar day).
        use_original_date: If True, filter by original_creation_date; if False, filter by last_modified.
    
    Returns:
        A dictionary mapping SHA256 hashes to media file metadata dictionaries.
    """
    import datetime
    conn = get_db_connection(db_path)
    media_dict = {}
    
    # Convert the target timestamp to start and end of day
    target_dt = datetime.datetime.fromtimestamp(target_date)
    start_of_day = datetime.datetime(target_dt.year, target_dt.month, target_dt.day)
    end_of_day = start_of_day + datetime.timedelta(days=1)
    start_timestamp = start_of_day.timestamp()
    end_timestamp = end_of_day.timestamp()
    
    date_column = "original_creation_date" if use_original_date else "last_modified"
    
    try:
        cursor = conn.cursor()
        # Handle NULL values in original_creation_date by falling back to last_modified
        if use_original_date:
            query = """
                SELECT * FROM media_files 
                WHERE (original_creation_date >= ? AND original_creation_date < ?)
                   OR (original_creation_date IS NULL AND last_modified >= ? AND last_modified < ?)
                ORDER BY original_creation_date DESC, filename ASC
            """
            cursor.execute(query, (start_timestamp, end_timestamp, start_timestamp, end_timestamp))
        else:
            query = f"""
                SELECT * FROM media_files 
                WHERE {date_column} >= ? AND {date_column} < ?
                ORDER BY {date_column} DESC, filename ASC
            """
            cursor.execute(query, (start_timestamp, end_timestamp))
            
        for row in cursor.fetchall():
            media_dict[row['sha256_hex']] = dict(row)
        return media_dict
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving media files by date: {e}")
        return {}

def get_media_files_by_date_range(db_path: str, start_date: float, end_date: float, 
                                  use_original_date: bool = True) -> Dict[str, Dict[str, Any]]:
    """
    Retrieves media files from the database within a date range.
    
    Args:
        db_path: The path to the database file.
        start_date: Unix timestamp representing the start of the date range (inclusive).
        end_date: Unix timestamp representing the end of the date range (exclusive).
        use_original_date: If True, filter by original_creation_date; if False, filter by last_modified.
    
    Returns:
        A dictionary mapping SHA256 hashes to media file metadata dictionaries.
    """
    conn = get_db_connection(db_path)
    media_dict = {}
    
    date_column = "original_creation_date" if use_original_date else "last_modified"
    
    try:
        cursor = conn.cursor()
        # Handle NULL values in original_creation_date by falling back to last_modified
        if use_original_date:
            query = """
                SELECT * FROM media_files 
                WHERE (original_creation_date >= ? AND original_creation_date < ?)
                   OR (original_creation_date IS NULL AND last_modified >= ? AND last_modified < ?)
                ORDER BY original_creation_date DESC, filename ASC
            """
            cursor.execute(query, (start_date, end_date, start_date, end_date))
        else:
            query = f"""
                SELECT * FROM media_files 
                WHERE {date_column} >= ? AND {date_column} < ?
                ORDER BY {date_column} DESC, filename ASC
            """
            cursor.execute(query, (start_date, end_date))
            
        for row in cursor.fetchall():
            media_dict[row['sha256_hex']] = dict(row)
        return media_dict
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving media files by date range: {e}")
        return {}

def get_media_files_by_location(db_path: str, city: Optional[str] = None, 
                                country: Optional[str] = None, 
                                latitude: Optional[float] = None, 
                                longitude: Optional[float] = None,
                                radius_km: Optional[float] = None) -> Dict[str, Dict[str, Any]]:
    """
    Retrieves media files from the database filtered by location criteria.
    
    Args:
        db_path: The path to the database file.
        city: Optional city name to filter by (case-insensitive).
        country: Optional country name to filter by (case-insensitive).
        latitude: Optional latitude for proximity search.
        longitude: Optional longitude for proximity search.
        radius_km: Optional radius in kilometers for proximity search (requires lat/lon).
    
    Returns:
        A dictionary mapping SHA256 hashes to media file metadata dictionaries.
    """
    conn = get_db_connection(db_path)
    media_dict = {}
    
    try:
        cursor = conn.cursor()
        
        # Build the query based on provided parameters
        conditions = []
        params = []
        
        if city:
            conditions.append("LOWER(city) = LOWER(?)")
            params.append(city)
            
        if country:
            conditions.append("LOWER(country) = LOWER(?)")
            params.append(country)
            
        if latitude is not None and longitude is not None and radius_km is not None:
            # Use Haversine formula for distance calculation
            # This is an approximation but good enough for filtering
            # Earth radius in km
            earth_radius_km = 6371.0
            
            # Convert radius to degrees (rough approximation)
            # 1 degree latitude ≈ 111 km
            lat_range = radius_km / 111.0
            # 1 degree longitude varies by latitude, but we'll use a rough approximation
            lon_range = radius_km / (111.0 * abs(math.cos(math.radians(latitude))) if latitude != 90 and latitude != -90 else 111.0)
            
            # Bounding box filter first (for performance)
            conditions.append("""
                (latitude IS NOT NULL AND longitude IS NOT NULL AND
                 latitude >= ? AND latitude <= ? AND
                 longitude >= ? AND longitude <= ?)
            """)
            params.extend([latitude - lat_range, latitude + lat_range,
                          longitude - lon_range, longitude + lon_range])
            
            # For more accurate filtering, we'll calculate distance in Python
            # after getting the bounding box results
            
        elif latitude is not None or longitude is not None:
            # If only one coordinate is provided, match exact coordinates
            if latitude is not None:
                conditions.append("latitude = ?")
                params.append(latitude)
            if longitude is not None:
                conditions.append("longitude = ?")
                params.append(longitude)
        
        # Build and execute query
        if conditions:
            query = f"""
                SELECT * FROM media_files 
                WHERE {' AND '.join(conditions)}
                ORDER BY original_creation_date DESC, filename ASC
            """
            cursor.execute(query, params)
        else:
            # No location filters specified, return only files with location data
            query = """
                SELECT * FROM media_files 
                WHERE (latitude IS NOT NULL AND longitude IS NOT NULL) 
                   OR city IS NOT NULL 
                   OR country IS NOT NULL
                ORDER BY original_creation_date DESC, filename ASC
            """
            cursor.execute(query)
        
        # Process results
        for row in cursor.fetchall():
            row_dict = dict(row)
            
            # If radius search, calculate actual distance and filter
            if latitude is not None and longitude is not None and radius_km is not None:
                file_lat = row_dict.get('latitude')
                file_lon = row_dict.get('longitude')
                
                if file_lat is not None and file_lon is not None:
                    # Calculate distance using Haversine formula
                    distance = _calculate_distance_km(latitude, longitude, file_lat, file_lon)
                    if distance <= radius_km:
                        media_dict[row['sha256_hex']] = row_dict
            else:
                media_dict[row['sha256_hex']] = row_dict
                
        return media_dict
    except sqlite3.Error as e:
        logging.error(f"Database error retrieving media files by location: {e}")
        return {}

def _calculate_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the distance between two points on Earth using the Haversine formula.
    
    Args:
        lat1, lon1: Coordinates of the first point.
        lat2, lon2: Coordinates of the second point.
    
    Returns:
        Distance in kilometers.
    """
    import math
    
    # Earth's radius in kilometers
    R = 6371.0
    
    # Convert to radians
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    # Haversine formula
    a = math.sin(delta_lat / 2) ** 2 + \
        math.cos(lat1_rad) * math.cos(lat2_rad) * \
        math.sin(delta_lon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c
