from services.database import get_db

TOTAL_BEDS = 150

def run_migration():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    print("Checking 'bed_number' column in patients table...")
    cursor.execute("SHOW COLUMNS FROM patients LIKE 'bed_number'")
    if not cursor.fetchone():
        print("Adding 'bed_number' column to patients...")
        cursor.execute("ALTER TABLE patients ADD COLUMN bed_number VARCHAR(10) DEFAULT NULL")
        conn.commit()
    else:
        print("'bed_number' column already exists in patients.")

    print("Creating 'beds' table if not exists...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS beds (
            id INT AUTO_INCREMENT PRIMARY KEY,
            bed_number VARCHAR(10) UNIQUE NOT NULL,
            status ENUM('available', 'occupied') DEFAULT 'available',
            patient_id INT DEFAULT NULL,
            assigned_at DATETIME DEFAULT NULL,
            released_at DATETIME DEFAULT NULL,
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE SET NULL
        )
    """)
    conn.commit()

    print(f"Ensuring all {TOTAL_BEDS} beds (B001 to B{TOTAL_BEDS:03d}) exist...")
    for i in range(1, TOTAL_BEDS + 1):
        bed_num = f"B{i:03d}"
        cursor.execute("""
            INSERT INTO beds (bed_number, status)
            VALUES (%s, 'available')
            ON DUPLICATE KEY UPDATE id=id
        """, (bed_num,))
    conn.commit()

    cursor.execute("SELECT COUNT(*) AS total FROM beds")
    count = cursor.fetchone()["total"]
    print(f"Migration complete! Total beds in database: {count}")

    cursor.close()
    conn.close()

if __name__ == "__main__":
    run_migration()
