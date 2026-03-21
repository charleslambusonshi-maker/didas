CREATE DATABASE IF NOT EXISTS didas;
USE didas;

CREATE TABLE IF NOT EXISTS Teachers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  fullname VARCHAR(255) NOT NULL,
  email VARCHAR(255) UNIQUE NOT NULL,
  id_number VARCHAR(50) UNIQUE NOT NULL,
  password VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS Students (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  id_number VARCHAR(50) NOT NULL,
  email VARCHAR(255),
  course VARCHAR(255),
  year_level INT DEFAULT 1,
  teacher_id INT,
  status ENUM('present', 'absent') DEFAULT 'absent',
  rfid_uid VARCHAR(255) UNIQUE,
  FOREIGN KEY (teacher_id) REFERENCES Teachers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS AttendanceLogs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  teacher_id INT NOT NULL,
  scanned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  status ENUM('present', 'absent') DEFAULT 'present',
  FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE,
  FOREIGN KEY (teacher_id) REFERENCES Teachers(id) ON DELETE CASCADE
);

INSERT INTO Teachers (fullname, email, id_number, password) VALUES
('Test Teacher 1', 'teacher1@example.com', 'T001', 'scrypt:32768:8:1$GRdjw2SHurZJ9vgp$c9e2fb2d9cdeed530926a23a943b2b8c3b93f3680ae6e238fec2e96ea9dd0fa80c87c06c6a3dfdc248713d90a1b536f099a470d31d1490baf8d368d5028a2305')
ON DUPLICATE KEY UPDATE password = VALUES(password);

