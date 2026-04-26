import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
from database import PatientDB

def search_patients_page():
    """
    Patient Search & Filter Page
    Search for patients by ID or phone number in the NeuroPrecision database.
    """
    st.title(" Patient Search & Filter")
    st.markdown("---")
    
    # Create two columns for search inputs
    col1, col2, col3 = st.columns([2, 2, 1])
    
    with col1:
        patient_id = st.text_input(
            " Patient ID",
            placeholder="Enter Patient ID...",
            help="Search by unique patient identifier"
        )
    
    with col2:
        phone_number = st.text_input(
            " Phone Number",
            placeholder="Enter phone number...",
            help="Search by mobile number"
        )
    
    with col3:
        st.write("")  # Spacing
        st.write("")  # Spacing
        search_button = st.button(" Search", type="primary", use_container_width=True)
    
    st.markdown("---")
    
    # Search functionality
    if search_button:
        # Validate that at least one search field is filled
        if not patient_id and not phone_number:
            st.warning(" Please enter at least one search criteria (Patient ID or Phone Number)")
            return
        
        # Perform search
        results = search_in_database(patient_id, phone_number)
        
        if results:
            st.success(f" Found {len(results)} patient record(s)!")
            display_results(results)
        else:
            st.info(" No patients found matching your search criteria.")
            st.markdown("""
            **Tips for better search:**
            - Double-check the Patient ID or Phone Number
            - Try searching with just one field at a time
            - Make sure the patient is registered in the system
            """)
    else:
        # Show help message when page loads
        st.info("""
        ### How to Search:
        1. **Enter Patient ID** - Search by unique identifier
        2. **Enter Phone Number** - Search by mobile number
        3. **Use both fields** - For more precise filtering
        4. Click **Search** to find matching records
        """)


def search_in_database(patient_id, phone_number):
    """
    Search for patients in the NeuroPrecision database using correct methods.
    """
    try:
        # Import NeuroPrecision database
        from database import PatientDB
        db = PatientDB()
        
        # Search patients using the correct database methods
        results = []
        
        if patient_id:
            # Search by patient ID
            patient = db.get_patient(patient_id)
            if patient:
                # If phone number is also provided, check if it matches
                if phone_number:
                    if phone_number in str(patient.get('patient_mobile', '')):
                        results = [patient]
                else:
                    results = [patient]
        elif phone_number:
            # Search by phone number - need to search all patients and filter
            all_patients = db.get_all_patients()
            results = [p for p in all_patients if phone_number in str(p.get('patient_mobile', ''))]
        
        return results
        
    except Exception as e:
        st.error(f" Database error: {e}")
        return []


def display_results(results):
    """
    Display search results in a clean, formatted table.
    """
    # Convert results to DataFrame for better display
    df = pd.DataFrame(results)
    
    # Reorder columns to show most important info first
    important_cols = ['patient_id', 'patient_name', 'patient_mobile', 'patient_age', 'parent_name']
    
    # Only include columns that exist in dataframe
    display_cols = [col for col in important_cols if col in df.columns]
    
    # Add any remaining columns
    remaining_cols = [col for col in df.columns if col not in display_cols]
    final_cols = display_cols + remaining_cols
    
    df = df[final_cols]
    
    # Style dataframe
    st.dataframe(
        df,
        width='stretch',
        height=min(400, len(df) * 35 + 38),  # Dynamic height based on rows
        hide_index=True
    )
    
    # Add download button
    csv = df.to_csv(index=False)
    st.download_button(
        label="📥 Download Results as CSV",
        data=csv,
        file_name=f"patient_search_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
        width='stretch'
    )
    
    # Show individual patient cards for detailed view
    st.markdown("---")
    st.subheader("📋 Detailed View")
    
    for idx, patient in enumerate(results):
        name = patient.get('patient_name', 'Unknown')
        patient_id = patient.get('patient_id', 'N/A')
        mobile = patient.get('patient_mobile', 'N/A')
        age = patient.get('patient_age', 'N/A')
        parent = patient.get('parent_name', 'N/A')
        
        with st.expander(f"👤 {name} - ID: {patient_id}"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**📱 Phone:** {mobile}")
                st.write(f"**🎂 Age:** {age}")
            
            with col2:
                st.write(f"**👨 Parent/Guardian:** {parent}")
                st.write(f"**🆔 Patient ID:** {patient_id}")
                st.write(f"**� Created:** {patient.get('created_at', 'N/A')}")
                # Add any other fields from your database
                if 'created_at' in patient:
                    st.write(f"**📅 Registered:** {patient.get('created_at', 'N/A')}")


# Add this to your main app navigation
def add_to_main_navigation():
    """
    Instructions to add this page to your main Streamlit app navigation.
    """
    example_code = '''
# In your main app.py file, add this to your navigation/sidebar:

import patient_search

# Option 1: Using st.sidebar
page = st.sidebar.radio(
    "Navigation",
    ["Home", "Upload MRI", "Patient Search", "Reports"]  # Add "Patient Search" here
)

if page == "Patient Search":
    patient_search.search_patients_page()

# Option 2: Using tabs
tab1, tab2, tab3 = st.tabs(["Home", "Upload MRI", "Patient Search"])

with tab3:
    patient_search.search_patients_page()
'''
    return example_code


if __name__ == "__main__":
    # For testing purposes
    search_patients_page()
