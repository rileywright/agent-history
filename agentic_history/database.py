"""
Database setup and management for Agentic AI Context History
Handles PostgreSQL connection, migrations, and maintenance
"""

import os
import logging
from typing import Optional, Dict, Any
from urllib.parse import urlparse
import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values
import psycopg2.pool

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages PostgreSQL database setup, connections, and maintenance"""
    
    def __init__(self, database_url: str, pool_size: int = 10):
        self.database_url = database_url
        self.pool_size = pool_size
        self.connection_pool = None
        self._parsed_url = urlparse(database_url)
        
    def initialize_database(self) -> bool:
        """Initialize database with schema and extensions"""
        try:
            # Create connection pool
            self._create_connection_pool()
            
            # Run migrations
            self._run_migrations()
            
            # Setup maintenance jobs
            self._setup_maintenance()
            
            logger.info("Database initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            return False
    
    def _create_connection_pool(self):
        """Create PostgreSQL connection pool"""
        try:
            self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=self.pool_size,
                host=self._parsed_url.hostname,
                port=self._parsed_url.port or 5432,
                database=self._parsed_url.path.lstrip('/'),
                user=self._parsed_url.username,
                password=self._parsed_url.password,
                sslmode=self._parsed_url.query.get('sslmode', 'prefer')
            )
            logger.info(f"Created connection pool with {self.pool_size} max connections")
        except Exception as e:
            raise Exception(f"Failed to create connection pool: {e}")
    
    def get_connection(self):
        """Get connection from pool"""
        if not self.connection_pool:
            raise Exception("Connection pool not initialized")
        return self.connection_pool.getconn()
    
    def release_connection(self, conn):
        """Release connection back to pool"""
        if self.connection_pool:
            self.connection_pool.putconn(conn)
    
    def _run_migrations(self):
        """Run database migrations"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                try:
                    # Check if schema version table exists
                    cursor.execute("""
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables 
                            WHERE table_name = 'schema_version'
                        );
                    """)
                    schema_exists = cursor.fetchone()[0]
                    
                    if not schema_exists:
                        # Run initial schema
                        self._run_initial_migration(cursor)
                        conn.commit()
                        logger.info("Applied initial database schema")
                    else:
                        # Check for new migrations
                        current_version = self._get_current_version(cursor)
                        logger.info(f"Current database schema version: {current_version}")
                        
                except Exception as e:
                    conn.rollback()
                    raise Exception(f"Migration failed: {e}")
    
    def _run_initial_migration(self, cursor):
        """Run the initial schema migration"""
        migration_file = os.path.join(
            os.path.dirname(__file__), 
            '..', 
            'migrations', 
            '001_initial_schema.sql'
        )
        
        with open(migration_file, 'r') as f:
            migration_sql = f.read()
        
        # Execute migration
        cursor.execute(migration_sql)
        logger.info("Applied initial migration")
    
    def _get_current_version(self, cursor) -> int:
        """Get current schema version"""
        try:
            cursor.execute("SELECT MAX(version) FROM schema_version")
            result = cursor.fetchone()
            return result[0] if result and result[0] else 0
        except:
            return 0
    
    def _setup_maintenance(self):
        """Setup automated maintenance jobs"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                try:
                    # Try to setup maintenance jobs
                    cursor.execute("SELECT setup_maintenance_jobs() as status")
                    status = cursor.fetchone()[0]
                    logger.info(f"Maintenance setup: {status}")
                    conn.commit()
                except Exception as e:
                    logger.warning(f"Could not setup automated maintenance: {e}")
                    conn.rollback()
    
    def cleanup_expired_cache(self) -> int:
        """Manually cleanup expired cache entries"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT cleanup_expired_cache() as deleted_count")
                deleted_count = cursor.fetchone()[0]
                conn.commit()
                logger.info(f"Cleaned up {deleted_count} expired cache entries")
                return deleted_count
    
    def refresh_materialized_views(self):
        """Refresh materialized views"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                try:
                    cursor.execute("SELECT refresh_recent_sessions()")
                    conn.commit()
                    logger.info("Refreshed materialized views")
                except Exception as e:
                    logger.warning(f"Could not refresh materialized views: {e}")
                    conn.rollback()
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database performance statistics"""
        stats = {}
        
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                # Table sizes
                cursor.execute("""
                    SELECT 
                        schemaname||'.'||tablename as table_name,
                        pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
                    FROM pg_tables 
                    WHERE schemaname = 'public'
                    ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
                    LIMIT 10;
                """)
                stats['table_sizes'] = cursor.fetchall()
                
                # Cache hit rates
                cursor.execute("""
                    SELECT 
                        cache_type,
                        operation,
                        COUNT(*) as count
                    FROM cache_stats 
                    WHERE created_at > NOW() - INTERVAL '24 hours'
                    GROUP BY cache_type, operation
                    ORDER BY count DESC;
                """)
                stats['cache_stats'] = cursor.fetchall()
                
                # Connection pool status
                if self.connection_pool:
                    stats['connection_pool'] = {
                        'min_connections': self.connection_pool.minconn,
                        'max_connections': self.connection_pool.maxconn,
                        'current_connections': len(self.connection_pool._pool)
                    }
        
        return stats
    
    def close(self):
        """Close connection pool"""
        if self.connection_pool:
            self.connection_pool.closeall()
            logger.info("Database connection pool closed")


def create_database_if_not_exists(database_url: str) -> bool:
    """Create database if it doesn't exist"""
    parsed_url = urlparse(database_url)
    db_name = parsed_url.path.lstrip('/')
    
    # Connect to postgres database to create target database
    admin_url = f"postgresql://{parsed_url.username}:{parsed_url.password}@{parsed_url.hostname}:{parsed_url.port or 5432}/postgres"
    
    try:
        with psycopg2.connect(admin_url) as conn:
            conn.autocommit = True
            with conn.cursor() as cursor:
                # Check if database exists
                cursor.execute("""
                    SELECT 1 FROM pg_database WHERE datname = %s
                """, (db_name,))
                
                if not cursor.fetchone():
                    # Create database
                    cursor.execute(sql.SQL("CREATE DATABASE {}").format(
                        sql.Identifier(db_name)
                    ))
                    logger.info(f"Created database: {db_name}")
                    return True
                else:
                    logger.info(f"Database already exists: {db_name}")
                    return False
                    
    except Exception as e:
        raise Exception(f"Failed to create database {db_name}: {e}")


def setup_database(database_url: str, pool_size: int = 10) -> DatabaseManager:
    """
    Complete database setup including creation and initialization
    
    Args:
        database_url: PostgreSQL connection string
        pool_size: Connection pool size
        
    Returns:
        DatabaseManager instance
    """
    # Create database if needed
    create_database_if_not_exists(database_url)
    
    # Initialize database manager
    db_manager = DatabaseManager(database_url, pool_size)
    
    # Run setup
    if not db_manager.initialize_database():
        raise Exception("Failed to initialize database")
    
    return db_manager


# Context manager for database connections
class DatabaseConnection:
    """Context manager for database connections"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.connection = None
    
    def __enter__(self):
        self.connection = self.db_manager.get_connection()
        return self.connection
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.connection:
            self.db_manager.release_connection(self.connection)
