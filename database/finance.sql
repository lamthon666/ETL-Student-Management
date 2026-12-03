CREATE DATABASE IF NOT EXISTS finance
CHARACTER SET utf8mb4;

USE finance;

CREATE TABLE IF NOT EXISTS payments_raw (
    raw_id INT AUTO_INCREMENT PRIMARY KEY,
    payment_code VARCHAR(30),
    student_code VARCHAR(30),
    amount VARCHAR(30),
    payment_date VARCHAR(30)
) ENGINE=InnoDB;