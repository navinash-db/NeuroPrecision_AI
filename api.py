import os
import uuid
import base64
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from PIL import Image
import io
import sqlite3
import json
import requests
from core import run_inference, extract_metrics, load_model
from pdf_report import generate_pdf_report
from utils import pil_to_cv2
from dotenv import load_dotenv
load_dotenv()
from database import PatientDB
from pdf_report import generate_pdf_report, generate_batch_pdf_report
from ocr_extract import extract_text_from_upload

import base64
import json
import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend

# --- SECURITY CONFIGURATION ---
# In a production environment, this should be an environment variable
SECURITY_SECRET_KEY = os.getenv("SECURITY_KEY", "NEURO_PRECISION_SEC_KEY_2026_PRI").encode() # 32 bytes for AES-256

def encrypt_payload(data: dict) -> dict:
    """Encrypts a dictionary payload into an AES-256 encrypted string."""
    try:
        json_data = json.dumps(data).encode('utf-8')
        
        # Padding
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(json_data) + padder.finalize()
        
        # IV (Initialization Vector)
        iv = os.urandom(16)
        
        # AES-256-CBC
        cipher = Cipher(algorithms.AES(SECURITY_SECRET_KEY), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()
        
        # Combine IV + Ciphertext and base64 encode
        combined = iv + ciphertext
        encrypted_string = base64.b64encode(combined).decode('utf-8')
        
        return {"locked": True, "payload": encrypted_string}
    except Exception as e:
        print(f"Encryption error: {e}")
        return data # Fallback to raw data if encryption fails

def calculate_age(dob_str):
    if not dob_str: return 0
    try:
        birth_date = datetime.strptime(dob_str, "%Y-%m-%d")
        today = datetime.now()
        return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
    except:
        return 0

app = FastAPI(title="NeuroPrecision AI Backend")

# Enable CORS for React frontend (Vite default is 5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://fonts.googleapis.com; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data: blob: http://localhost:8000; "
        "connect-src 'self' http://localhost:8000 https://postrectal-azariah-unexploitative.ngrok-free.dev; "
        "frame-ancestors 'none';"
    )
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response

UPLOAD_DIR = "uploads"
REPORTS_DIR = "reports"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

# Mount static directories to serve images and PDFs
app.mount("/api/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/api/reports", StaticFiles(directory=REPORTS_DIR), name="reports")

COLAB_API_URL = os.getenv("COLAB_API_URL", "http://localhost:8000")
CUSTOM_MODEL_PATH = os.getenv("CUSTOM_MODEL_PATH", "best.pt")
yolo_model = None

@app.on_event("startup")
async def startup_event():
    global yolo_model
    print("Loading YOLO model...")
    try:
        yolo_model = load_model(CUSTOM_MODEL_PATH)
        print("Model loaded successfully.")
    except Exception as e:
        print(f"Error loading model: {e}")

@app.get("/api/health")
async def root():
    medgemma_status = False
    try:
        # Check MedGemma via its specific health probe
        res = requests.get(f"{COLAB_API_URL}/health", timeout=2.0)
        # If ngrok is running but the script isn't, it usually returns 502/503 or 404
        # We only consider it ONLINE if it returns a 200 with the 'ok' status
        if res.status_code == 200:
            data = res.json()
            medgemma_status = (data.get("status") == "ok")
        else:
            medgemma_status = False
    except:
        medgemma_status = False

    return {
        "status": "Backend is running",
        "yolo_loaded": yolo_model is not None,
        "unet_loaded": True, # Hardcoded as True since it's an internal algorithm script call
        "medgemma_loaded": medgemma_status
    }

@app.get("/api/patients")
async def get_patients():
    try:
        db = PatientDB()
        patients = db.get_all_patients()
        return encrypt_payload({"success": True, "patients": patients})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/patients/{patient_id}")
async def get_patient_history(patient_id: str):
    try:
        db = PatientDB()
        history = db.get_scan_history_by_patient_id(patient_id)
        return encrypt_payload({"success": True, "history": history})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def fetch_medgemma_summary(metrics: dict, mode: str = "short", pil_img: Image.Image = None) -> str:
    try:
        # 1. Use /analyze (Image-to-Text) for Long Professional PDF Reports
        if mode == "long" and pil_img:
            # Convert PIL to Base64
            buffered = io.BytesIO()
            pil_img.save(buffered, format="PNG")
            img_b64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
            
            response = requests.post(
                f"{COLAB_API_URL}/analyze",
                json={
                    "image": img_b64,
                    "metrics": metrics
                },
                timeout=120 # Long reports on Kaggle/Colab T4 can take up to 90 seconds
            )
            if response.status_code == 200:
                return response.json().get('summary', '')
            else:
                return ""

        # 2. Use /history (Text-only) for Concise UI Dashboard summaries
        else:
            conf = metrics.get('confidence', 0.0)
            num_det = metrics.get('num_detections', 0)
            area = metrics.get('area', 0)
            types = ", ".join(metrics.get('tumor_types', []))
            med_hist = metrics.get('medical_history', '')
            
            prompt = (
                f"NeuroPrecision Analysis: Found {num_det} regions ({types}) with {conf*100:.1f}% confidence. "
                f"Total area: {area} px. "
            )
            if med_hist:
                prompt += f"Patient's clinical history snippet: '{med_hist[:300]}...'\n"
                
            prompt += "Please provide a very brief, patient-friendly summary. Maximum 2 sentences. Be simple and concise."
            
            response = requests.post(
                f"{COLAB_API_URL}/history",
                json={"prompt": prompt},
                timeout=30 # Increased for 100-word generation
            )
            if response.status_code == 200:
                return response.json().get('summary', '')
            
    except Exception as e:
        print(f"Medgemma summary generation failed: {e}")
        return ""
    return ""

@app.post("/api/analyze")
async def analyze_mri(
    file: UploadFile = File(...),
    medical_report: UploadFile = File(None),
    patient_name: str = Form(None),
    dob: str = Form(None),
    mobile: str = Form(None),
    parent_name: str = Form(None)
):
    try:
        # Safeguard: Clean up string inputs
        if patient_name: patient_name = patient_name.strip()
        if dob: dob = dob.strip()
        if mobile: mobile = mobile.strip()
        if parent_name: parent_name = parent_name.strip()
        
        content = await file.read()
        try:
            pil_image = Image.open(io.BytesIO(content)).convert("RGB")
        except UnidentifiedImageError:
            raise HTTPException(status_code=400, detail="Invalid or corrupt image file provided.")
            
        image_array = pil_to_cv2(pil_image)
        
        # Run inference
        results = run_inference(yolo_model, image_array, conf=0.10)
        
        # Exact Medical Report OCR
        medical_history_text = ""
        ocr_filename = ""
        if medical_report:
            try:
                ocr_filename = getattr(medical_report, "filename", getattr(medical_report, "name", "report.pdf"))
                medical_history_text = extract_text_from_upload(medical_report)
            except Exception as e:
                print(f"OCR Extraction Failed: {e}")
        
        # Extract metrics and images
        detection_img, mask_img, unet_img, unet_mask_img, combined_img, metrics = extract_metrics(results, image_array)
        
        # Save images to uploads folder and return URLs
        req_id = str(uuid.uuid4())[:8]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_name = f"{timestamp}_{req_id}"
        
        # Patient Handling
        patient_id = None
        patient_age = 0
        if patient_name and mobile:
            patient_age = calculate_age(dob)
            patient_id = f"NP-{timestamp[:8]}-{patient_name[:3].upper()}"
            
            db = PatientDB()
            # Create a new ID or use the same one if they exist
            db.insert_patient({
                'patient_id': patient_id,
                'patient_name': patient_name,
                'patient_age': patient_age,
                'patient_mobile': mobile,
                'parent_name': parent_name or ""
            })
            
        saved_urls = {}
        def save_and_get_url(img, suffix):
            if img:
                filename = f"{base_name}_{suffix}.png"
                path = os.path.join(UPLOAD_DIR, filename)
                img.save(path)
                return f"/api/uploads/{filename}"
            return None

        saved_urls["original"] = save_and_get_url(pil_image, "orig")
        saved_urls["detection"] = save_and_get_url(detection_img, "det")
        saved_urls["mask"] = save_and_get_url(mask_img, "mask")
        saved_urls["unet"] = save_and_get_url(unet_img, "unet")
        saved_urls["unet_mask"] = save_and_get_url(unet_mask_img, "unetmask")
        saved_urls["combined"] = save_and_get_url(combined_img, "combined")
        
        # Generate Medgemma Summary
        metrics["medical_history"] = medical_history_text
        ai_summary_short = fetch_medgemma_summary(metrics, mode="short", pil_img=pil_image)
        ai_summary_long = fetch_medgemma_summary(metrics, mode="long", pil_img=pil_image)

        # Generate PDF Report
        pdf_url = None
        scan_id = f"SCAN-{base_name}"
        if patient_name:
            pdf_bytes = generate_pdf_report(
                metrics=metrics,
                pil_image=pil_image,
                detection_image=detection_img,
                unet_mask_image=unet_mask_img,
                unet_colored_image=unet_img,
                combined_image=combined_img,
                ai_summary=ai_summary_long,
                patient_name=patient_name,
                patient_age=patient_age,
                parent_name=parent_name or "",
                patient_id=patient_id,
                medical_history_summary=medical_history_text
            )
            pdf_filename = f"{patient_id}_{req_id}_report.pdf"
            pdf_path = os.path.join(REPORTS_DIR, pdf_filename)
            with open(pdf_path, "wb") as f:
                f.write(pdf_bytes)
            pdf_url = f"/api/reports/{pdf_filename}"
            
            # Save Scan to DB
            db.insert_scan_record(patient_id, {
                "scan_id": scan_id,
                "pdf_filename": pdf_filename,
                "pdf_filepath": os.path.abspath(pdf_path),
                "num_detections": metrics.get("num_detections", 0),
                "tumor_types": ", ".join(metrics.get("tumor_types", [])),
                "confidence": metrics.get("confidence", 0.0),
                "area_px": metrics.get("area", 0),
                "perimeter_px": metrics.get("perimeter", 0.0),
                "circularity": metrics.get("circularity", 0.0),
                "ai_tumor_summary": ai_summary_long,
                "medical_history_summary": medical_history_text,
                "ocr_report_files": ocr_filename
            })
            
        return encrypt_payload({
            "success": True,
            "metrics": metrics,
            "images": saved_urls,
            "patient_id": patient_id,
            "pdf_url": pdf_url,
            "ai_tumor_summary": ai_summary_short
        })
        
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/batch_analyze")
async def batch_analyze(
    files: List[UploadFile] = File(...),
    medical_report: UploadFile = File(None),
    patient_name: str = Form(None),
    dob: str = Form(None),
    mobile: str = Form(None),
    parent_name: str = Form(None)
):
    try:
        # Safeguard: Clean up string inputs
        if patient_name: patient_name = patient_name.strip()
        if dob: dob = dob.strip()
        if mobile: mobile = mobile.strip()
        if parent_name: parent_name = parent_name.strip()
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        req_id = str(uuid.uuid4())[:8]
        
        # Patient Handling
        patient_id = None
        patient_age = 0
        db = None
        if patient_name and mobile:
            patient_age = calculate_age(dob)
            patient_id = f"NP-{timestamp[:8]}-{patient_name[:3].upper()}"
            db = PatientDB()
            db.insert_patient({
                'patient_id': patient_id,
                'patient_name': patient_name,
                'patient_age': patient_age,
                'patient_mobile': mobile,
                'parent_name': parent_name or ""
            })
            
        batch_results = []
        batch_data_for_pdf = []
        
        medical_history_text = ""
        ocr_filename = ""
        if medical_report:
            try:
                ocr_filename = getattr(medical_report, "filename", getattr(medical_report, "name", "batch_report.pdf"))
                medical_history_text = extract_text_from_upload(medical_report)
            except Exception as e:
                print(f"Batch OCR Extraction Failed: {e}")
        
        for idx, file in enumerate(files):
            try:
                content = await file.read()
                try:
                    pil_image = Image.open(io.BytesIO(content)).convert("RGB")
                except UnidentifiedImageError:
                    batch_results.append({
                        "filename": file.filename,
                        "status": "error",
                        "error": "Invalid or corrupt image file.",
                        "metrics": None,
                        "scan_id": None
                    })
                    continue
                    
                image_array = pil_to_cv2(pil_image)
            except Exception as fe:
                batch_results.append({
                    "filename": file.filename,
                    "status": "error",
                    "error": str(fe),
                    "metrics": None,
                    "scan_id": None
                })
                continue
            
            # Run inference
            results = run_inference(yolo_model, image_array, conf=0.10)
            
            # Extract metrics and images
            detection_img, mask_img, unet_img, unet_mask_img, combined_img, metrics = extract_metrics(results, image_array)
            
            base_name = f"{timestamp}_{req_id}_{idx}"
            
            saved_urls = {}
            def save_and_get_url(img, suffix):
                if img:
                    filename = f"{base_name}_{suffix}.png"
                    path = os.path.join(UPLOAD_DIR, filename)
                    img.save(path)
                    return f"/api/uploads/{filename}"
                return None

            saved_urls["original"] = save_and_get_url(pil_image, "orig")
            saved_urls["detection"] = save_and_get_url(detection_img, "det")
            saved_urls["mask"] = save_and_get_url(mask_img, "mask")
            saved_urls["unet"] = save_and_get_url(unet_img, "unet")
            saved_urls["unet_mask"] = save_and_get_url(unet_mask_img, "unetmask")
            saved_urls["combined"] = save_and_get_url(combined_img, "combined")
            
            batch_data_for_pdf.append({
                "metrics": metrics,
                "pil_image": pil_image,
                "detection_image": detection_img,
                "unet_mask_image": unet_mask_img,
                "unet_colored_image": unet_img,
                "combined_image": combined_img,
                "filename": file.filename
            })
            
            # Generate an Individual PDF for this specific scan (No AI summary for speed in batch)
            indiv_pdf_url = None
            if patient_name:
                try:
                    indiv_pdf_bytes = generate_pdf_report(
                        metrics=metrics,
                        pil_image=pil_image,
                        detection_image=detection_img,
                        unet_mask_image=unet_mask_img,
                        unet_colored_image=unet_img,
                        combined_image=combined_img,
                        ai_summary="AI Clinical Interpretation reserved for Master Batch Report.",
                        patient_name=patient_name,
                        patient_age=patient_age,
                        parent_name=parent_name or "",
                        patient_id=patient_id,
                        medical_history_summary=medical_history_text
                    )
                    indiv_filename = f"{patient_id}_{req_id}_{idx}_indiv.pdf"
                    indiv_path = os.path.join(REPORTS_DIR, indiv_filename)
                    with open(indiv_path, "wb") as f:
                        f.write(indiv_pdf_bytes)
                    indiv_pdf_url = f"/api/reports/{indiv_filename}"
                except Exception as pe:
                    print(f"Individual PDF generation failed: {pe}")

            # Temporary dict to send back, we'll append master pdf_url later
            batch_results.append({
                "filename": file.filename,
                "metrics": metrics,
                "images": saved_urls,
                "scan_id": f"SCAN-{base_name}",
                "pdf_url": indiv_pdf_url
            })
            
        pdf_url = None
        
        # Determine highest confidence for Medgemma Summary
        highest_conf = -1.0
        critical_metrics = None
        critical_pil_image = None
        for res in batch_data_for_pdf:
            c = res["metrics"].get("confidence", 0.0)
            if c > highest_conf and res["metrics"].get("num_detections", 0) > 0:
                highest_conf = c
                critical_metrics = res["metrics"]
                critical_pil_image = res["pil_image"]
                
        # If no detections found anywhere, fallback to first valid scan
        if not critical_metrics and len(batch_data_for_pdf) > 0:
            critical_metrics = batch_data_for_pdf[0]["metrics"]
            critical_pil_image = batch_data_for_pdf[0]["pil_image"]
            
        master_ai_summary_long = ""
        master_ai_summary_short = ""
        if critical_metrics:
            critical_metrics["medical_history"] = medical_history_text
            master_ai_summary_long = fetch_medgemma_summary(critical_metrics, mode="long", pil_img=critical_pil_image)
            master_ai_summary_short = fetch_medgemma_summary(critical_metrics, mode="short")
        
        # Generate batch PDF if patient is provided
        if patient_name and db:
            pdf_bytes = generate_batch_pdf_report(
                batch_data=batch_data_for_pdf,
                ai_summary=master_ai_summary_long,
                patient_name=patient_name,
                patient_age=patient_age,
                parent_name=parent_name or "",
                patient_id=patient_id,
                medical_history_summary=medical_history_text
            )
            pdf_filename = f"{patient_id}_{req_id}_batch_report.pdf"
            pdf_path = os.path.join(REPORTS_DIR, pdf_filename)
            with open(pdf_path, "wb") as f:
                f.write(pdf_bytes)
            pdf_url = f"/api/reports/{pdf_filename}"
            
            # Save Scan records to DB tying them all to the same pdf_filename
            for res in batch_results:
                if res.get("status") == "error":
                    continue
                # Save Scan records to DB tying them to their INDIVIDUAL reports
                m = res["metrics"]
                db.insert_scan_record(patient_id, {
                    "scan_id": res["scan_id"],
                    "pdf_filename": os.path.basename(res["pdf_url"]) if res.get("pdf_url") else pdf_filename,
                    "pdf_filepath": os.path.abspath(os.path.join(REPORTS_DIR, os.path.basename(res["pdf_url"]))) if res.get("pdf_url") else os.path.abspath(pdf_path),
                    "num_detections": m.get("num_detections", 0),
                    "tumor_types": ", ".join(m.get("tumor_types", [])),
                    "confidence": m.get("confidence", 0.0),
                    "area_px": m.get("area", 0),
                    "perimeter_px": m.get("perimeter", 0.0),
                    "circularity": m.get("circularity", 0.0),
                    "ai_tumor_summary": master_ai_summary_long,
                    "medical_history_summary": medical_history_text,
                    "ocr_report_files": ocr_filename
                })
                res["ai_tumor_summary"] = master_ai_summary_short
                
        # For array response if no patient name is given
        if not patient_name:
            for res in batch_results:
                res["ai_tumor_summary"] = master_ai_summary_short
                
        return encrypt_payload({
            "success": True,
            "patient_id": patient_id,
            "pdf_url": pdf_url,
            "results": batch_results
        })
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class ChatRequest(BaseModel):
    message: str

@app.post("/api/chat")
async def chat_with_medgemma(req: ChatRequest):
    """
    🤖 DEDICATED CHATBOT ENDPOINT - Uses /chatbot for SHORT, SIMPLE answers
    This endpoint now routes to the NEW /chatbot endpoint in Colab which is 
    specifically designed to give 2-3 sentence responses in simple language.
    """
    try:
        response = requests.post(
            f"{COLAB_API_URL}/chatbot",  # 👈 NEW ENDPOINT - Simple chatbot responses!
            json={"message": req.message},
            timeout=30
        )
        if response.status_code == 200:
            summary = response.json().get('response', '')
            return {"response": summary}
        else:
            return {"response": "I'm having trouble connecting to my AI brain. Please try again! 🔌"}
            
    except Exception as e:
        print(f"Chatbot failed: {e}")
        return {"response": "Oops! My AI brain is taking a coffee break ☕ Please try again in a moment."}

@app.get("/api/stats")
async def get_dashboard_stats():
    try:
        db = PatientDB()
        with db._connect() as conn:
            total_patients = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
            total_scans = conn.execute("SELECT COUNT(*) FROM scan_history").fetchone()[0]
            # Sum up total tumors found across all scans
            cur_tumors = conn.execute("SELECT SUM(num_detections) FROM scan_history").fetchone()[0]
            total_tumors = cur_tumors if cur_tumors else 0
            
            # Fetch recent scan history
            recent_rows = conn.execute("SELECT scan_date, num_detections, patient_id, scan_id FROM scan_history ORDER BY scan_date DESC LIMIT 10").fetchall()
            
            recent_scans = []
            for row in recent_rows:
                recent_scans.append({
                    "date": row["scan_date"],
                    "tumors": row["num_detections"],
                    "patient_id": row["patient_id"],
                    "scan_id": row["scan_id"]
                })
                
        return encrypt_payload({
            "stats": {
                "total_patients": total_patients,
                "total_scans": total_scans,
                "total_tumors": total_tumors,
                "recent_scans": recent_scans
            }
        })
    except Exception as e:
        print(f"Failed to fetch stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))