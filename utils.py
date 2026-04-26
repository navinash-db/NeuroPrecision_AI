"""
utils.py – NeuroPrecision AI
============================
Shared helper utilities for image conversion and metric formatting.

All functions are stateless and can be safely imported from any module.
"""

import numpy as np
from PIL import Image


def pil_to_cv2(pil_image: Image.Image) -> np.ndarray:
    """Convert a PIL Image to an OpenCV-compatible BGR numpy array.

    Parameters
    ----------
    pil_image : PIL.Image.Image
        The source PIL image (RGB or RGBA).

    Returns
    -------
    np.ndarray
        A numpy array in BGR channel order (HxWx3, uint8) compatible with
        OpenCV functions.
    """
    rgb_array = np.array(pil_image.convert("RGB"))
    # PIL is RGB, OpenCV expects BGR – flip the last channel axis
    bgr_array = rgb_array[:, :, ::-1].copy()
    return bgr_array


def cv2_to_pil(cv2_image: np.ndarray) -> Image.Image:
    """Convert an OpenCV BGR numpy array to a PIL Image.

    Parameters
    ----------
    cv2_image : np.ndarray
        Source image in BGR channel order (HxWx3, uint8).

    Returns
    -------
    PIL.Image.Image
        Resulting PIL Image in RGB mode, ready for ``st.image()`` display.
    """
    rgb_array = cv2_image[:, :, ::-1]
    return Image.fromarray(rgb_array)


def format_metric(value: float, decimals: int = 4) -> str:
    """Round and format a floating-point metric value for display.

    Parameters
    ----------
    value : float
        The raw metric value to format.
    decimals : int, optional
        Number of decimal places to round to (default: 4).

    Returns
    -------
    str
        A string representation rounded to the specified decimal places.
        Returns ``"N/A"`` if ``value`` is None or NaN.
    """
    if value is None:
        return "N/A"
    try:
        if np.isnan(float(value)):
            return "N/A"
        return f"{round(float(value), decimals)}"
    except (TypeError, ValueError):
        return "N/A"


def circularity_interpretation(circularity: float) -> tuple[str, str]:
    """Return a qualitative label and colour for a given circularity score.

    Circularity is defined as ``4π × Area / Perimeter²``.  A perfect circle
    scores 1.0.  Lower values indicate irregular (potentially malignant)
    boundaries.

    Parameters
    ----------
    circularity : float
        Computed circularity value in the range [0, 1].

    Returns
    -------
    tuple[str, str]
        A ``(label, hex_colour)`` pair:
        - ``"Regular"`` / ``#00c896``  – circularity ≥ 0.75
        - ``"Moderate"`` / ``#f59e0b``  – circularity ≥ 0.45
        - ``"Irregular"`` / ``#ef4444``  – circularity < 0.45
    """
    if circularity >= 0.75:
        return "Regular", "#00c896"
    elif circularity >= 0.45:
        return "Moderate", "#f59e0b"
    else:
        return "Irregular", "#ef4444"
