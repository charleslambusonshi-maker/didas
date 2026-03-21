-- Create the main database
CREATE DATABASE IF NOT EXISTS didas_system;
USE didas_system;

-- ==============================
-- Teachers Table
-- ==============================
CREATE TABLE IF NOT EXISTS Teachers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    fullname VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    id_number INT NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    account_type ENUM('teacher','admin') DEFAULT 'teacher',
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==============================
-- Students Table
-- ==============================
CREATE TABLE IF NOT EXISTS Students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    id_number INT NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    course VARCHAR(50) NOT NULL,
    year_level INT NOT NULL,
    teacher_id INT NOT NULL,
    status ENUM('present','absent') DEFAULT 'absent',
    rfid_uid VARCHAR(100) UNIQUE,
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (teacher_id) REFERENCES Teachers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS AttendanceLogs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    teacher_id INT NOT NULL,
    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('present','absent') DEFAULT 'present',
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE,
    FOREIGN KEY (teacher_id) REFERENCES Teachers(id) ON DELETE CASCADE
);

-- ==============================
-- Attendance Logs Table (Optional)
-- ==============================
CREATE TABLE IF NOT EXISTS AttendanceLogs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    teacher_id INT NOT NULL,
    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('present','absent') DEFAULT 'present',
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE,
    FOREIGN KEY (teacher_id) REFERENCES Teachers(id) ON DELETE CASCADE
);

-- Test data (password: 'password123')
INSERT INTO Teachers (fullname, email, id_number, password, account_type) VALUES 
('Test Teacher', 'teacher@example.com', 12345, '$2b$12$92Ui7qB7qP5rP9iKq6iZu.OlYg1kQFuL6f3qG8Wv9L3rK8pQ7vJq', 'teacher')
ON DUPLICATE KEY UPDATE password = VALUES(password);
