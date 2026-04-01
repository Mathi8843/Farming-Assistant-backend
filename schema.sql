-- Agricultural AI Assistant Database Schema
-- Database: agridb

-- Create database (run this first if not already created)
CREATE DATABASE IF NOT EXISTS agridb;
USE agridb;

-- Table 1: Users
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_username (username),
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table 2: Farmer Profiles
CREATE TABLE IF NOT EXISTS farmer_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    farmer_id VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    location VARCHAR(200) NOT NULL,
    soil_type VARCHAR(50) NOT NULL,
    farm_size FLOAT NOT NULL COMMENT 'Farm size in acres',
    crops TEXT COMMENT 'JSON string of crop history',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_farmer_id (farmer_id),
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table 3: Crop Recommendations
CREATE TABLE IF NOT EXISTS crop_recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id VARCHAR(50) NOT NULL,
    season VARCHAR(20) NOT NULL,
    recommended_crops TEXT NOT NULL COMMENT 'JSON string of recommended crops',
    confidence_scores TEXT NOT NULL COMMENT 'JSON string of confidence scores',
    explanation TEXT COMMENT 'SHAP explanation in natural language',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmer_profiles(farmer_id) ON DELETE CASCADE,
    INDEX idx_farmer_id (farmer_id),
    INDEX idx_season (season)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table 4: Disease Detections
CREATE TABLE IF NOT EXISTS disease_detections (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id VARCHAR(50) NOT NULL,
    image_path VARCHAR(255) NOT NULL,
    detected_disease VARCHAR(100) NOT NULL,
    confidence FLOAT NOT NULL,
    explanation TEXT COMMENT 'LIME explanation in natural language',
    recommendations TEXT COMMENT 'Treatment recommendations',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmer_profiles(farmer_id) ON DELETE CASCADE,
    INDEX idx_farmer_id (farmer_id),
    INDEX idx_disease (detected_disease)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table 5: Farming Activities
CREATE TABLE IF NOT EXISTS activities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id VARCHAR(50) NOT NULL,
    activity_type VARCHAR(50) NOT NULL COMMENT 'e.g., planting, watering, fertilizing, pesticide, harvesting',
    crop VARCHAR(100) COMMENT 'Crop involved in the activity',
    activity_date DATE NOT NULL,
    quantity FLOAT COMMENT 'Amount/quantity (e.g., kg of seeds, liters of water)',
    unit VARCHAR(20) COMMENT 'Unit of measurement (kg, liters, etc.)',
    notes TEXT COMMENT 'Additional notes about the activity',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES farmer_profiles(farmer_id) ON DELETE CASCADE,
    INDEX idx_farmer_id (farmer_id),
    INDEX idx_activity_type (activity_type),
    INDEX idx_activity_date (activity_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Verify tables created
SHOW TABLES;

-- Display table structures
DESCRIBE users;
DESCRIBE farmer_profiles;
DESCRIBE crop_recommendations;
DESCRIBE disease_detections;


