"""
core.py - NeuroPrecision AI
============================
AI inference engine using Ultralytics YOLOv26 (detection or segmentation) with UNET integration.

Works with both detection models (no masks) and segmentation models (with masks).
When no masks are present, area and perimeter are computed from the bounding box.
If tumors are detected, UNET model is automatically called for precise segmentation and coloring.

Typical usage
-------------
>>> model = load_model("best.pt")
>>> results = run_inference(model, image_array)
>>> detection_img, mask_img, unet_img, metrics = extract_metrics(results, image_array)
"""

import math
import numpy as np
import cv2
from ultralytics import YOLO
from PIL import Image
from utils import cv2_to_pil
from unet_model import process_with_unet_if_needed


# ---------------------------------------------------------------------------
# Model loading
# ---------------------------------------------------------------------------

def load_model(model_name: str = "yolo26n-seg.pt") -> YOLO:
    """Load and cache a YOLO model.

    Parameters
    ----------
    model_name : str
        Full path or filename of the YOLO weights file.

    Returns
    -------
    ultralytics.YOLO
        Loaded model ready for inference.

    Raises
    ------
    FileNotFoundError
        If the weights file does not exist at the given path.
    """
    import os
    if not os.path.exists(model_name):
        raise FileNotFoundError(
            f"Model weights not found at: {model_name}\n"
            "Please check CUSTOM_MODEL_PATH in app.py."
        )
    return YOLO(model_name)


# ---------------------------------------------------------------------------
# Inference
# ---------------------------------------------------------------------------

def run_inference(model: YOLO, image_array: np.ndarray, conf: float = 0.10):
    """Run YOLO inference on a single image.

    Parameters
    ----------
    model : ultralytics.YOLO
        Loaded YOLO model.
    image_array : np.ndarray
        Input image as BGR numpy array (HxWx3, uint8).
    conf : float
        Minimum confidence threshold (default 0.10).

    Returns
    -------
    ultralytics.engine.results.Results
        Raw results containing boxes, masks, class IDs, confidences.
    """
    results = model.predict(
        source=image_array,
        conf=conf,
        verbose=False,
        retina_masks=True,
    )
    return results[0]


# ---------------------------------------------------------------------------
# Internal: metrics from bounding box (fallback when no mask available)
# ---------------------------------------------------------------------------

def _metrics_from_box(box_xyxy: list) -> tuple[int, float, float]:
    """Compute area, perimeter and circularity from a bounding box.

    Uses the bounding box rectangle as an approximation when the model
    does not produce segmentation masks.

    Parameters
    ----------
    box_xyxy : list
        Bounding box coordinates [x1, y1, x2, y2].

    Returns
    -------
    tuple[int, float, float]
        (area_px, perimeter_px, circularity)
    """
    x1, y1, x2, y2 = box_xyxy
    w = max(float(x2 - x1), 0.0)
    h = max(float(y2 - y1), 0.0)

    area      = int(w * h)
    perimeter = 2.0 * (w + h)

    # Circularity of the bounding box rectangle
    circularity = (
        min((4 * math.pi * area) / (perimeter ** 2), 1.0)
        if perimeter > 0 else 0.0
    )
    return area, round(perimeter, 2), round(circularity, 4)


# ---------------------------------------------------------------------------
# Metric extraction
# ---------------------------------------------------------------------------

def extract_metrics(
    results,
    original_image: np.ndarray,
) -> tuple[Image.Image, Image.Image, Image.Image, Image.Image, Image.Image, dict]:
    """Extract quantitative metrics and annotated images from YOLO results.

    Works for both detection-only models (no masks) and segmentation models.
    When no masks are available, area/perimeter/circularity are derived from
    the bounding box coordinates instead.
    If tumors are detected, UNET model is automatically called for precise segmentation.

    Parameters
    ----------
    results : ultralytics.engine.results.Results
        Raw inference results for a single image.
    original_image : np.ndarray
        Unmodified input image in BGR channel order.

    Returns
    -------
    tuple[PIL.Image.Image, PIL.Image.Image, PIL.Image.Image, PIL.Image.Image, PIL.Image.Image, dict]
        (detection_img, mask_img, unet_img, unet_mask_img, combined_img, metrics)

        detection_img  - bounding boxes + labels drawn on image (sent to MedGemma)
        mask_img       - teal mask overlay if masks available, else original image
        unet_img       - UNET colored segmentation result (None if no tumors)
        unet_mask_img  - UNET black and white mask (None if no tumors)
        combined_img   - Combined YOLO+UNET overlay (None if no tumors)
        metrics        - dict with area, perimeter, circularity, confidence,
                         num_detections, tumor_types, all_confidences, unet_info
    """
    h, w = original_image.shape[:2]

    # Detection image via Ultralytics built-in renderer
    det_bgr       = results.plot(masks=False, labels=True, boxes=True)
    detection_img = cv2_to_pil(det_bgr)

    # Default metrics
    metrics = {
        "area":            0,
        "perimeter":       0.0,
        "circularity":     0.0,
        "confidence":      0.0,
        "num_detections":  0,
        "tumor_types":     [],
        "all_confidences": [],
        "unet_info":       {},
    }

    # No detections at all
    if results.boxes is None or len(results.boxes) == 0:
        mask_img = cv2_to_pil(original_image.copy())
        unet_img = None
        return detection_img, mask_img, unet_img, None, None, metrics

    # Per-detection info
    num_det     = len(results.boxes)
    confidences = results.boxes.conf.cpu().numpy()
    class_ids   = results.boxes.cls.cpu().numpy().astype(int)
    best_idx    = int(np.argmax(confidences))

    # Resolve class names
    names = {}
    if hasattr(results, "names") and results.names:
        names = results.names

    tumor_types = [names.get(cid, str(cid)).upper() for cid in class_ids]

    # ── Try segmentation mask first ──────────────────────────────────────
    if results.masks is not None and len(results.masks) > 0:
        mask_data   = results.masks.data[best_idx].cpu().numpy()
        binary_mask = (mask_data > 0.5).astype(np.uint8)

        binary_mask_resized = cv2.resize(
            binary_mask, (w, h), interpolation=cv2.INTER_NEAREST
        )

        # Teal overlay
        overlay = original_image.copy()
        overlay[binary_mask_resized == 1] = (200, 200, 0)
        mask_blend = cv2.addWeighted(original_image, 0.55, overlay, 0.45, 0)

        contours, _ = cv2.findContours(
            binary_mask_resized, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        cv2.drawContours(mask_blend, contours, -1, (0, 255, 180), 2)
        mask_img = cv2_to_pil(mask_blend)

        area      = int(np.sum(binary_mask_resized))
        perimeter = 0.0
        if contours:
            largest   = max(contours, key=cv2.contourArea)
            perimeter = float(cv2.arcLength(largest, closed=True))

        circularity = (
            min((4 * math.pi * area) / (perimeter ** 2), 1.0)
            if perimeter > 0 else 0.0
        )

        metrics.update({
            "area":            area,
            "perimeter":       round(perimeter, 2),
            "circularity":     round(circularity, 4),
            "confidence":      round(float(confidences[best_idx]), 4),
            "num_detections":  num_det,
            "tumor_types":     tumor_types,
            "all_confidences": [round(float(c), 4) for c in confidences],
        })

        # Process with UNET if tumors detected
        unet_result = process_with_unet_if_needed(original_image, results)
        if unet_result and unet_result.get('unet_used', False):
            unet_img = cv2_to_pil(unet_result['colored_result'])
            unet_mask_img = cv2_to_pil(unet_result['mask_image'])
            
            # Create combined YOLO+UNET image
            from unet_model import create_combined_yolo_unet_image
            # Get the UNET mask for combination
            unet_mask = (unet_result['mask_image'][:, :, 0] > 0).astype(np.uint8)
            combined_bgr = create_combined_yolo_unet_image(original_image, det_bgr, unet_mask)
            combined_img = cv2_to_pil(combined_bgr)
            
            metrics["unet_info"] = {
                "unet_used": True,
                "tumor_area_pixels": unet_result.get('tumor_area_pixels', 0),
                "tumor_percentage": unet_result.get('tumor_percentage', 0.0)
            }
        else:
            unet_img = None
            unet_mask_img = None
            combined_img = None
            metrics["unet_info"] = {"unet_used": False}

    else:
        # ── Fallback: compute metrics from bounding box ──────────────────
        # Detection-only model — no masks available
        best_box  = results.boxes.xyxy[best_idx].cpu().numpy().tolist()
        area, perimeter, circularity = _metrics_from_box(best_box)

        # Draw a teal filled rect as a visual stand-in for the mask
        x1, y1, x2, y2 = [int(v) for v in best_box]
        overlay    = original_image.copy()
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (200, 200, 0), -1)
        mask_blend = cv2.addWeighted(original_image, 0.55, overlay, 0.45, 0)
        cv2.rectangle(mask_blend, (x1, y1), (x2, y2), (0, 255, 180), 2)
        mask_img   = cv2_to_pil(mask_blend)

        metrics.update({
            "area":            area,
            "perimeter":       perimeter,
            "circularity":     circularity,
            "confidence":      round(float(confidences[best_idx]), 4),
            "num_detections":  num_det,
            "tumor_types":     tumor_types,
            "all_confidences": [round(float(c), 4) for c in confidences],
        })

        # Process with UNET if tumors detected
        unet_result = process_with_unet_if_needed(original_image, results)
        if unet_result and unet_result.get('unet_used', False):
            unet_img = cv2_to_pil(unet_result['colored_result'])
            unet_mask_img = cv2_to_pil(unet_result['mask_image'])
            
            # Create combined YOLO+UNET image
            from unet_model import create_combined_yolo_unet_image
            # Get the UNET mask for combination
            unet_mask = (unet_result['mask_image'][:, :, 0] > 0).astype(np.uint8)
            combined_bgr = create_combined_yolo_unet_image(original_image, det_bgr, unet_mask)
            combined_img = cv2_to_pil(combined_bgr)
            
            metrics["unet_info"] = {
                "unet_used": True,
                "tumor_area_pixels": unet_result.get('tumor_area_pixels', 0),
                "tumor_percentage": unet_result.get('tumor_percentage', 0.0)
            }
        else:
            unet_img = None
            unet_mask_img = None
            combined_img = None
            metrics["unet_info"] = {"unet_used": False}

    # Initialize None values for cases without UNET
    if 'unet_mask_img' not in locals():
        unet_mask_img = None
    if 'combined_img' not in locals():
        combined_img = None
        
    return detection_img, mask_img, unet_img, unet_mask_img, combined_img, metrics


# ---------------------------------------------------------------------------
# Debug helper
# ---------------------------------------------------------------------------
# Removed Streamlit show_debug_panel