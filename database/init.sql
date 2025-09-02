-- database/init.sql

-- Ensure the database exists and connect to it
-- This command is typically handled by POSTGRES_DB env var in docker-compose,
-- but including it here for clarity if you were to run this manually.
-- However, the docker-entrypoint-initdb.d scripts run *after* the initial database is created.

-- Connect to the specified database (readmission_db_dev)
-- This command is for psql client, not for the initdb process itself.
-- For docker-entrypoint-initdb.d, we assume we are already in the target DB context.

-- Drop table if it exists to ensure a clean start on re-initialization
DROP TABLE IF EXISTS patients CASCADE;

-- Create the patients table
CREATE TABLE patients (
    patient_id SERIAL PRIMARY KEY,
    age INT,
    gender VARCHAR(10),
    diagnosis VARCHAR(100),
    length_of_stay INT,
    num_previous_admissions INT,
    medication_count INT,
    insurance_type VARCHAR(50),
    comorbidities INT,
    discharge_disposition VARCHAR(50),
    readmitted_30_days BOOLEAN
);

-- Add a simple test row to confirm insertion works
INSERT INTO patients (age, gender, diagnosis, length_of_stay, num_previous_admissions, medication_count, insurance_type, comorbidities, discharge_disposition, readmitted_30_days) VALUES
(65, 'Female', 'Diabetes', 7, 2, 5, 'Medicare', 3, 'Home', TRUE);

-- You can add indexes here for performance if needed later
-- CREATE INDEX idx_diagnosis ON patients (diagnosis);
-- CREATE INDEX idx_age ON patients (age);