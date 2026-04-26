"""
Smart Patient Detection and Visit Management System

This module provides intelligent patient detection and safe visit recording
to prevent duplicate patient creation while preserving complete visit history.
"""

import sqlite3
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Union


def get_or_create_patient(
    db: sqlite3.Connection,
    name: str,
    mobile: str,
    parent_name: str = ""
) -> Dict[str, Union[str, List[Dict]]]:
    """
    Smart patient detection with strict and soft matching.
    
    Args:
        db: SQLite database connection
        name: Patient name (will be normalized)
        mobile: Patient mobile number
        parent_name: Parent/guardian name (will be normalized)
        
    Returns:
        Dict with status and appropriate data:
        - "existing": {"status": "existing", "patient_id": str, "patient": dict}
        - "possible_match": {"status": "possible_match", "candidates": list}
        - "new": {"status": "new", "patient_id": str}
    """
    
    # Ensure connection has row_factory for dict-like access
    if not hasattr(db, 'row_factory') or db.row_factory is None:
        db.row_factory = sqlite3.Row
    
    # STEP 1 - Normalize input
    normalized_name = name.strip().lower()
    normalized_parent = parent_name.strip().lower()
    mobile = mobile.strip()
    
    # STEP 2 - STRICT MATCH
    strict_query = """
    SELECT * FROM patients
    WHERE LOWER(patient_name) = LOWER(?)
    AND patient_mobile = ?
    AND LOWER(parent_name) = LOWER(?)
    LIMIT 1;
    """
    
    cursor = db.execute(strict_query, (name, mobile, parent_name))
    strict_match = cursor.fetchone()
    
    if strict_match:
        # Convert Row to dict properly
        patient_dict = {key: strict_match[key] for key in strict_match.keys()}
        return {
            "status": "existing",
            "patient_id": patient_dict["patient_id"],
            "patient": patient_dict
        }
    
    # STEP 3 - SOFT MATCH (fallback)
    soft_query = """
    SELECT * FROM patients
    WHERE patient_mobile = ?
    ORDER BY created_at DESC;
    """
    
    cursor = db.execute(soft_query, (mobile,))
    soft_matches = cursor.fetchall()
    
    if soft_matches:
        candidates = [{key: row[key] for key in row.keys()} for row in soft_matches]
        return {
            "status": "possible_match",
            "candidates": candidates
        }
    
    # STEP 4 - NEW PATIENT
    # Generate patient_id (format: NP-YYYYMMDD-XXXXXX)
    timestamp = datetime.now().strftime("%Y%m%d")
    unique_suffix = uuid.uuid4().hex[:6].upper()
    patient_id = f"NP-{timestamp}-{unique_suffix}"
    
    # Insert new patient
    now = datetime.now().isoformat(timespec="seconds")
    insert_query = """
    INSERT INTO patients (
        patient_id, patient_name, patient_age, patient_mobile, parent_name,
        created_at, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?);
    """
    
    # Note: We'll insert age separately when we have it
    db.execute(insert_query, (
        patient_id, name, None, mobile, parent_name, now, now
    ))
    db.commit()
    
    return {
        "status": "new",
        "patient_id": patient_id
    }


def add_patient_visit(
    db: sqlite3.Connection,
    patient_id: str,
    scan_data: Dict
) -> Dict[str, str]:
    """
    Add a new visit/scan record for an existing patient.
    
    Args:
        db: SQLite database connection
        patient_id: Existing patient ID
        scan_data: Dictionary containing scan information
        
    Returns:
        Dict with status and scan_id
        
    Raises:
        ValueError: If patient_id doesn't exist
    """
    
    # Ensure connection has row_factory for dict-like access
    if not hasattr(db, 'row_factory') or db.row_factory is None:
        db.row_factory = sqlite3.Row
    
    # Validate patient_id exists
    validation_query = "SELECT 1 FROM patients WHERE patient_id = ?"
    cursor = db.execute(validation_query, (patient_id,))
    
    if not cursor.fetchone():
        raise ValueError(f"Patient with ID {patient_id} does not exist")
    
    # Generate scan_id and scan_date
    timestamp = datetime.now().strftime("%Y%m%d")
    unique_suffix = uuid.uuid4().hex[:6].upper()
    scan_id = f"SCAN-{timestamp}-{unique_suffix}"
    scan_date = datetime.now().isoformat(timespec="seconds")
    
    # Insert scan record
    insert_query = """
    INSERT INTO scan_history (
        scan_id, patient_id, scan_date, pdf_filename, pdf_filepath,
        num_detections, tumor_types, confidence,
        area_px, perimeter_px, circularity,
        ai_tumor_summary, medical_history_summary, ocr_report_files
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    """
    
    db.execute(insert_query, (
        scan_id,
        patient_id,
        scan_date,
        scan_data.get("pdf_filename", ""),
        scan_data.get("pdf_filepath", ""),
        scan_data.get("num_detections", 0),
        scan_data.get("tumor_types", ""),
        scan_data.get("confidence", 0.0),
        scan_data.get("area_px", 0),
        scan_data.get("perimeter_px", 0.0),
        scan_data.get("circularity", 0.0),
        scan_data.get("ai_tumor_summary", ""),
        scan_data.get("medical_history_summary", ""),
        scan_data.get("ocr_report_files", "")
    ))
    
    db.commit()
    
    return {
        "status": "success",
        "scan_id": scan_id
    }


def get_patient_visit_history(
    db: sqlite3.Connection,
    patient_id: str
) -> List[Dict]:
    """
    Get complete visit history for a patient.
    
    Args:
        db: SQLite database connection
        patient_id: Patient ID
        
    Returns:
        List of visit records ordered by date (newest first)
    """
    
    # Ensure connection has row_factory for dict-like access
    if not hasattr(db, 'row_factory') or db.row_factory is None:
        db.row_factory = sqlite3.Row
    
    query = """
    SELECT s.*, p.patient_name, p.patient_mobile, p.parent_name
    FROM scan_history s
    JOIN patients p ON s.patient_id = p.patient_id
    WHERE s.patient_id = ?
    ORDER BY s.scan_date DESC;
    """
    
    cursor = db.execute(query, (patient_id,))
    return [{key: row[key] for key in row.keys()} for row in cursor.fetchall()]


def update_patient_basic_info(
    db: sqlite3.Connection,
    patient_id: str,
    age: Optional[int] = None,
    name: Optional[str] = None,
    mobile: Optional[str] = None,
    parent_name: Optional[str] = None
) -> bool:
    """
    Update basic patient information safely (only if provided).
    
    Args:
        db: SQLite database connection
        patient_id: Patient ID
        age: New age (optional)
        name: New name (optional)
        mobile: New mobile (optional)
        parent_name: New parent name (optional)
        
    Returns:
        True if update successful, False otherwise
    """
    
    updates = []
    params = []
    
    # Build dynamic update query
    if age is not None:
        updates.append("patient_age = ?")
        params.append(age)
    
    if name is not None:
        updates.append("patient_name = ?")
        params.append(name)
    
    if mobile is not None:
        updates.append("patient_mobile = ?")
        params.append(mobile)
    
    if parent_name is not None:
        updates.append("parent_name = ?")
        params.append(parent_name)
    
    if not updates:
        return False  # No updates provided
    
    # Add timestamp and patient_id
    updates.append("updated_at = ?")
    params.append(datetime.now().isoformat(timespec="seconds"))
    params.append(patient_id)
    
    query = f"UPDATE patients SET {', '.join(updates)} WHERE patient_id = ?"
    
    db.execute(query, params)
    db.commit()
    
    return True
