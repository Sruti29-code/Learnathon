import pandas as pd
from datetime import datetime
from services.database import get_db
import os

def run_operations_migration():
    conn = get_db()
    cursor = conn.cursor()

    print("Creating lab_orders table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lab_orders (
            id INT AUTO_INCREMENT PRIMARY KEY,
            order_id VARCHAR(50) UNIQUE NOT NULL,
            patient_id INT NOT NULL,
            test_name VARCHAR(100) NOT NULL,
            ordered_at DATETIME NOT NULL,
            collected_at DATETIME NOT NULL,
            resulted_at DATETIME DEFAULT NULL,
            priority VARCHAR(20) NOT NULL,
            department VARCHAR(100) NOT NULL,
            status ENUM('completed', 'pending') DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    print("Creating operations_audit_logs table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS operations_audit_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            event_type VARCHAR(100) NOT NULL,
            severity ENUM('INFO', 'WARNING', 'HIGH', 'CRITICAL') DEFAULT 'INFO',
            patient_id INT DEFAULT NULL,
            department VARCHAR(100) DEFAULT NULL,
            entity_type VARCHAR(50) DEFAULT NULL,
            entity_id VARCHAR(50) DEFAULT NULL,
            previous_state TEXT DEFAULT NULL,
            new_state TEXT DEFAULT NULL,
            reason TEXT NOT NULL,
            decision_source VARCHAR(100) NOT NULL,
            actor VARCHAR(100) DEFAULT 'System'
        )
    """)
    conn.commit()

    # Ingest lab orders if CSV exists
    csv_path = "sample_dataset/02_lab_order_to_result.csv"
    if os.path.exists(csv_path):
        print("Ingesting authentic lab dataset from CSV...")
        df = pd.read_csv(csv_path)

        def parse_date(d_str):
            if pd.isna(d_str) or not str(d_str).strip():
                return None
            try:
                return datetime.strptime(str(d_str).strip(), "%d/%m/%Y %H:%M")
            except Exception:
                try:
                    return datetime.strptime(str(d_str).strip(), "%Y-%m-%d %H:%M:%S")
                except Exception:
                    return None

        inserted = 0
        for _, row in df.iterrows():
            order_id = str(row["order_id"]).strip()
            patient_id = int(row["patient_id"])
            test_name = str(row["test_name"]).strip()
            ordered_at = parse_date(row["ordered_at"])
            collected_at = parse_date(row["collected_at"])
            resulted_at = parse_date(row["resulted_at"])
            priority = str(row["priority"]).strip()
            department = str(row["department"]).strip()
            status = "completed" if resulted_at is not None else "pending"

            cursor.execute("""
                INSERT INTO lab_orders 
                (order_id, patient_id, test_name, ordered_at, collected_at, resulted_at, priority, department, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE 
                    test_name=VALUES(test_name),
                    ordered_at=VALUES(ordered_at),
                    collected_at=VALUES(collected_at),
                    resulted_at=VALUES(resulted_at),
                    priority=VALUES(priority),
                    department=VALUES(department),
                    status=VALUES(status)
            """, (order_id, patient_id, test_name, ordered_at, collected_at, resulted_at, priority, department, status))
            inserted += 1

        conn.commit()
        print(f"Successfully processed {inserted} lab orders.")

    # Seed baseline audit logs if empty
    cursor.execute("SELECT COUNT(*) FROM operations_audit_logs")
    log_count = cursor.fetchone()[0]
    if log_count == 0:
        print("Seeding initial baseline audit logs...")
        initial_logs = [
            ("SYSTEM_INITIALIZATION", "INFO", None, "Operations", "SYSTEM", "SYS-001", None, "ONLINE", "Hospital Operations Platform initialized with 50-bed capacity.", "System Startup Engine", "System Admin"),
            ("BED_CAPACITY_CHECK", "INFO", None, "Hospital-Wide", "BED", "B001-B050", None, "AVAILABLE", "Verified all 50 beds initialized and registered under hospital master capacity.", "Bed Allocation Engine", "System"),
            ("RECONCILIATION_SCAN", "INFO", None, "Operations", "SYSTEM", "RECON-01", None, "RECONCILED", "Daily baseline multi-source data reconciliation completed with 0 fatal invariant errors.", "Reconciliation Engine", "System"),
            ("SLA_MONITOR_ACTIVE", "INFO", None, "Diagnostics", "LAB", "LAB_MONITOR", None, "ACTIVE", "Lab Turnaround Time (TAT) SLA monitoring initiated across 6 clinical departments.", "Diagnostic SLA Monitor", "System")
        ]
        for event_type, severity, pid, dept, ent_type, ent_id, prev_s, new_s, reason, source, actor in initial_logs:
            cursor.execute("""
                INSERT INTO operations_audit_logs 
                (event_type, severity, patient_id, department, entity_type, entity_id, previous_state, new_state, reason, decision_source, actor)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (event_type, severity, pid, dept, ent_type, ent_id, prev_s, new_s, reason, source, actor))
        conn.commit()
        print("Initial audit logs seeded.")

    cursor.close()
    conn.close()
    print("Migration complete!")

if __name__ == "__main__":
    run_operations_migration()

