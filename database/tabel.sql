-- velodrome_app_schema.sql

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    is_admin BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL
);

CREATE TABLE IF NOT EXISTS detection_events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    camera_id VARCHAR(50) NOT NULL,
    detection_type VARCHAR(20), -- e.g., 'person', 'vehicle'
    timestamp DATETIME NOT NULL,
    confidence FLOAT,
    
    -- Bounding box
    bbox_x INT,
    bbox_y INT,
    bbox_width INT,
    bbox_height INT,
    
    -- Person-related
    person_id VARCHAR(50),
    gender VARCHAR(10),
    age_range VARCHAR(20),
    direction VARCHAR(10), -- e.g., 'in', 'out'
    
    -- Vehicle-related
    vehicle_type VARCHAR(20),
    license_plate VARCHAR(20),
    
    snapshot_path VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS daily_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    report_date DATE NOT NULL,
    total_persons INT DEFAULT 0,
    total_vehicles INT DEFAULT 0,
    persons_in INT DEFAULT 0,
    persons_out INT DEFAULT 0,
    males INT DEFAULT 0,
    females INT DEFAULT 0,
    unknown_gender INT DEFAULT 0,
    cars INT DEFAULT 0,
    motorcycles INT DEFAULT 0,
    unique_persons INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS system_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    level VARCHAR(10),       -- e.g., INFO, ERROR, WARNING
    message TEXT,
    module VARCHAR(50),
    user_id INT,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
