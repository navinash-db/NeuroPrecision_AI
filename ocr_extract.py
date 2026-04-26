"""
ocr_extract.py – NeuroPrecision AI
=====================================
Tesseract OCR-based text extraction from uploaded medical reports.
Compatible with Python 3.14+.

Supports:
  - PDF files  → pdfplumber for text-layer PDFs (fast, no OCR needed)
                 pdf2image + Tesseract for scanned/image-based PDFs
  - Image files → JPG / PNG passed directly to Tesseract via pytesseract

The extracted text is returned as a single string for downstream
processing by MedGemma.

Requirements
------------
1. Install Tesseract OCR engine on your system:
   - Download installer from:
     https://github.com/UB-Mannheim/tesseract/wiki
   - Run the installer (default path: C:\\Program Files\\Tesseract-OCR\\)
   - Add Tesseract to your PATH  OR  set TESSERACT_CMD below

2. Install Python packages:
   pip install pytesseract pillow pdfplumber pdf2image

3. Install Poppler (needed by pdf2image for scanned PDFs):
   - Download: https://github.com/oschwartz10612/poppler-windows/releases
   - Extract and add the bin/ folder to your system PATH

Usage
-----
>>> from ocr_extract import extract_text_from_upload
>>> text = extract_text_from_upload(streamlit_uploaded_file)
"""

import io
import pytesseract
from PIL import Image

# ---------------------------------------------------------------------------
# Tesseract executable path
# If tesseract is already in your system PATH, leave this as None.
# If not, set the full path to tesseract.exe here, e.g.:
#   TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
# ---------------------------------------------------------------------------
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _preprocess_image(pil_img: Image.Image) -> Image.Image:
    """Convert image to greyscale for better Tesseract accuracy.

    Parameters
    ----------
    pil_img : PIL.Image.Image
        Input image (any mode).

    Returns
    -------
    PIL.Image.Image
        Greyscale image ready for OCR.
    """
    return pil_img.convert("L")  # L = greyscale


def _ocr_pil_image(pil_img: Image.Image) -> str:
    """Run Tesseract OCR on a single PIL image and return extracted text.

    Parameters
    ----------
    pil_img : PIL.Image.Image
        Image to run OCR on (any size / mode).

    Returns
    -------
    str
        All recognised text, or empty string on failure.
    """
    try:
        # Preprocess: greyscale improves accuracy on medical docs
        processed = _preprocess_image(pil_img)

        # --oem 3 : best available OCR engine (LSTM + legacy)
        # --psm 6 : assume a uniform block of text (good for reports)
        custom_config = r"--oem 3 --psm 6"

        text = pytesseract.image_to_string(processed, config=custom_config)
        return text.strip()

    except pytesseract.TesseractNotFoundError:
        raise EnvironmentError(
            "Tesseract OCR is not found on this system.\n"
            "Please install it from:\n"
            "  https://github.com/UB-Mannheim/tesseract/wiki\n"
            "Then set TESSERACT_CMD in ocr_extract.py to the full path of "
            "tesseract.exe (e.g. C:\\Program Files\\Tesseract-OCR\\tesseract.exe)"
        )
    except Exception:
        return ""


def _extract_from_pdf(file_bytes: bytes) -> str:
    """Extract text from a PDF file.

    Strategy:
    1. pdfplumber  — fast text extraction for digital PDFs (no OCR needed)
    2. pdf2image + Tesseract — for scanned / image-based PDFs

    Parameters
    ----------
    file_bytes : bytes
        Raw bytes of the uploaded PDF file.

    Returns
    -------
    str
        Full extracted text across all pages.
    """
    all_text_parts = []

    # ── Attempt 1: pdfplumber (text-layer PDFs — fastest) ────────────────
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    all_text_parts.append(
                        f"[Page {page_num}]\n{page_text.strip()}"
                    )

        combined = "\n\n".join(all_text_parts)
        # If we got meaningful text (>50 chars), return immediately
        if len(combined.strip()) > 50:
            return combined

    except Exception:
        pass  # Fall through to Tesseract OCR

    # ── Attempt 2: pdf2image + Tesseract (scanned PDFs) ──────────────────
    all_text_parts = []
    try:
        from pdf2image import convert_from_bytes
        # dpi=250 gives good accuracy vs speed balance for medical documents
        pages = convert_from_bytes(file_bytes, dpi=250)
        for page_num, page_img in enumerate(pages, start=1):
            page_text = _ocr_pil_image(page_img)
            if page_text.strip():
                all_text_parts.append(
                    f"[Page {page_num}]\n{page_text.strip()}"
                )

    except ImportError:
        # pdf2image not installed — try PIL direct open as last resort
        try:
            pil_img   = Image.open(io.BytesIO(file_bytes))
            page_text = _ocr_pil_image(pil_img)
            if page_text.strip():
                all_text_parts.append(page_text.strip())
        except Exception:
            return ""

    except Exception:
        return ""

    return "\n\n".join(all_text_parts)


def _extract_from_image(file_bytes: bytes) -> str:
    """OCR a raw image file (JPG / PNG).

    Parameters
    ----------
    file_bytes : bytes
        Raw bytes of the uploaded image file.

    Returns
    -------
    str
        Extracted text, or empty string on failure.
    """
    try:
        pil_img = Image.open(io.BytesIO(file_bytes))
        return _ocr_pil_image(pil_img)
    except Exception:
        return ""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_text_from_upload(uploaded_file) -> str:
    """Extract text from a Streamlit UploadedFile (PDF or image).

    This is the single entry-point called from app.py.

    Parameters
    ----------
    uploaded_file : streamlit.runtime.uploaded_file_manager.UploadedFile
        File object from st.file_uploader().

    Returns
    -------
    str
        All extracted text, or an empty string if extraction fails.
    """
    if hasattr(uploaded_file, "seek") and not (hasattr(uploaded_file, "file") and hasattr(uploaded_file, "filename")):
        # Streamlit
        uploaded_file.seek(0)
        file_bytes = uploaded_file.read()
        filename   = getattr(uploaded_file, "name", "").lower()
    else:
        # FastAPI
        uploaded_file.file.seek(0)
        file_bytes = uploaded_file.file.read()
        filename   = getattr(uploaded_file, "filename", "").lower()

    if filename.endswith(".pdf"):
        return _extract_from_pdf(file_bytes)
    elif filename.endswith((".jpg", ".jpeg", ".png")):
        return _extract_from_image(file_bytes)
    else:
        # Unknown type — attempt image OCR as best-effort fallback
        return _extract_from_image(file_bytes)