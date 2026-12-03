USE data_warehouse;

CREATE TABLE IF NOT EXISTS etl_runs (
    run_id CHAR(32) PRIMARY KEY,
    mode VARCHAR(15) NOT NULL,
    started_at DATETIME(6) NOT NULL,
    finished_at DATETIME(6) NULL,
    status VARCHAR(20) NOT NULL,
    metrics JSON NULL,
    error_message TEXT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS etl_rejections (
    rejection_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    run_id CHAR(32) NOT NULL,
    source VARCHAR(50) NOT NULL,
    source_id VARCHAR(40) NULL,
    reason VARCHAR(50) NOT NULL,
    raw_record LONGTEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES etl_runs(run_id),
    INDEX idx_run_reason (run_id, reason)
) ENGINE=InnoDB;
