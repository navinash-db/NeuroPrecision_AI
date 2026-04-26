"""
app.py – NeuroPrecision AI
============================
Main Streamlit application entry point for the NeuroPrecision AI Medical
Analysis Dashboard.
"""

import base64
import json
import io
import os
import re
import zipfile
import uuid
from datetime import datetime
from pathlib import Path
import requests as http_requests
import streamlit as st
from PIL import Image
import patient_search
import chatbot_assistant
from core import load_model, run_inference, extract_metrics, show_debug_panel
from pdf_report import generate_pdf_report
from utils import pil_to_cv2
from ocr_extract import extract_text_from_upload
from database import PatientDB

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="NeuroPrecision AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed",
    menu_items={
        "About": (
            "**NeuroPrecision AI** – Medical MRI Analysis Dashboard\n\n"
            "Built with Streamlit & YOLOv26-seg for Final Year Project 2026."
        )   
    },
)

# ---------------------------------------------------------------------------
# Custom CSS – Midnight Medical theme
# ---------------------------------------------------------------------------

MIDNIGHT_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp {
    background: linear-gradient(135deg, #020818 0%, #0a0e1a 40%, #0d1520 100%);
    color: #e2e8f0;
}
[data-testid="collapsedControl"] { display: none; }

/* Hero section */
.hero-title {
    font-size: 3.5rem;
    font-weight: 800;
    color: #ffffff;
    text-align: center;
    margin: 0;
    line-height: 1.2;
    text-shadow: 0 2px 8px rgba(0,0,0,0.3);
}

.hero-subtitle {
    font-size: 1rem;
    font-weight: 500;
    color: #94a3b8;
    text-align: center;
    margin-top: 0.5rem;
    opacity: 0.9;
}

/* Section labels */
.section-label {
    font-size: 0.75rem;
    font-weight: 600;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 1rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

/* Glass card effect */
.glass-card {
    background: rgba(255, 255, 255, 0.1);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.2);
    border-radius: 16px;
    padding: 2rem;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.12);
}

/* Metrics styling */
.metric-card {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 12px;
    padding: 1.5rem;
    text-align: center;
}

/* -----------------------------------------------------
   STRICT FLOATING CHATBOT CSS
   ----------------------------------------------------- */

/* 1. The wrapper */
div[data-testid="stPopover"] {
    position: fixed !important;
    bottom: 30px !important;
    right: 30px !important;
    width: max-content !important; 
    height: max-content !important;
    z-index: 999999 !important;
    transform: none !important;
}

/* 2. The circular button */
div[data-testid="stPopover"] > button {
    width: 65px !important;
    height: 65px !important;
    border-radius: 50% !important; 
    padding: 0 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    color: white !important;
    border: none !important;
    box-shadow: 0 4px 15px rgba(0,0,0,0.5) !important;
    transition: transform 0.3s ease !important;
}

/* Hide default streamlit arrow in popover */
div[data-testid="stPopover"] > button svg {
    display: none !important;
}

div[data-testid="stPopover"] > button:hover {
    transform: scale(1.1) !important;
}

div[data-testid="stPopover"] > button p {
    font-size: 32px !important; 
    margin: 0 !important;
}

/* 3. The popup window */
div[data-testid="stPopoverBody"] {
    position: fixed !important;
    bottom: 110px !important; /* Forces it above the button */
    right: 30px !important;
    left: auto !important; 
    top: auto !important;
    transform: none !important;
    width: 380px !important;
    background: #0d1520 !important;
    border: 1px solid rgba(255, 255, 255, 0.2) !important;
    border-radius: 16px !important;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.5) !important;
}

/* -----------------------------------------------------
   FORM BUTTON SEPARATIONS (FIXED OVERLAP)
   ----------------------------------------------------- */

/* Chatbot Send Button (Secondary Type) */
[data-testid="stFormSubmitButton"] button[kind="secondary"] {
    background-color: transparent !important;
    border: 2px solid #ef4444 !important;
    color: #ef4444 !important;
    border-radius: 50% !important;
    width: 42px !important;
    height: 42px !important;
    display: flex !important;
    justify-content: center !important;
    align-items: center !important;
    padding: 0 !important;
    transition: all 0.2s ease !important;
    margin-top: 2px !important;
}

[data-testid="stFormSubmitButton"] button[kind="secondary"]:hover {
    background-color: #ef4444 !important;
    color: white !important;
}

[data-testid="stFormSubmitButton"] button[kind="secondary"] p {
    font-size: 1.2rem !important;
    margin: 0 !important;
}

/* Primary Form Button (Proceed with Analysis) */
[data-testid="stFormSubmitButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0.75rem 2rem !important;
    font-weight: 600 !important;
    font-size: 1rem !important;
    cursor: pointer !important;
    transition: all 0.3s ease !important;
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4) !important;
    width: 100% !important;
    height: auto !important; /* Prevents it from copying the 42px height */
}

[data-testid="stFormSubmitButton"] button[kind="primary"]:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6) !important;
    background: linear-gradient(135deg, #764ba2 0%, #667eea 100%) !important;
}

[data-testid="stFormSubmitButton"] button[kind="primary"]:active {
    transform: translateY(0) !important;
}

/* -----------------------------------------------------
   UI POLISH & OVERRIDES
   ----------------------------------------------------- */

/* 1. Modern Pill-Style Tabs */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 8px;
    background-color: rgba(255, 255, 255, 0.03);
    padding: 0.5rem;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.05);
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    background-color: transparent;
    border-radius: 8px;
    padding: 0.5rem 1rem;
    border: none;
    color: #94a3b8;
}
[data-testid="stTabs"] [data-baseweb="tab"]:hover {
    color: #ffffff;
}
[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    display: none; /* Hides the default red underline */
}

/* 2. Glassmorphism Metric Cards */
[data-testid="stMetric"] {
    background: rgba(255, 255, 255, 0.03);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.1);
    padding: 1.2rem;
    border-radius: 12px;
    box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    transition: transform 0.2s ease, border-color 0.2s ease;
}
[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    border-color: rgba(102, 126, 234, 0.5);
}
[data-testid="stMetricValue"] {
    color: #ffffff;
}

/* 3. Image Framing */
[data-testid="stImage"] img {
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.15);
    box-shadow: 0 4px 10px rgba(0, 0, 0, 0.3);
}

/* 4. Smooth Fade-in Animations for Tab Content */
div[data-testid="stTabs"] > div[role="tabpanel"] {
    animation: fadeIn 0.4s ease-out;
}
@keyframes fadeIn {
    0% { opacity: 0; transform: translateY(10px); }
    100% { opacity: 1; transform: translateY(0); }
}

/* Make Expanders look like cards (for batch results & reports) */
[data-testid="stExpander"] {
    background: rgba(255, 255, 255, 0.02);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    margin-bottom: 0.5rem;
}

/* -----------------------------------------------------
   FINAL UI POLISH (SCROLLBARS, INPUTS, UPLOADER)
   ----------------------------------------------------- */

/* Sleek Dark Mode Scrollbars */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}
::-webkit-scrollbar-track {
    background: transparent;
}
::-webkit-scrollbar-thumb {
    background: #1e293b;
    border-radius: 4px;
}
::-webkit-scrollbar-thumb:hover {
    background: #334155;
}

/* Glassmorphism Input Fields (Patient Form) */
[data-testid="stTextInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTextArea"] textarea {
    background-color: rgba(255, 255, 255, 0.03) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    color: #e2e8f0 !important;
    border-radius: 8px !important;
    transition: all 0.3s ease;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stDateInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: #667eea !important;
    box-shadow: 0 0 0 1px #667eea !important;
    background-color: rgba(255, 255, 255, 0.08) !important;
}

/* Styled Drag-and-Drop Uploader */
[data-testid="stFileUploader"] section {
    background-color: rgba(255, 255, 255, 0.02) !important;
    border: 2px dashed rgba(255, 255, 255, 0.2) !important;
    border-radius: 12px !important;
    transition: all 0.3s ease;
}
[data-testid="stFileUploader"] section:hover {
    border-color: #38bdf8 !important;
    background-color: rgba(56, 189, 248, 0.05) !important;
}

/* Clean up Chat Message Bubbles */
[data-testid="stChatMessage"] {
    background-color: rgba(255, 255, 255, 0.02);
    border: 1px solid rgba(255, 255, 255, 0.05);
    border-radius: 12px;
    padding: 0.5rem 1rem;
    margin-bottom: 0.5rem;
}

</style>
"""

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CUSTOM_MODEL_PATH = os.getenv("CUSTOM_MODEL_PATH", "best.pt")
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.25"))
COLAB_API_URL = os.getenv("COLAB_API_URL", "http://localhost:8000")

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def calculate_age(dob):
    """Calculate age from date of birth"""
    today = datetime.now().date()
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    return age

def check_api_health() -> bool:
    try:
        response = http_requests.get(f"{COLAB_API_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False

def get_medgemma_summary(image: Image.Image, metrics: dict) -> str:
    try:
        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        img_base64 = base64.b64encode(buffered.getvalue()).decode()
        
        response = http_requests.post(
            f"{COLAB_API_URL}/analyze",
            json={"image": img_base64, "metrics": metrics},
            timeout=45
        )
        
        if response.status_code == 200:
            return response.json().get('summary', 'AI summary not available')
        else:
            return f"AI summary service error (Status: {response.status_code})"
    except Exception as e:
        return f"Error generating summary: {str(e)}"

# ---------------------------------------------------------------------------
# Upload modes
# ---------------------------------------------------------------------------

def single_mode(model, api_online: bool) -> None:
    st.markdown("---")
    st.markdown("<p class='section-label'>📤 Single Image Analysis</p>", unsafe_allow_html=True)
    
    uploaded_file = st.file_uploader(
        "Upload MRI Image",
        type=["jpg", "jpeg", "png"],
        help="Upload a brain MRI image for tumor detection and analysis"
    )
    
    if not uploaded_file:
        st.info("Please upload a brain MRI image to begin analysis.")
        return

    st.image(uploaded_file, caption="Uploaded MRI", width='stretch')
    
    # Patient Details Form
    st.markdown("---")
    st.markdown("<p class='section-label'> Patient Information</p>", unsafe_allow_html=True)
    
    with st.form("patient_details_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            patient_name = st.text_input("Patient Name *", placeholder="Enter patient's full name")
            dob = st.date_input("Date of Birth *", max_value=datetime.now().date(), min_value=datetime(1900, 1, 1).date())
            mobile = st.text_input("Mobile Number *", placeholder="Enter 10-digit mobile number")
        
        with col2:
            parent_name = st.text_input("Parent/Guardian Name *", placeholder="Enter parent or guardian name")
            
            st.markdown("**Medical Reports (Optional)**")
            medical_reports = st.file_uploader(
                "Upload Medical Reports (PDF/Images)",
                type=["pdf", "jpg", "jpeg", "png"],
                accept_multiple_files=True,
                help="Upload medical reports for OCR analysis and AI summarization"
            )
            
            # Store OCR results and summary
            ocr_text = ""
            medical_summary = ""
            
            if medical_reports:
                with st.spinner("Extracting text from medical reports..."):
                    try:
                        from ocr_extract import extract_text_from_upload
                        ocr_text = ""
                        for report in medical_reports:
                            extracted = extract_text_from_upload(report)
                            if extracted:
                                ocr_text += extracted + "\n\n"
                        
                        if ocr_text.strip():
                            st.success(f"Successfully extracted text from {len(medical_reports)} file(s)")
                            
                            # Send to MedGemma for summarization
                            with st.spinner("Generating medical history summary with AI..."):
                                try:
                                    import requests
                                    response = requests.post(
                                        f"{COLAB_API_URL}/history",
                                        json={"prompt": f"Please summarize this medical history: {ocr_text}"},
                                        timeout=60
                                    )
                                    if response.status_code == 200:
                                        medical_summary = response.json().get("summary", "No summary generated")
                                        st.info("Medical history summary generated successfully!")
                                    else:
                                        medical_summary = "Could not generate summary because Medgemma is offline"
                                except Exception as e:
                                    medical_summary = f"Summary generation failed: {str(e)}"
                        else:
                            st.warning("No text could be extracted from the uploaded files")
                    except Exception as e:
                        st.error(f"OCR extraction failed: {e}")
                        ocr_text = ""
                        medical_summary = ""
        
        # We use type="primary" here so the CSS specifically targets it
        submitted = st.form_submit_button("Proceed with Analysis", type="primary")
        
        if not submitted:
            st.stop()
            
        # Validate required fields
        if not all([patient_name, dob, mobile, parent_name]):
            st.error("Please fill all required fields marked with *")
            st.stop()
            
        # Validate mobile number
        if not (mobile.isdigit() and len(mobile) == 10):
            st.error("Please enter a valid 10-digit mobile number")
            st.stop()
    
    with st.spinner("🔄 Analyzing with YOLOv26-seg..."):
        try:
            pil_image = Image.open(uploaded_file).convert("RGB")
            image_array = pil_to_cv2(pil_image)
            results = run_inference(model, image_array, conf=CONFIDENCE_THRESHOLD)
            
            detection_img, mask_img, unet_img, unet_mask_img, combined_img, metrics = extract_metrics(results, image_array)
            
            num_det = metrics.get("num_detections", 0)
            tumor_types = metrics.get("tumor_types", [])
            confidence = metrics.get("confidence", 0.0)
            
            st.markdown("---")
            st.markdown("<p class='section-label'>🔍 Detection Results</p>", unsafe_allow_html=True)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Tumors Detected", num_det)
            with col2:
                st.metric("Confidence", f"{confidence*100:.1f}%")
            with col3:
                st.metric("Tumor Types", ", ".join(tumor_types) if tumor_types else "None")
            
            st.markdown("### 📊 Analysis Images")
            unet_info = metrics.get("unet_info", {})
            unet_used = unet_info.get("unet_used", False)
            
            if unet_used and unet_img is not None:
                col_orig, col_det, col_mask, col_unet, col_combined = st.columns(5, gap="small")
                
                with col_orig:
                    st.image(pil_image, width='stretch')
                    st.markdown("<div style='text-align:center; font-size:0.75rem; color:#94a3b8; margin-top:0.5rem;'>Original MRI</div>", unsafe_allow_html=True)
                
                with col_det:
                    st.image(detection_img, width='stretch')
                    st.markdown("<div style='text-align:center; font-size:0.75rem; color:#38bdf8; margin-top:0.5rem;'>YOLO Detection</div>", unsafe_allow_html=True)
                
                with col_mask:
                    st.image(unet_mask_img, width='stretch')
                    st.markdown("<div style='text-align:center; font-size:0.75rem; color:#64748b; margin-top:0.5rem;'>UNET Mask</div>", unsafe_allow_html=True)
                
                with col_unet:
                    st.image(unet_img, width='stretch')
                    st.markdown("<div style='text-align:center; font-size:0.75rem; color:#ef4444; margin-top:0.5rem;'>UNET Segmentation</div>", unsafe_allow_html=True)
                
                with col_combined:
                    st.image(combined_img, width='stretch')
                    st.markdown("<div style='text-align:center; font-size:0.75rem; color:#a855f7; margin-top:0.5rem;'>Combined View</div>", unsafe_allow_html=True)
                tumor_area = unet_info.get("tumor_area_pixels", 0)
                tumor_percent = unet_info.get("tumor_percentage", 0.0)
                st.info(f"**Tumor Area:** {tumor_area:,} pixels ({tumor_percent:.1f}% of image)")
            else:
                col1, col2 = st.columns(2, gap="medium")
                
                with col1:
                    st.image(pil_image, width='stretch')
                    st.markdown("<div style='text-align:center; font-size:0.75rem; color:#94a3b8; margin-top:0.5rem;'>Original MRI</div>", unsafe_allow_html=True)
                with col2:
                    st.image(detection_img, width='stretch')
                    st.markdown("<div style='text-align:center; font-size:0.75rem; color:#38bdf8; margin-top:0.5rem;'>YOLO Detection</div>", unsafe_allow_html=True)
            
            if api_online:
                st.markdown("---")
                st.markdown("<p class='section-label'>🤖 MedGemma AI Summary</p>", unsafe_allow_html=True)
                ai_summary = get_medgemma_summary(detection_img, metrics)
                st.info(ai_summary)
            else:
                ai_summary = ""
            
            # Display Medical History Summary if available
            if medical_summary:
                st.markdown("---")
                st.markdown("<p class='section-label'> Medical History Summary</p>", unsafe_allow_html=True)
                st.info(medical_summary)
            
            # Calculate age from DOB
            calculated_age = calculate_age(dob)
            
            # Generate patient ID
            patient_id = f"NP-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{patient_name[:3].upper()}"
            
            # Store patient in database
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    from database import PatientDB
                    db = PatientDB()
                    patient_record = {
                        'patient_id': patient_id,
                        'patient_name': patient_name,
                        'patient_age': calculated_age,
                        'patient_mobile': mobile,
                        'parent_name': parent_name,
                        'medical_history': ocr_text,  # Store OCR text
                        'num_detections': num_det,
                        'tumor_types': ', '.join(tumor_types),
                        'confidence': confidence,
                        'area_px': metrics.get('area_px', 0),
                        'perimeter_px': metrics.get('perimeter_px', 0.0),
                        'circularity': metrics.get('circularity', 0.0),
                        'ai_tumor_summary': ai_summary,
                        'medical_history_summary': medical_summary  # Store AI summary
                    }
                    success = db.insert_patient(patient_record)
                    if success:
                        st.success(f"Patient data saved successfully! ID: {patient_id}")
                        break  # Success, exit retry loop
                    else:
                        st.warning(f"Patient ID already exists or could not save data")
                        break  # Failed but not due to lock, exit retry loop
                except Exception as e:
                    if "database is locked" in str(e).lower() and attempt < max_retries - 1:
                        st.warning(f"Database busy, retrying... (attempt {attempt + 1}/{max_retries})")
                        import time
                        time.sleep(1)  # Wait 1 second before retry
                        continue
                    else:
                        st.warning(f"Could not save patient data: {e}")
                        break
                finally:
                    # Ensure database connection is closed
                    if 'db' in locals():
                        try:
                            del db
                        except:
                            pass
            
            # Download PDF
            st.markdown("---")
            st.markdown("<p class='section-label'> Download Report</p>", unsafe_allow_html=True)
            
            # Always pass images to PDF, even if UNET not used
            # The PDF function will handle the conditional display
            pdf_bytes = generate_pdf_report(
                metrics=metrics,
                pil_image=pil_image,
                detection_image=detection_img,
                unet_mask_image=unet_mask_img,
                unet_colored_image=unet_img,
                combined_image=combined_img,
                ai_summary=ai_summary,
                patient_name=patient_name,
                patient_age=calculated_age,
                parent_name=parent_name,
                patient_id=patient_id,
                medical_history_summary=medical_summary
            )
            
            # Save copy to reports folder
            import os
            reports_dir = os.path.join(os.path.dirname(__file__), "reports")
            os.makedirs(reports_dir, exist_ok=True)
            
            pdf_filename = f"{patient_id}_report.pdf"
            pdf_path = os.path.join(reports_dir, pdf_filename)
            
            with open(pdf_path, "wb") as f:
                f.write(pdf_bytes)
            
            st.toast(f"Report saved: {pdf_filename}", icon="✅")
            
            st.download_button(
                label="📥 Download Full Analysis Report (PDF)",
                data=pdf_bytes,
                file_name=pdf_filename,
                mime="application/pdf",
                type="primary" # Makes the button blue/gradient instead of default grey
            )
        except Exception as e:
            st.error(f"❌ Analysis failed: {str(e)}")

def batch_mode(model, api_online: bool) -> None:
    st.markdown("---")
    st.markdown("<p class='section-label'>📦 Batch Upload Mode</p>", unsafe_allow_html=True)
    
    uploaded_files = st.file_uploader(
        "Upload Multiple MRI Images",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True
    )
    
    if not uploaded_files:
        st.info("👋 Please upload MRI images to begin batch analysis.")
        return

    progress_bar = st.progress(0, text="Starting batch analysis…")
    total = len(uploaded_files)

    pdf_files = {} 
    batch_results = []

    for idx, uploaded_file in enumerate(uploaded_files):
        fname = uploaded_file.name
        stem = fname.rsplit(".", 1)[0]
        progress_bar.progress(int((idx / total) * 100), text=f"Analysing {fname} ({idx+1}/{total})…")

        try:
            pil_image = Image.open(uploaded_file).convert("RGB")
            image_array = pil_to_cv2(pil_image)
            results = run_inference(model, image_array, conf=CONFIDENCE_THRESHOLD)
            detection_img, mask_img, unet_img, unet_mask_img, combined_img, metrics = extract_metrics(results, image_array)

            num_det = metrics.get("num_detections", 0)
            tumor_types = metrics.get("tumor_types", [])
            confidence = metrics.get("confidence", 0.0)

            ai_summary = get_medgemma_summary(detection_img, metrics) if api_online else ""

            pdf_bytes = generate_pdf_report(
                metrics, pil_image, detection_img, unet_mask_img, unet_img, combined_img, ai_summary=ai_summary
            )
            pdf_files[f"{stem}_report.pdf"] = pdf_bytes

            batch_results.append({
                "file": fname,
                "detections": num_det,
                "tumor_types": ", ".join(tumor_types) if tumor_types else "None",
                "confidence": f"{confidence*100:.1f}%",
                "status": "✅ Done",
            })
        except Exception as e:
            batch_results.append({
                "file": fname,
                "detections": "—",
                "tumor_types": "—",
                "confidence": "—",
                "status": f"❌ Error: {e}",
            })

    progress_bar.progress(100, text="Batch analysis complete! 🎉")
    st.markdown("---")
    st.markdown("<p class='section-label'>📊 Batch Results Summary</p>", unsafe_allow_html=True)

    for i, result in enumerate(batch_results):
        with st.expander(f"{result['file']} — {result['detections']} detection(s)", expanded=False):
            if "✅" in result["status"]:
                stem = result["file"].rsplit(".", 1)[0]
                pdf_key = f"{stem}_report.pdf"
                if pdf_key in pdf_files:
                    st.download_button(
                        label=f"⬇️ Download PDF — {result['file']}",
                        data=pdf_files[pdf_key],
                        file_name=pdf_key,
                        mime="application/pdf",
                        key=f"dl_{i}",
                    )
            else:
                st.error(result["status"])

    if pdf_files:
        st.markdown("---")
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for pdf_name, pdf_data in pdf_files.items():
                zf.writestr(pdf_name, pdf_data)
        zip_buffer.seek(0)
        st.download_button(
            label=f"📦 Download All {len(pdf_files)} PDF Reports (ZIP)",
            data=zip_buffer.getvalue(),
            file_name="NeuroPrecision_AI_Batch_Reports.zip",
            mime="application/zip",
        )

# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------

def main() -> None:
    st.markdown(MIDNIGHT_CSS, unsafe_allow_html=True)

    st.markdown(
        """
        <div class='glass-card' style='padding: 2rem 2rem 1.5rem;'>
            <p class='hero-title'>NeuroPrecision AI</p>
            <p class='hero-subtitle'>YOLOv26-seg · Medical MRI Analysis · Real-Time Segmentation</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    api_online = check_api_health()
    if api_online:
        st.success(" MedGemma API (Colab) is online and ready.")

    tab1, tab2, tab3, tab4 = st.tabs(["🏠 Home", "📤 Upload MRI", "🔍 Patient Search", "📊 Reports"])
    model = None
    
    with tab1:
        st.markdown("---")
        st.markdown("<p class='section-label'> Dashboard</p>", unsafe_allow_html=True)
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("AI Analysis", "Active")
        with col2:
            st.metric("MedGemma", "Online" if api_online else "Offline")
        with col3:
            try:
                from database import PatientDB
                db = PatientDB()
                total = db.get_total_count()
                st.metric("Total Scans", total)
            except Exception as e:
                st.metric("Total Scans", "N/A")
                # Log the error for debugging
                print(f"Database error in dashboard: {e}")
        with col4:
            st.metric("Model", "YOLOv26")
    
    with tab2:
        with st.spinner(" Loading YOLO model"):
            try:
                model = load_model(CUSTOM_MODEL_PATH)
            except Exception as e:
                st.error(f" Failed to load model: {e}")
                st.stop()
        
        mode = st.radio("Select upload mode:", options=["Single Image", "Batch Upload"], horizontal=True, label_visibility="collapsed")
        if mode == "Single Image":
            single_mode(model, api_online)
        else:
            batch_mode(model, api_online)
    
    with tab3:
        patient_search.search_patients_page()
    
    with tab4:
        st.markdown("---")
        st.markdown("<p class='section-label'> Patient Reports</p>", unsafe_allow_html=True)
        st.info("Reports page - View patient history and analytics")
        
        try:
            from database import PatientDB
            db = PatientDB()
            total = db.get_total_count()
            st.metric("Total Reports", total)
            
            recent = db.get_all_patients()
            if recent:
                st.markdown("### Recent Reports")
                # Show only first 5 patients
                for patient in recent[:5]:
                    name = patient.get('patient_name', 'Unknown')
                    patient_id = patient.get('patient_id', 'N/A')
                    created_at = patient.get('created_at', 'N/A')
                    mobile = patient.get('patient_mobile', 'N/A')
                    age = patient.get('patient_age', 'N/A')
                    
                    with st.expander(f" {name}"):
                        st.write(f"**ID:** {patient_id}")
                        st.write(f"**Date:** {created_at}")
                        st.write(f"**Mobile:** {mobile}")
                        st.write(f"**Age:** {age}")
            else:
                st.info("No reports found")
        except Exception as e:
            st.error(f"Database error: {e}")

    # --- NATIVE STREAMLIT FLOATING CHATBOT ---
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = [
            {"role": "assistant", "content": "Hi! I'm your MedAssist AI. Ask me anything about brain scans or patient care."}
        ]

    with st.popover("🤖"):
        st.markdown("<h3 style='margin-top: 0; font-size: 1.2rem; color: #fff;'>⚕️ MedAssist AI</h3>", unsafe_allow_html=True)
        chat_container = st.container(height=380)
        
        with chat_container:
            for msg in st.session_state.chat_history:
                with st.chat_message(msg["role"]):
                    st.write(msg["content"])
                    
        def send_message():
            if st.session_state.chat_input:
                prompt = st.session_state.chat_input
                st.session_state.chat_history.append({"role": "user", "content": prompt})
                with chat_container:
                    with st.chat_message("user"):
                        st.write(prompt)
                    
                    with st.chat_message("assistant"):
                        with st.spinner("Thinking..."):
                            try:
                                from chatbot_assistant import call_medgemma_api
                                response = call_medgemma_api(prompt)
                                st.write(response)
                                st.session_state.chat_history.append({"role": "assistant", "content": response})
                            except Exception as e:
                                error_msg = f"Connection failed: {str(e)}"
                                st.write(error_msg)
                                st.session_state.chat_history.append({"role": "assistant", "content": error_msg})
                st.session_state.chat_input = ""
        
        col1, col2 = st.columns([6, 1])
        with col1:
            prompt = st.text_input("Message", label_visibility="collapsed", placeholder="Type your message...", key="chat_input", on_change=send_message)
        with col2:
            submitted = st.button(">", key="chat_send_button")
            if submitted:
                send_message()

    # --- Footer ---
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; padding: 20px; color: #64748b; font-size: 0.85rem;'>
            <p>© 2026 NeuroPrecision AI | Powered by YOLOv26 & MedGemma</p>
            <p style='font-size: 0.75rem; margin-top: 5px;'>
                Medical AI Analysis Platform | For Research & Educational Use Only
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

if __name__ == "__main__":
    main()