import logging
import os
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

class DatabaseManager:
    """Database connection and utility manager"""
    
    def __init__(self):
        self.database_url = os.environ.get('DATABASE_URL', 'mysql://root:password@localhost/velodrome_db')
        self.engine = None
        self.connection_pool_size = 5
        self.connection_pool_recycle = 300
        
        logging.info("DatabaseManager initialized")
    
    def create_engine(self):
        """Create database engine with connection pooling"""
        try:
            self.engine = create_engine(
                self.database_url,
                pool_size=self.connection_pool_size,
                pool_recycle=self.connection_pool_recycle,
                pool_pre_ping=True,
                echo=False  # Set to True for SQL query logging
            )
            
            logging.info("Database engine created successfully")
            return True
            
        except Exception as e:
            logging.error(f"Error creating database engine: {e}")
            return False
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            if not self.engine:
                self.create_engine()
            
            with self.engine.connect() as connection:
                result = connection.execute(text("SELECT 1"))
                result.fetchone()
            
            logging.info("Database connection test successful")
            return True
            
        except Exception as e:
            logging.error(f"Database connection test failed: {e}")
            return False
    
    def create_database_if_not_exists(self, database_name: str = 'velodrome_db'):
        """Create database if it doesn't exist"""
        try:
            # Parse database URL to get connection without database name
            from urllib.parse import urlparse
            parsed_url = urlparse(self.database_url)
            
            # Create connection URL without database name
            base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
            
            # Create engine for base connection
            base_engine = create_engine(base_url)
            
            with base_engine.connect() as connection:
                # Check if database exists
                result = connection.execute(
                    text(f"SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME = '{database_name}'")
                )
                
                if not result.fetchone():
                    # Create database
                    connection.execute(text(f"CREATE DATABASE {database_name}"))
                    connection.commit()
                    logging.info(f"Database '{database_name}' created successfully")
                else:
                    logging.info(f"Database '{database_name}' already exists")
            
            base_engine.dispose()
            return True
            
        except Exception as e:
            logging.error(f"Error creating database: {e}")
            return False
    
    def backup_database(self, backup_path: str) -> bool:
        """Create database backup"""
        try:
            # This is a simplified backup - in production, use mysqldump or similar
            from app import app, db
            from models import DetectionEvent, DailyReport, User, SystemLog
            import json
            
            backup_data = {
                'timestamp': datetime.utcnow().isoformat(),
                'tables': {}
            }
            
            with app.app_context():
                # Backup detection events
                detections = DetectionEvent.query.all()
                backup_data['tables']['detection_events'] = [
                    {
                        'id': d.id,
                        'camera_id': d.camera_id,
                        'detection_type': d.detection_type,
                        'timestamp': d.timestamp.isoformat(),
                        'confidence': d.confidence,
                        'bbox_x': d.bbox_x,
                        'bbox_y': d.bbox_y,
                        'bbox_width': d.bbox_width,
                        'bbox_height': d.bbox_height,
                        'person_id': d.person_id,
                        'gender': d.gender,
                        'age_range': d.age_range,
                        'direction': d.direction,
                        'vehicle_type': d.vehicle_type,
                        'license_plate': d.license_plate,
                        'snapshot_path': d.snapshot_path
                    } for d in detections
                ]
                
                # Backup daily reports
                reports = DailyReport.query.all()
                backup_data['tables']['daily_reports'] = [
                    {
                        'id': r.id,
                        'report_date': r.report_date.isoformat(),
                        'total_persons': r.total_persons,
                        'total_vehicles': r.total_vehicles,
                        'persons_in': r.persons_in,
                        'persons_out': r.persons_out,
                        'males': r.males,
                        'females': r.females,
                        'unknown_gender': r.unknown_gender,
                        'cars': r.cars,
                        'motorcycles': r.motorcycles,
                        'unique_persons': r.unique_persons,
                        'created_at': r.created_at.isoformat()
                    } for r in reports
                ]
                
                # Backup users (without passwords)
                users = User.query.all()
                backup_data['tables']['users'] = [
                    {
                        'id': u.id,
                        'username': u.username,
                        'email': u.email,
                        'is_admin': u.is_admin,
                        'created_at': u.created_at.isoformat(),
                        'last_login': u.last_login.isoformat() if u.last_login else None
                    } for u in users
                ]
            
            # Save backup to file
            with open(backup_path, 'w', encoding='utf-8') as f:
                json.dump(backup_data, f, indent=2)
            
            logging.info(f"Database backup created: {backup_path}")
            return True
            
        except Exception as e:
            logging.error(f"Error creating database backup: {e}")
            return False
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            from app import app, db
            from models import DetectionEvent, DailyReport, User, SystemLog
            
            stats = {}
            
            with app.app_context():
                # Table counts
                stats['detection_events'] = DetectionEvent.query.count()
                stats['daily_reports'] = DailyReport.query.count()
                stats['users'] = User.query.count()
                stats['system_logs'] = SystemLog.query.count()
                
                # Recent activity
                today = date.today()
                stats['detections_today'] = DetectionEvent.query.filter(
                    db.func.date(DetectionEvent.timestamp) == today
                ).count()
                
                # Database size (simplified)
                result = db.session.execute(
                    text("""
                    SELECT 
                        ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS 'Database Size (MB)'
                    FROM information_schema.tables 
                    WHERE table_schema = DATABASE()
                    """)
                )
                size_result = result.fetchone()
                stats['database_size_mb'] = size_result[0] if size_result else 0
            
            return stats
            
        except Exception as e:
            logging.error(f"Error getting database stats: {e}")
            return {}
    
    def optimize_database(self) -> bool:
        """Perform database optimization"""
        try:
            with self.engine.connect() as connection:
                # Get all tables
                result = connection.execute(
                    text("SELECT table_name FROM information_schema.tables WHERE table_schema = DATABASE()")
                )
                tables = [row[0] for row in result.fetchall()]
                
                # Optimize each table
                for table in tables:
                    connection.execute(text(f"OPTIMIZE TABLE {table}"))
                
                connection.commit()
            
            logging.info("Database optimization completed")
            return True
            
        except Exception as e:
            logging.error(f"Error optimizing database: {e}")
            return False
    
    def get_slow_queries(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get slow query log information"""
        try:
            with self.engine.connect() as connection:
                # This requires slow query log to be enabled
                result = connection.execute(
                    text(f"""
                    SELECT 
                        start_time,
                        user_host,
                        query_time,
                        lock_time,
                        rows_sent,
                        rows_examined,
                        sql_text
                    FROM mysql.slow_log 
                    ORDER BY start_time DESC 
                    LIMIT {limit}
                    """)
                )
                
                queries = []
                for row in result.fetchall():
                    queries.append({
                        'start_time': row[0],
                        'user_host': row[1],
                        'query_time': row[2],
                        'lock_time': row[3],
                        'rows_sent': row[4],
                        'rows_examined': row[5],
                        'sql_text': row[6]
                    })
                
                return queries
                
        except Exception as e:
            logging.warning(f"Could not retrieve slow queries: {e}")
            return []
    
    def check_table_integrity(self) -> Dict[str, bool]:
        """Check integrity of database tables"""
        try:
            results = {}
            
            with self.engine.connect() as connection:
                # Get all tables
                result = connection.execute(
                    text("SELECT table_name FROM information_schema.tables WHERE table_schema = DATABASE()")
                )
                tables = [row[0] for row in result.fetchall()]
                
                # Check each table
                for table in tables:
                    try:
                        check_result = connection.execute(text(f"CHECK TABLE {table}"))
                        check_row = check_result.fetchone()
                        results[table] = check_row[3] == 'OK' if check_row else False
                    except Exception as e:
                        logging.error(f"Error checking table {table}: {e}")
                        results[table] = False
            
            return results
            
        except Exception as e:
            logging.error(f"Error checking table integrity: {e}")
            return {}
    
    def vacuum_database(self) -> bool:
        """Perform database maintenance (MySQL equivalent of VACUUM)"""
        try:
            # For MySQL, this involves optimizing tables and updating statistics
            success = self.optimize_database()
            
            if success:
                with self.engine.connect() as connection:
                    # Analyze tables to update statistics
                    result = connection.execute(
                        text("SELECT table_name FROM information_schema.tables WHERE table_schema = DATABASE()")
                    )
                    tables = [row[0] for row in result.fetchall()]
                    
                    for table in tables:
                        connection.execute(text(f"ANALYZE TABLE {table}"))
                    
                    connection.commit()
                
                logging.info("Database vacuum/maintenance completed")
                return True
            
            return False
            
        except Exception as e:
            logging.error(f"Error during database vacuum: {e}")
            return False
    
    def close_connections(self):
        """Close all database connections"""
        try:
            if self.engine:
                self.engine.dispose()
                logging.info("Database connections closed")
                
        except Exception as e:
            logging.error(f"Error closing database connections: {e}")

# Global database manager instance
db_manager = DatabaseManager()
