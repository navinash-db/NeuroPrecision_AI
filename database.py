"""
database.py – NeuroPrecision AI
=================================
SQLite-based patient records manager.

All patient reports are stored in a single `neuroprecision.db` file
located in the same directory as app.py. This file can be opened
directly in DB Browser for SQLite (https://sqlitebrowser.org/) for
manual inspection, export to CSV/Excel, or SQL queries.

Schema
------
Table: patients
    patient_id              TEXT  PRIMARY KEY   — unique report ID (NP-YYYYMMDD-XXXXXX)
    patient_name            TEXT  NOT NULL
    patient_age             INTEGER
    patient_mobile          TEXT  NOT NULL      — 10-digit mobile number
    parent_name             TEXT
    created_at              TEXT               — ISO 8601 timestamp (first record)
    updated_at              TEXT               — ISO 8601 timestamp (last modification)
    pdf_filename            TEXT               — filename only  (e.g. NeuroPrecision_AI_Report_NP-...pdf)
    pdf_filepath            TEXT               — full absolute path on disk
    num_detections          INTEGER
    tumor_types             TEXT               — comma-separated (e.g. "GLIOMA, MENINGIOMA")
    confidence              REAL               — 0.0 – 1.0
    area_px                 INTEGER            — tumor area in pixels
    perimeter_px            REAL               — tumor perimeter in pixels
    circularity             REAL               — 0.0 – 1.0
    ai_tumor_summary        TEXT               — full MedGemma /analyze output
    medical_history_summary TEXT               — full MedGemma /history output
    ocr_report_files        TEXT               — comma-separated uploaded filenames

Usage
-----
>>> from database import PatientDB
>>> db = PatientDB()
>>> db.insert_patient(record)
>>> patient = db.get_patient("NP-20260406-ABC123")
>>> all_patients = db.get_all_patients()
"""

import sqlite3
from datetime import datetime
from pathlib import Path


# ---------------------------------------------------------------------------
# Database location — sits next to app.py
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "neuroprecision.db"


# ---------------------------------------------------------------------------
# PatientDB class
# ---------------------------------------------------------------------------

class PatientDB:
    """Thin wrapper around the SQLite patient records database.

    All public methods open and close their own connection so the object
    is safe to use from Streamlit's multi-threaded environment.
    """

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._init_db()

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _connect(self) -> sqlite3.Connection:
        """Open a connection with row_factory for dict-like access."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """Create the patients and scan_history tables if they do not already exist."""
        # Patients table - stores basic patient info (one record per patient)
        patients_sql = """
        CREATE TABLE IF NOT EXISTS patients (
            patient_id              TEXT    PRIMARY KEY,
            patient_name            TEXT    NOT NULL,
            patient_age             INTEGER,
            patient_mobile          TEXT    NOT NULL,
            parent_name             TEXT,
            created_at              TEXT    NOT NULL,
            updated_at              TEXT    NOT NULL
        );
        """
        
        # Scan history table - stores multiple scans per patient (linked by patient_id)
        scan_history_sql = """
        CREATE TABLE IF NOT EXISTS scan_history (
            scan_id                 TEXT    PRIMARY KEY,
            patient_id              TEXT    NOT NULL,
            scan_date               TEXT    NOT NULL,
            pdf_filename            TEXT,
            pdf_filepath            TEXT,
            num_detections          INTEGER DEFAULT 0,
            tumor_types             TEXT    DEFAULT '',
            confidence              REAL    DEFAULT 0.0,
            area_px                 INTEGER DEFAULT 0,
            perimeter_px            REAL    DEFAULT 0.0,
            circularity             REAL    DEFAULT 0.0,
            ai_tumor_summary        TEXT    DEFAULT '',
            medical_history_summary TEXT    DEFAULT '',
            ocr_report_files        TEXT    DEFAULT '',
            FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
        );
        """
        
        with self._connect() as conn:
            conn.execute(patients_sql)
            conn.execute(scan_history_sql)
            conn.commit()

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def find_existing_patient(self, name: str, mobile: str, parent_name: str = "") -> dict | None:
        """Find an existing patient by the unique combination of name, mobile, and parent.

        This is like checking if Ronaldo already has a profile before creating a new one.
        We match on all three fields to ensure it's truly the same patient.

        Parameters
        ----------
        name : str
            Patient's full name (case-insensitive match).
        mobile : str
            Patient's mobile number.
        parent_name : str
            Parent/guardian name (case-insensitive match).

        Returns
        -------
        dict or None
            Existing patient record if found, None otherwise.
        """
        sql = """
        SELECT * FROM patients
        WHERE LOWER(patient_name) = LOWER(?)
          AND patient_mobile = ?
          AND LOWER(parent_name) = LOWER(?)
        ORDER BY updated_at DESC
        LIMIT 1;
        """
        with self._connect() as conn:
            row = conn.execute(sql, (name, mobile, parent_name)).fetchone()
            return dict(row) if row else None

    def insert_patient(self, record: dict) -> bool:
        """Insert a new patient record.

        Parameters
        ----------
        record : dict
            Keys must match the column names above.
            ``patient_id``, ``patient_name``, and ``patient_mobile`` are required.
            ``created_at`` and ``updated_at`` default to now if not provided.

        Returns
        -------
        bool
            True on success, False if patient_id already exists.
        """
        now = datetime.now().isoformat(timespec="seconds")
        record.setdefault("created_at", now)
        record.setdefault("updated_at", now)

        sql = """
        INSERT OR IGNORE INTO patients (
            patient_id, patient_name, patient_age, patient_mobile, parent_name,
            created_at, updated_at
        ) VALUES (
            :patient_id, :patient_name, :patient_age, :patient_mobile, :parent_name,
            :created_at, :updated_at
        );
        """
        with self._connect() as conn:
            cursor = conn.execute(sql, {
                "patient_id":              record.get("patient_id", ""),
                "patient_name":            record.get("patient_name", ""),
                "patient_age":             record.get("patient_age"),
                "patient_mobile":          record.get("patient_mobile", ""),
                "parent_name":             record.get("parent_name", ""),
                "created_at":              record["created_at"],
                "updated_at":              record["updated_at"],
            })
            conn.commit()
            return cursor.rowcount > 0

    def insert_scan_record(self, patient_id: str, scan_data: dict) -> bool:
        """Insert a new scan record for an existing patient.

        Parameters
        ----------
        patient_id : str
            The existing patient's ID.
        scan_data : dict
            Scan data including scan_id, metrics, and analysis results.

        Returns
        -------
        bool
            True on success, False if scan_id already exists.
        """
        now = datetime.now().isoformat(timespec="seconds")
        scan_data.setdefault("scan_date", now)

        sql = """
        INSERT OR IGNORE INTO scan_history (
            scan_id, patient_id, scan_date, pdf_filename, pdf_filepath,
            num_detections, tumor_types, confidence,
            area_px, perimeter_px, circularity,
            ai_tumor_summary, medical_history_summary, ocr_report_files
        ) VALUES (
            :scan_id, :patient_id, :scan_date, :pdf_filename, :pdf_filepath,
            :num_detections, :tumor_types, :confidence,
            :area_px, :perimeter_px, :circularity,
            :ai_tumor_summary, :medical_history_summary, :ocr_report_files
        );
        """
        with self._connect() as conn:
            cursor = conn.execute(sql, {
                "scan_id":                scan_data.get("scan_id", ""),
                "patient_id":             patient_id,
                "scan_date":              scan_data["scan_date"],
                "pdf_filename":           scan_data.get("pdf_filename", ""),
                "pdf_filepath":           scan_data.get("pdf_filepath", ""),
                "num_detections":         scan_data.get("num_detections", 0),
                "tumor_types":            scan_data.get("tumor_types", ""),
                "confidence":             scan_data.get("confidence", 0.0),
                "area_px":                scan_data.get("area_px", 0),
                "perimeter_px":           scan_data.get("perimeter_px", 0.0),
                "circularity":            scan_data.get("circularity", 0.0),
                "ai_tumor_summary":       scan_data.get("ai_tumor_summary", ""),
                "medical_history_summary": scan_data.get("medical_history_summary", ""),
                "ocr_report_files":       scan_data.get("ocr_report_files", ""),
            })
            conn.commit()
            return cursor.rowcount > 0

    def update_patient(self, patient_id: str, updates: dict) -> bool:
        """Update specific columns for an existing patient record.

        This is like updating Ronaldo's career stats when he scores another goal.
        The updated_at timestamp is automatically refreshed.

        Parameters
        ----------
        patient_id : str
            The unique patient/report ID to update.
        updates : dict
            Column → value pairs to update. patient_id cannot be changed.

        Returns
        -------
        bool
            True if a row was updated, False if patient_id not found.
        """
        if not updates:
            return False

        # Auto-update the timestamp
        updates["updated_at"] = datetime.now().isoformat(timespec="seconds")

        # Build SET clause dynamically from provided keys
        set_clause = ", ".join(f"{col} = :{col}" for col in updates)
        sql        = f"UPDATE patients SET {set_clause} WHERE patient_id = :patient_id"
        params     = {**updates, "patient_id": patient_id}

        with self._connect() as conn:
            cursor = conn.execute(sql, params)
            conn.commit()
            return cursor.rowcount > 0

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def get_patient(self, patient_id: str) -> dict | None:
        """Fetch a single patient record by patient_id.

        Returns
        -------
        dict or None
            Row as a dict, or None if not found.
        """
        sql = "SELECT * FROM patients WHERE patient_id = ? LIMIT 1;"
        with self._connect() as conn:
            row = conn.execute(sql, (patient_id,)).fetchone()
            return dict(row) if row else None

    def get_patient_by_name(self, name: str) -> list[dict]:
        """Search patients by name (case-insensitive partial match).

        Returns
        -------
        list[dict]
            List of matching rows ordered by created_at descending.
        """
        sql = """
        SELECT * FROM patients
        WHERE LOWER(patient_name) LIKE LOWER(?)
        ORDER BY created_at DESC;
        """
        with self._connect() as conn:
            rows = conn.execute(sql, (f"%{name}%",)).fetchall()
            return [dict(r) for r in rows]

    def get_all_patients(self) -> list[dict]:
        """Return all patient records ordered by most recent first.

        Returns
        -------
        list[dict]
            All rows as dicts.
        """
        sql = "SELECT * FROM patients ORDER BY created_at DESC;"
        with self._connect() as conn:
            rows = conn.execute(sql).fetchall()
            return [dict(r) for r in rows]

    def get_total_count(self) -> int:
        """Return total number of patient records in the database."""
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM patients;").fetchone()[0]

    def get_patient_history(self, name: str, mobile: str, parent_name: str = "") -> list[dict]:
        """Get complete scan history for a patient (like viewing Ronaldo's match history).

        Returns all scan records matching the name/mobile/parent combination,
        sorted by most recent scan first.

        Parameters
        ----------
        name : str
            Patient's full name.
        mobile : str
            Patient's mobile number.
        parent_name : str
            Parent/guardian name.

        Returns
        -------
        list[dict]
            All matching scan records ordered by scan_date descending.
        """
        sql = """
        SELECT s.*, p.patient_name, p.patient_mobile, p.parent_name
        FROM scan_history s
        JOIN patients p ON s.patient_id = p.patient_id
        WHERE LOWER(p.patient_name) = LOWER(?)
          AND p.patient_mobile = ?
          AND LOWER(p.parent_name) = LOWER(?)
        ORDER BY s.scan_date DESC;
        """
        with self._connect() as conn:
            rows = conn.execute(sql, (name, mobile, parent_name)).fetchall()
            return [dict(r) for r in rows]

    def get_scan_history_by_patient_id(self, patient_id: str) -> list[dict]:
        """Get all scan records for a specific patient by patient_id.

        Parameters
        ----------
        patient_id : str
            The patient's unique ID.

        Returns
        -------
        list[dict]
            All scan records for this patient ordered by scan_date descending.
        """
        sql = """
        SELECT s.*, p.patient_name, p.patient_mobile, p.parent_name
        FROM scan_history s
        JOIN patients p ON s.patient_id = p.patient_id
        WHERE s.patient_id = ?
        ORDER BY s.scan_date DESC;
        """
        with self._connect() as conn:
            rows = conn.execute(sql, (patient_id,)).fetchall()
            return [dict(r) for r in rows]

    def patient_exists(self, patient_id: str) -> bool:
        """Check whether a patient_id already exists in the database."""
        sql = "SELECT 1 FROM patients WHERE patient_id = ? LIMIT 1;"
        with self._connect() as conn:
            return conn.execute(sql, (patient_id,)).fetchone() is not None

    # ------------------------------------------------------------------
    # Delete
    # ------------------------------------------------------------------

    def delete_patient(self, patient_id: str) -> bool:
        """Delete a patient record by patient_id.

        Returns
        -------
        bool
            True if a row was deleted, False if patient_id not found.
        """
        sql = "DELETE FROM patients WHERE patient_id = ?;"
        with self._connect() as conn:
            cursor = conn.execute(sql, (patient_id,))
            conn.commit()
            return cursor.rowcount > 0

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    @property
    def db_file(self) -> str:
        """Return the absolute path of the database file as a string."""
        return str(self.db_path)