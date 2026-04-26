"""
Streamlit UI components for smart patient detection and confirmation
"""

import streamlit as st
import sqlite3
from database import PatientDB
from patient_management import get_or_create_patient, add_patient_visit


def render_patient_confirmation_ui(
    possible_matches: list,
    patient_name: str,
    patient_mobile: str,
    parent_name: str
) -> dict:
    """
    Render UI for patient confirmation when possible matches are found.
    
    Args:
        possible_matches: List of candidate patient records
        patient_name: Current input name
        patient_mobile: Current input mobile
        parent_name: Current input parent name
        
    Returns:
        Dict with user selection result
    """
    
    st.warning("Possible existing patient found with same mobile number")
    
    # Display current input
    st.markdown("### Current Input:")
    st.info(f"**Name:** {patient_name}\n**Mobile:** {patient_mobile}\n**Parent:** {parent_name}")
    
    st.markdown("### Possible Matches:")
    
    # Display each candidate
    for i, candidate in enumerate(possible_matches, 1):
        with st.container():
            st.markdown(f"**Option {i}:**")
            col1, col2, col3 = st.columns([3, 2, 2])
            
            with col1:
                st.write(f"**Name:** {candidate['patient_name']}")
                st.write(f"**Mobile:** {candidate['patient_mobile']}")
                st.write(f"**Parent:** {candidate['parent_name']}")
                st.write(f"**Patient ID:** `{candidate['patient_id']}`")
            
            with col2:
                if st.button(f"Use This Patient", key=f"use_{candidate['patient_id']}"):
                    return {
                        "action": "use_existing",
                        "patient_id": candidate['patient_id'],
                        "patient": candidate
                    }
            
            with col3:
                if st.button(f"View History", key=f"view_{candidate['patient_id']}"):
                    # Show visit history for this patient
                    db = PatientDB()
                    history = db.get_scan_history_by_patient_id(candidate['patient_id'])
                    if history:
                        st.write(f"**Visits:** {len(history)}")
                        for visit in history[:2]:  # Show last 2 visits
                            st.write(f"- {visit['scan_date'][:10]}: {visit.get('num_detections', 0)} detections")
                        if len(history) > 2:
                            st.write(f"... and {len(history) - 2} more")
                    else:
                        st.write("**Visits:** 0")
            
            st.divider()
    
    # Option to create new patient
    st.markdown("### Or Create New Patient:")
    if st.button("Create New Patient", type="primary", key="create_new"):
        return {
            "action": "create_new",
            "patient_id": None,
            "patient": None
        }
    
    return {"action": "waiting"}


def render_patient_form():
    """
    Render the patient input form with smart detection.
    
    Returns:
        Dict with form submission result
    """
    
    st.markdown("### Patient Information")
    
    # Input fields
    col1, col2 = st.columns(2)
    
    with col1:
        patient_name = st.text_input("Patient Name*", key="patient_name")
        patient_mobile = st.text_input("Mobile Number*", key="patient_mobile")
    
    with col2:
        patient_age = st.number_input("Age", min_value=0, max_value=150, key="patient_age")
        parent_name = st.text_input("Parent/Guardian Name", key="parent_name")
    
    # Submit button
    submitted = st.button("Proceed with Analysis", type="primary", key="submit_patient")
    
    if submitted:
        # Validate required fields
        if not patient_name.strip():
            st.error("Patient name is required")
            return {"status": "error", "message": "Patient name is required"}
        
        if not patient_mobile.strip():
            st.error("Mobile number is required")
            return {"status": "error", "message": "Mobile number is required"}
        
        # Smart patient detection
        db = PatientDB()
        
        try:
            result = get_or_create_patient(
                db._connect(),
                patient_name.strip(),
                patient_mobile.strip(),
                parent_name.strip()
            )
            
            if result["status"] == "existing":
                # Update age if provided
                if patient_age:
                    from patient_management import update_patient_basic_info
                    db_conn = db._connect()
                    update_patient_basic_info(
                        db_conn, 
                        result["patient_id"], 
                        age=patient_age
                    )
                
                st.success(f"Existing patient found: {result['patient_name']}")
                return {
                    "status": "existing",
                    "patient_id": result["patient_id"],
                    "patient": result["patient"]
                }
            
            elif result["status"] == "possible_match":
                # Show confirmation UI
                confirmation_result = render_patient_confirmation_ui(
                    result["candidates"],
                    patient_name.strip(),
                    patient_mobile.strip(),
                    parent_name.strip()
                )
                
                if confirmation_result["action"] == "use_existing":
                    # Update age if provided
                    if patient_age:
                        from patient_management import update_patient_basic_info
                        db_conn = db._connect()
                        update_patient_basic_info(
                            db_conn, 
                            confirmation_result["patient_id"], 
                            age=patient_age
                        )
                    
                    return {
                        "status": "existing",
                        "patient_id": confirmation_result["patient_id"],
                        "patient": confirmation_result["patient"]
                    }
                
                elif confirmation_result["action"] == "create_new":
                    # Create new patient
                    new_result = get_or_create_patient(
                        db._connect(),
                        patient_name.strip(),
                        patient_mobile.strip(),
                        parent_name.strip()
                    )
                    
                    # Update age if provided
                    if patient_age:
                        from patient_management import update_patient_basic_info
                        db_conn = db._connect()
                        update_patient_basic_info(
                            db_conn, 
                            new_result["patient_id"], 
                            age=patient_age
                        )
                    
                    return {
                        "status": "new",
                        "patient_id": new_result["patient_id"],
                        "patient": None
                    }
                
                else:
                    # User hasn't decided yet
                    return {"status": "waiting", "message": "Please select an option"}
            
            elif result["status"] == "new":
                # Update age if provided
                if patient_age:
                    from patient_management import update_patient_basic_info
                    db_conn = db._connect()
                    update_patient_basic_info(
                        db_conn, 
                        result["patient_id"], 
                        age=patient_age
                    )
                
                st.success(f"New patient created: {patient_name}")
                return {
                    "status": "new",
                    "patient_id": result["patient_id"],
                    "patient": None
                }
                
        except Exception as e:
            st.error(f"Error processing patient information: {e}")
            return {"status": "error", "message": str(e)}
    
    return {"status": "waiting", "message": "Please fill in patient information"}


def render_visit_summary(patient_id: str, scan_data: dict):
    """
    Render a summary of the visit that was just recorded.
    
    Args:
        patient_id: Patient ID
        scan_data: Scan data dictionary
    """
    
    st.success("Visit recorded successfully!")
    
    # Get patient info
    db = PatientDB()
    patient = db.find_existing_patient_by_id(patient_id)
    
    if patient:
        st.markdown("### Visit Summary")
        col1, col2 = st.columns(2)
        
        with col1:
            st.write(f"**Patient:** {patient['patient_name']}")
            st.write(f"**Patient ID:** `{patient_id}`")
            st.write(f"**Mobile:** {patient['patient_mobile']}")
        
        with col2:
            st.write(f"**Scan ID:** `{scan_data.get('scan_id', 'N/A')}`")
            st.write(f"**Date:** {scan_data.get('scan_date', 'N/A')[:10]}")
            st.write(f"**Detections:** {scan_data.get('num_detections', 0)}")
        
        # Show recent visits
        history = db.get_scan_history_by_patient_id(patient_id)
        if len(history) > 1:
            st.write(f"**Total Visits:** {len(history)}")
            st.write("**Recent Visits:**")
            for i, visit in enumerate(history[:3], 1):
                st.write(f"{i}. {visit['scan_date'][:10]} - {visit.get('num_detections', 0)} detections")


def integrate_with_app_workflow():
    """
    Example of how to integrate the patient management system with the main app workflow.
    
    This function shows how to replace the existing patient detection logic in app.py
    """
    
    # In your main app.py, replace the existing patient detection logic with:
    
    """
    # Replace this section in _save_report_artifacts function:
    
    # OLD CODE:
    # existing_patient = db.find_existing_patient(patient_name, patient_mobile, parent_name)
    # if existing_patient:
    #     # ... update logic
    # else:
    #     # ... insert logic
    
    # NEW CODE:
    patient_result = render_patient_form()
    
    if patient_result["status"] in ["existing", "new"]:
        patient_id = patient_result["patient_id"]
        
        # Prepare scan data
        scan_data = {
            "pdf_filename": pdf_path.name,
            "pdf_filepath": str(pdf_path.resolve()),
            "num_detections": metrics.get("num_detections", 0),
            "tumor_types": ", ".join(tumor_types) if tumor_types else "",
            "confidence": metrics.get("confidence", 0.0),
            "area_px": metrics.get("area", 0),
            "perimeter_px": metrics.get("perimeter", 0.0),
            "circularity": metrics.get("circularity", 0.0),
            "ai_tumor_summary": ai_summary,
            "medical_history_summary": medical_history_summary,
            "ocr_report_files": ocr_report_files,
        }
        
        # Add visit record
        db_conn = db._connect()
        visit_result = add_patient_visit(db_conn, patient_id, scan_data)
        
        if visit_result["status"] == "success":
            scan_data["scan_id"] = visit_result["scan_id"]
            render_visit_summary(patient_id, scan_data)
        
        return pdf_path, patient_id, "scan_added"
    
    elif patient_result["status"] == "waiting":
        st.info("Please complete patient information to proceed")
        return None, None, "waiting"
    
    else:
        st.error(patient_result.get("message", "Error processing patient information"))
        return None, None, "error"
    """
    
    pass
