-- StyleRent MySQL Schema (Slide 10 Architecture Diagram)
-- Run in MySQL if deploying with DATABASE_URL=mysql+pymysql://user:pass@localhost:3306/stylerent

CREATE DATABASE IF NOT EXISTS stylerent CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE stylerent;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(180) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'customer',
    preferred_style VARCHAR(64) DEFAULT 'Traditional',
    preferred_colors JSON,
    preferred_occasions JSON,
    height_cm FLOAT DEFAULT 165.0,
    weight_kg FLOAT DEFAULT 58.0,
    bust_cm FLOAT DEFAULT 88.0,
    waist_cm FLOAT DEFAULT 72.0,
    hip_cm FLOAT DEFAULT 96.0,
    fit_preference VARCHAR(32) DEFAULT 'regular',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(180) NOT NULL,
    slug VARCHAR(180) NOT NULL UNIQUE,
    category VARCHAR(64) NOT NULL,
    sub_category VARCHAR(64) NOT NULL,
    occasion VARCHAR(64) NOT NULL,
    style VARCHAR(64) NOT NULL,
    color VARCHAR(64) NOT NULL,
    color_hex VARCHAR(16) NOT NULL,
    brand VARCHAR(100) NOT NULL,
    fabric VARCHAR(80) NOT NULL,
    rental_price_3d FLOAT NOT NULL,
    retail_price FLOAT NOT NULL,
    deposit_amount FLOAT DEFAULT 1000.0,
    available_sizes JSON,
    size_stock JSON,
    attributes JSON,
    is_accessory BOOLEAN DEFAULT FALSE,
    outfit_pair_tags JSON,
    image_url VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    rating FLOAT DEFAULT 4.5,
    review_count INT DEFAULT 0,
    sustainability_co2_saved_kg FLOAT DEFAULT 14.5,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    product_id INT NOT NULL,
    size VARCHAR(16) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    duration_days INT NOT NULL,
    total_price FLOAT NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'confirmed',
    occasion_note VARCHAR(120) DEFAULT '',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS wishlist_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    product_id INT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    product_id INT NOT NULL,
    rating FLOAT NOT NULL,
    fit_feedback VARCHAR(32) DEFAULT 'perfect',
    comment TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS session_interactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    session_id VARCHAR(64) NOT NULL,
    action_type VARCHAR(32) NOT NULL,
    product_id INT NULL,
    query_text VARCHAR(255) DEFAULT '',
    liked_attributes JSON,
    rejected_attributes JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
