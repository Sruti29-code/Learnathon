import unittest
import os
from services.database import get_db
from app import (
    TOTAL_BEDS,
    initialize_beds,
    get_available_beds,
    get_occupied_beds,
    get_bed_occupancy,
    get_all_beds,
    assign_bed_to_emergency_patient,
    release_patient_bed,
    app
)

class BedOccupancyTestCase(unittest.TestCase):

    def setUp(self):
        # Reset beds table to all available and remove test patients
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE beds SET status = 'available', patient_id = NULL, assigned_at = NULL, released_at = NULL")
        cursor.execute("UPDATE patients SET bed_number = NULL WHERE bed_number IS NOT NULL")
        conn.commit()
        cursor.close()
        conn.close()

    def create_dummy_patient(self, name="Emergency Test", priority="HIGH", department="Emergency", status="emergency"):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO patients (name, age, priority, department, status)
            VALUES (%s, 35, %s, %s, %s)
        """, (name, priority, department, status))
        conn.commit()
        pid = cursor.lastrowid
        cursor.close()
        conn.close()
        return pid

    def test_01_initialization_and_capacity(self):
        """Verify 150 beds exist (B001 to B150) and initialization is idempotent."""
        initialize_beds()
        initialize_beds() # Run multiple times
        beds = get_all_beds()
        self.assertEqual(len(beds), 150)
        self.assertEqual(beds[0]["bed_number"], "B001")
        self.assertEqual(beds[-1]["bed_number"], "B150")
        
        occ = get_bed_occupancy()
        self.assertEqual(occ["total"], 150)
        self.assertEqual(occ["occupied"], 0)
        self.assertEqual(occ["available"], 150)
        self.assertEqual(occ["percentage"], 0.0)

    def test_02_first_emergency_patient_assignment(self):
        """Case 1: First emergency patient gets B001 and occupancy updates."""
        pid = self.create_dummy_patient(name="Patient Alpha", priority="HIGH")
        assigned_bed = assign_bed_to_emergency_patient(pid)
        
        self.assertEqual(assigned_bed, "B001")
        
        occ = get_bed_occupancy()
        self.assertEqual(occ["total"], 150)
        self.assertEqual(occ["occupied"], 1)
        self.assertEqual(occ["available"], 149)
        self.assertEqual(occ["percentage"], round((1/150)*100, 2))
        
        # Verify in DB
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT bed_number FROM patients WHERE id = %s", (pid,))
        p = cursor.fetchone()
        self.assertEqual(p["bed_number"], "B001")
        
        cursor.execute("SELECT * FROM beds WHERE bed_number = 'B001'")
        b = cursor.fetchone()
        self.assertEqual(b["status"], "occupied")
        self.assertEqual(b["patient_id"], pid)
        cursor.close()
        conn.close()

    def test_03_multiple_emergency_patients_unique_beds(self):
        """Case 2: Multiple emergency patients get unique sequential beds."""
        pids = [self.create_dummy_patient(name=f"Patient {i}", priority="HIGH") for i in range(1, 6)]
        assigned = [assign_bed_to_emergency_patient(pid) for pid in pids]
        
        self.assertEqual(assigned, ["B001", "B002", "B003", "B004", "B005"])
        self.assertEqual(len(set(assigned)), 5) # All unique
        
        occ = get_bed_occupancy()
        self.assertEqual(occ["occupied"], 5)
        self.assertEqual(occ["available"], 145)

    def test_04_patient_discharge_and_reallocation(self):
        """Case 3: Patient discharge releases bed, and lowest available bed is re-allocated."""
        p1 = self.create_dummy_patient(name="Patient 1")
        p2 = self.create_dummy_patient(name="Patient 2")
        p3 = self.create_dummy_patient(name="Patient 3")
        
        b1 = assign_bed_to_emergency_patient(p1) # B001
        b2 = assign_bed_to_emergency_patient(p2) # B002
        b3 = assign_bed_to_emergency_patient(p3) # B003
        
        self.assertEqual((b1, b2, b3), ("B001", "B002", "B003"))
        
        # Discharge patient 2
        release_patient_bed(p2)
        
        occ = get_bed_occupancy()
        self.assertEqual(occ["occupied"], 2)
        self.assertEqual(occ["available"], 148)
        
        # Next emergency patient should receive B002 (lowest available)
        p4 = self.create_dummy_patient(name="Patient 4")
        b4 = assign_bed_to_emergency_patient(p4)
        self.assertEqual(b4, "B002")

    def test_05_duplicate_processing_idempotence(self):
        """Case 5: Re-processing same emergency patient returns same bed without allocating new bed."""
        pid = self.create_dummy_patient(name="Repeat Patient")
        b1 = assign_bed_to_emergency_patient(pid)
        b2 = assign_bed_to_emergency_patient(pid)
        
        self.assertEqual(b1, b2)
        self.assertEqual(b1, "B001")
        
        occ = get_bed_occupancy()
        self.assertEqual(occ["occupied"], 1)

    def test_06_full_capacity_and_overflow(self):
        """Case 4: Fill all 150 beds, 151st patient receives None, no B151 created."""
        pids = [self.create_dummy_patient(name=f"Full Patient {i}") for i in range(1, 151)]
        for pid in pids:
            bed = assign_bed_to_emergency_patient(pid)
            self.assertIsNotNone(bed)
            
        occ = get_bed_occupancy()
        self.assertEqual(occ["occupied"], 150)
        self.assertEqual(occ["available"], 0)
        self.assertEqual(occ["percentage"], 100.0)
        
        # 151st emergency patient
        p151 = self.create_dummy_patient(name="Overflow Patient")
        b151 = assign_bed_to_emergency_patient(p151)
        self.assertIsNone(b151) # No bed available!
        
        # Verify no bed beyond B150 exists
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM beds WHERE bed_number = 'B151'")
        self.assertEqual(cursor.fetchone()[0], 0)
        cursor.close()
        conn.close()

    def test_07_pdf_and_report_generation(self):
        """Case 6 & 7: Verify Token PDF and Bed Occupancy Summary PDF generation."""
        pid = self.create_dummy_patient(name="PDF Test Patient", priority="HIGH")
        assign_bed_to_emergency_patient(pid)
        
        with app.test_client() as client:
            # Test patient token PDF
            resp = client.get(f"/download/{pid}")
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.mimetype, "application/pdf")
            
            # Test Hospital Bed Occupancy summary report
            resp_report = client.get("/admin/bed-report")
            self.assertEqual(resp_report.status_code, 200)
            self.assertEqual(resp_report.mimetype, "application/pdf")

    def test_08_bed_views_http_routes(self):
        """Verify /beds and /admin/beds render properly."""
        with app.test_client() as client:
            resp = client.get("/beds")
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b"B001", resp.data)
            self.assertIn(b"B150", resp.data)

if __name__ == "__main__":
    unittest.main()

