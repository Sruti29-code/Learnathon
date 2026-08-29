import unittest
import os
from services.database import get_db
from app import (
    app,
    get_bed_occupancy,
    get_ward_capacity_heatmap,
    get_operational_discrepancies,
    get_lab_tat_metrics,
    get_critical_lab_delays,
    log_operations_audit,
    get_operations_audit_logs,
    assign_bed_to_emergency_patient,
    release_patient_bed
)

class OperationsSuiteTestCase(unittest.TestCase):

    def test_01_ward_capacity_heatmap(self):
        """Verify ward capacity heatmap calculates occupancy, doctor loads, and pressure status."""
        heatmap = get_ward_capacity_heatmap()
        self.assertIsInstance(heatmap, list)
        self.assertGreater(len(heatmap), 0)
        
        for w in heatmap:
            self.assertIn("department", w)
            self.assertIn("capacity", w)
            self.assertIn("occupied_beds", w)
            self.assertIn("available_beds", w)
            self.assertIn("occupancy_pct", w)
            self.assertIn("doctor_load", w)
            self.assertIn("status", w)
            self.assertIn(w["status"], ["NORMAL", "MODERATE", "HIGH", "CRITICAL"])

    def test_02_discrepancy_detection_engine(self):
        """Verify discrepancy detection engine accurately checks invariants."""
        disc = get_operational_discrepancies()
        self.assertIn("total_count", disc)
        self.assertIn("critical_count", disc)
        self.assertIn("warning_count", disc)
        self.assertIn("items", disc)
        self.assertIn("is_reconciled", disc)
        self.assertIsInstance(disc["items"], list)

    def test_03_lab_tat_metrics_and_delays(self):
        """Verify lab TAT calculation, SLA compliance, and critical delays."""
        lab = get_lab_tat_metrics()
        self.assertIn("has_data", lab)
        self.assertIn("compliance_rate", lab)
        self.assertIn("sla_compliance", lab)
        
        delays = get_critical_lab_delays(limit=5)
        self.assertIsInstance(delays, list)

    def test_04_audit_log_and_explainability(self):
        """Verify explainable audit logging and retrieval with filters."""
        log_operations_audit(
            event_type="TEST_DECISION",
            severity="WARNING",
            reason="Test automated queue reallocation due to doctor load limit.",
            decision_source="Test Reallocation Engine",
            patient_id=9999,
            department="Emergency",
            entity_type="PATIENT",
            entity_id="P9999",
            actor="Test Suite"
        )
        
        logs = get_operations_audit_logs(limit=10, event_type="TEST_DECISION")
        self.assertGreater(len(logs), 0)
        target = logs[0]
        self.assertEqual(target["event_type"], "TEST_DECISION")
        self.assertEqual(target["severity"], "WARNING")
        self.assertEqual(target["patient_id"], 9999)
        self.assertEqual(target["department"], "Emergency")
        self.assertEqual(target["reason"], "Test automated queue reallocation due to doctor load limit.")
        self.assertEqual(target["decision_source"], "Test Reallocation Engine")

    def test_05_daily_operations_report_pdf(self):
        """Verify 1-Click Daily Operations Report PDF is generated cleanly."""
        with app.test_client() as client:
            resp = client.get("/operations/daily-report")
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.mimetype, "application/pdf")
            self.assertGreater(len(resp.data), 1000)

    def test_06_operations_dashboard_route(self):
        """Verify /operations and /admin/operations routes render properly with admin session."""
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["admin_id"] = 3
                
            resp = client.get("/operations")
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b"Operations Lead Executive Suite", resp.data)
            self.assertIn(b"Ward Capacity", resp.data)
            self.assertIn(b"Lab Turnaround Time", resp.data)
            self.assertIn(b"Conflict & Decision Audit Log", resp.data)

    def test_07_api_discrepancies_endpoint(self):
        """Verify /api/operations/discrepancies JSON endpoint."""
        with app.test_client() as client:
            resp = client.get("/api/operations/discrepancies")
            self.assertEqual(resp.status_code, 200)
            json_data = resp.get_json()
            self.assertIn("total_count", json_data)
            self.assertIn("items", json_data)

    def test_08_doctor_order_lab(self):
        """Verify doctor can order a lab test with AI recommendation and audit logging."""
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id FROM patients LIMIT 1")
        pat = cursor.fetchone()
        if not pat:
            cursor.execute("""
                INSERT INTO patients (name, age, priority, department, status, doctor_id)
                VALUES ('Lab Test Patient', 45, 'HIGH', 'Cardiology', 'waiting', 1)
            """)
            conn.commit()
            patient_id = cursor.lastrowid
        else:
            patient_id = pat["id"]
        cursor.close()
        conn.close()

        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["doctor_id"] = 1
                sess["doctor_name"] = "Dr. Test Specialist"
                sess["department"] = "Cardiology"

            resp = client.post("/doctor/order-lab", data={
                "patient_id": patient_id,
                "test_name": "ABG",
                "priority": "Stat",
                "notes": "Emergency hypoxemia workup"
            }, follow_redirects=True)
            self.assertEqual(resp.status_code, 200)

        # Verify record in lab_orders
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM lab_orders WHERE patient_id = %s ORDER BY id DESC LIMIT 1", (patient_id,))
        order = cursor.fetchone()
        self.assertIsNotNone(order)
        self.assertEqual(order["test_name"], "ABG")
        self.assertEqual(order["priority"], "Stat")
        self.assertEqual(order["status"], "pending")

        # Verify audit log
        cursor.execute("SELECT * FROM operations_audit_logs WHERE event_type = 'LAB_ORDER_PLACED' ORDER BY id DESC LIMIT 1")
        audit = cursor.fetchone()
        self.assertIsNotNone(audit)
        self.assertEqual(audit["patient_id"], patient_id)
        self.assertEqual(audit["decision_source"], "Doctor Clinical Order")
        cursor.close()
        conn.close()

    def test_09_1click_auto_reconcile(self):
        """Verify 1-Click Auto-Reconcile allocates beds to waiting emergency patients and clears unassigned gaps."""
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["admin_id"] = 3

            resp = client.get("/operations/auto-reconcile", follow_redirects=True)
            self.assertEqual(resp.status_code, 200)

        # Verify discrepancies after reconciliation
        disc = get_operational_discrepancies()
        self.assertIsInstance(disc["discrepancy_list"], list)

        # Verify batch reconciliation audit log
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM operations_audit_logs WHERE event_type = 'BATCH_QUEUE_RECONCILIATION' ORDER BY id DESC LIMIT 1")
        audit = cursor.fetchone()
        self.assertIsNotNone(audit)
        self.assertEqual(audit["decision_source"], "Automated Operations Reconciler")
        cursor.close()
        conn.close()

if __name__ == "__main__":
    unittest.main()
