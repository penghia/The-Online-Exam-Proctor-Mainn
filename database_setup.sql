-- Database setup for The Online Exam Proctor
-- Run this file in MySQL to create the necessary database and tables

-- Create database
CREATE DATABASE IF NOT EXISTS examproctordb;
USE examproctordb;

-- Create students table
CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('STUDENT', 'ADMIN') DEFAULT 'STUDENT'
);

-- Insert default admin user
INSERT INTO students (name, email, password, role) 
VALUES ('Admin', 'admin@example.com', 'admin123', 'ADMIN')
ON DUPLICATE KEY UPDATE name = name;

-- Create results table (if needed for storing exam results)
CREATE TABLE IF NOT EXISTS results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT,
    total_score DECIMAL(5,2),
    trust_score DECIMAL(5,2),
    violation_count INT DEFAULT 0,
    exam_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id)
);

-- Create violations table (if needed for storing violation details)
CREATE TABLE IF NOT EXISTS violations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    result_id INT,
    violation_type VARCHAR(100),
    violation_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    description TEXT,
    FOREIGN KEY (result_id) REFERENCES results(id)
);

-- Show tables
SHOW TABLES;
