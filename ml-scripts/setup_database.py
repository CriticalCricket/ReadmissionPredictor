# ml-scripts/setup_database.py

import psycopg2
from psycopg2 import sql
import time

# --- Configuration for Database Connection ---
DB_NAME = "readmission_db_dev"
DB_USER = "user"
DB_PASSWORD = "password" # Make sure this matches your docker-compose.yml
DB_HOST = "localhost"    # Connecting from host machine to mapped port
DB_PORT = "5432"

# SQL to create the patients table
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS patients (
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
"""

print("Attempting to connect to PostgreSQL and set up the database...")

conn = None
try:
    # Add a small delay to ensure the DB is fully ready after container start
    time.sleep(10) # Increased to 10 seconds for robustness

    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )
    cur = conn.cursor()

    # Execute the CREATE TABLE statement
    cur.execute(CREATE_TABLE_SQL)
    conn.commit() # Commit the transaction

    print("Table 'patients' created or already exists successfully.")

except psycopg2.Error as e:
    print(f"Database setup error: {e}")
    if conn:
        conn.rollback()
except Exception as e:
    print(f"An unexpected error occurred: {e}")
finally:
    if conn:
        cur.close()
        conn.close()
        print("Database connection closed.")