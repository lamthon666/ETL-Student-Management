
CREATE DATABASE IF NOT EXISTS data_warehouse
CHARACTER SET utf8mb4;

USE data_warehouse;


-- BANG SINH VIEN

CREATE TABLE IF NOT EXISTS students (

    student_id VARCHAR(6) PRIMARY KEY,

    full_name VARCHAR(100) NOT NULL,

    birth_date DATE NOT NULL,

    class_name VARCHAR(30) NOT NULL

) ENGINE=InnoDB;


-- BANG THANH TOAN

CREATE TABLE IF NOT EXISTS payments (

    payment_id VARCHAR(30) PRIMARY KEY,

    student_id VARCHAR(6) NOT NULL,

    amount DECIMAL(12,0) NOT NULL,

    payment_date DATE NOT NULL,

    CONSTRAINT fk_payment_student
        FOREIGN KEY (student_id)
        REFERENCES students(student_id),

    CONSTRAINT chk_payment_amount
        CHECK (amount > 0)

) ENGINE=InnoDB;
CREATE OR REPLACE VIEW student_payment_summary AS

SELECT
    s.student_id,
    s.full_name,
    s.class_name,
    COUNT(p.payment_id) AS payment_count,
    COALESCE(SUM(p.amount), 0) AS total_paid

FROM students s

LEFT JOIN payments p
    ON s.student_id = p.student_id

GROUP BY
    s.student_id,
    s.full_name,
    s.class_name;