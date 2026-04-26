"""
medgemma_api.py
Run this in a separate terminal: python medgemma_api.py
Keeps MedGemma loaded and ready for Streamlit to call.

Endpoints
---------
POST /analyze  — tumor MRI analysis (image + YOLO metrics → clinical summary)
POST /history  — past medical report summarisation (OCR text → structured history)
GET  /health   — liveness probe
"""

import torch
import base64
import io
import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from PIL import Image
from transformers import pipeline as hf_pipeline
from huggingface_hub import login
from dotenv import load_dotenv

load_dotenv()

# ── Load MedGemma once at startup ──────────────────────────────────────
# Get HuggingFace token from environment variable
hf_token = os.getenv("HUGGINGFACE_TOKEN", "")
if hf_token:
    login(token=hf_token)
else:
    print("Warning: HUGGINGFACE_TOKEN not found in environment variables. Some features may not work.")

print("Loading MedGemma on GPU... ⏳")
pipe = hf_pipeline(
    "image-text-to-text",
    model="google/medgemma-4b-it",
    torch_dtype=torch.bfloat16,
    device="cuda",
)
print("MedGemma ready! 🔥")

# ── Flask app ───────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)


# ---------------------------------------------------------------------------
# /analyze  — Tumor MRI analysis (existing endpoint, unchanged)
# ---------------------------------------------------------------------------
@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        data      = request.json
        img_b64   = data["image"]
        metrics   = data.get("metrics", {})

        # Decode image
        pil_image = Image.open(
            io.BytesIO(base64.b64decode(img_b64))
        ).convert("RGB")

        num_det = metrics.get("num_detections", 0)
        conf    = metrics.get("confidence", 0.0)
        circ    = metrics.get("circularity", 0.0)
        area    = metrics.get("area", 0)

        shape = (
            "regular" if circ >= 0.75
            else "moderately irregular" if circ >= 0.45
            else "highly irregular"
        )

        prompt = (
            f"You are a radiologist assistant. A YOLO model analysed this MRI "
            f"scan and found {num_det} tumor region(s) with {conf*100:.1f}% "
            f"confidence, area of {area:,} pixels, and a circularity index of "
            f"{circ:.4f} ({shape} boundary). Write a brief 3-4 sentence clinical "
            f"summary for a radiology report. Be concise and professional."
        )

        messages = [{
            "role": "user",
            "content": [
                {"type": "image", "image": pil_image},
                {"type": "text",  "text": prompt},
            ],
        }]

        result  = pipe(text=messages, max_new_tokens=256)
        summary = result[0]["generated_text"][-1]["content"].strip()
        return jsonify({"summary": summary})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ---------------------------------------------------------------------------
# /history  — Past medical report summarisation (NEW endpoint)
# ---------------------------------------------------------------------------
@app.route("/history", methods=["POST"])
def history():
    """
    Accepts a structured prompt containing OCR-extracted text from past
    medical reports and returns a structured Past Medical History summary.

    Request JSON
    ------------
    {
        "prompt": "<full structured prompt built in app.py>"
    }

    Response JSON
    -------------
    {
        "summary": "<structured medical history text>"
    }
    """
    try:
        data   = request.json
        prompt = data.get("prompt", "").strip()

        if not prompt:
            return jsonify({"error": "No prompt provided."}), 400

        # Text-only message — no image needed for history summarisation
        messages = [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
            ],
        }]

        result  = pipe(text=messages, max_new_tokens=512)
        summary = result[0]["generated_text"][-1]["content"].strip()
        return jsonify({"summary": summary})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ---------------------------------------------------------------------------
# /health  — Liveness probe
# ---------------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="localhost", port=5000, debug=False)