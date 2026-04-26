"""
unet_model.py - UNET Segmentation Integration
==============================================
Precision tumor segmentation using UNET model.
Only activates when YOLO detects actual tumors (not NO_TUMOR).

Think of it like this:
- YOLO = Scout finding the target
- UNET = Sniper taking the precise shot 🎯
"""

import os
import numpy as np
import cv2

# Try to import PyTorch and segmentation_models_pytorch - graceful fallback if not available
try:
    import torch
    import torch.nn as nn
    import segmentation_models_pytorch as smp
    PYTORCH_AVAILABLE = True
    SMP_AVAILABLE = True
    print(" PyTorch and segmentation_models_pytorch available")
except ImportError as e:
    PYTORCH_AVAILABLE = False
    SMP_AVAILABLE = False
    print(f" PyTorch or segmentation_models_pytorch not available: {e}")


# ---------------------------------------------------------------------------
# UNET Architecture Definition
# ---------------------------------------------------------------------------

if PYTORCH_AVAILABLE:
    class DoubleConv(nn.Module):
        """Double Convolution block (Conv -> BN -> ReLU) x 2"""
        def __init__(self, in_channels, out_channels):
            super().__init__()
            self.double_conv = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1),
                nn.BatchNorm2d(out_channels),
                nn.ReLU(inplace=True),
                nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1),
                nn.BatchNorm2d(out_channels),
                nn.ReLU(inplace=True)
            )

        def forward(self, x):
            return self.double_conv(x)


    class UNet(nn.Module):
        """
        Standard UNET architecture for medical image segmentation.
        
        Like a football formation:
        - Encoder (downsampling) = Defense compressing the field
        - Bottleneck = Midfield transition
        - Decoder (upsampling) = Attack expanding to score
        """
        def __init__(self, in_channels=3, out_channels=1):
            super().__init__()
            
            # Encoder (Contracting Path)
            self.enc1 = DoubleConv(in_channels, 64)
            self.pool1 = nn.MaxPool2d(2)
            
            self.enc2 = DoubleConv(64, 128)
            self.pool2 = nn.MaxPool2d(2)
            
            self.enc3 = DoubleConv(128, 256)
            self.pool3 = nn.MaxPool2d(2)
            
            self.enc4 = DoubleConv(256, 512)
            self.pool4 = nn.MaxPool2d(2)
            
            # Bottleneck
            self.bottleneck = DoubleConv(512, 1024)
            
            # Decoder (Expanding Path)
            self.upconv4 = nn.ConvTranspose2d(1024, 512, kernel_size=2, stride=2)
            self.dec4 = DoubleConv(1024, 512)
            
            self.upconv3 = nn.ConvTranspose2d(512, 256, kernel_size=2, stride=2)
            self.dec3 = DoubleConv(512, 256)
            
            self.upconv2 = nn.ConvTranspose2d(256, 128, kernel_size=2, stride=2)
            self.dec2 = DoubleConv(256, 128)
            
            self.upconv1 = nn.ConvTranspose2d(128, 64, kernel_size=2, stride=2)
            self.dec1 = DoubleConv(128, 64)
            
            # Final output layer
            self.out = nn.Conv2d(64, out_channels, kernel_size=1)

        def forward(self, x):
            # Encoder
            enc1 = self.enc1(x)
            enc2 = self.enc2(self.pool1(enc1))
            enc3 = self.enc3(self.pool2(enc2))
            enc4 = self.enc4(self.pool3(enc3))
            
            # Bottleneck
            bottleneck = self.bottleneck(self.pool4(enc4))
            
            # Decoder with skip connections
            dec4 = self.upconv4(bottleneck)
            dec4 = torch.cat([dec4, enc4], dim=1)
            dec4 = self.dec4(dec4)
            
            dec3 = self.upconv3(dec4)
            dec3 = torch.cat([dec3, enc3], dim=1)
            dec3 = self.dec3(dec3)
            
            dec2 = self.upconv2(dec3)
            dec2 = torch.cat([dec2, enc2], dim=1)
            dec2 = self.dec2(dec2)
            
            dec1 = self.upconv1(dec2)
            dec1 = torch.cat([dec1, enc1], dim=1)
            dec1 = self.dec1(dec1)
            
            return torch.sigmoid(self.out(dec1))


# ---------------------------------------------------------------------------
# Model Loading
# ---------------------------------------------------------------------------

_UNET_MODEL_CACHE = None  # Clear cache - segmentation_models_pytorch just installed

def load_unet_model(model_path: str = "c:\\Users\\Navinash\\Desktop\\FINAL YEAR\\Web\\Web\\unet\\best_model.pth"):
    """
    Load UNET model from checkpoint.
    
    Parameters
    ----------
    model_path : str
        Path to the .pth weights file
        
    Returns
    -------
    torch.nn.Module or None
        Loaded UNET model in eval mode, or None if loading fails
    """
    global _UNET_MODEL_CACHE
    
    if not PYTORCH_AVAILABLE:
        print(" PyTorch not available - cannot load UNET")
        return None
    
    # Force reload to clear any cached wrapper models
    _UNET_MODEL_CACHE = None
    
    if not os.path.exists(model_path):
        print(f" UNET model not found at: {model_path}")
        return None
    
    try:
        # Load weights first to inspect the architecture
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        checkpoint = torch.load(model_path, map_location=device)
        
        print(f"Checkpoint keys: {list(checkpoint.keys()) if isinstance(checkpoint, dict) else 'Not a dict'}")
        
        # Handle different checkpoint formats
        if isinstance(checkpoint, dict):
            if 'model_state_dict' in checkpoint:
                state_dict = checkpoint['model_state_dict']
            else:
                state_dict = checkpoint
            
            # Remove 'module.' prefix if model was saved with DataParallel
            if any(key.startswith('module.') for key in state_dict.keys()):
                print("Removing 'module.' prefix from state dict...")
                state_dict = {k.replace('module.', ''): v for k, v in state_dict.items()}
            
            # Print some keys to understand the architecture
            print(f"Sample state dict keys: {list(state_dict.keys())[:5]}")
            
            # Use exact working code from brain_tumor_segmentation_app.py
            if SMP_AVAILABLE:
                print("Using segmentation_models_pytorch - exact working implementation")
                
                class TwoHeadedUNetEfficientNet(nn.Module):
                    def __init__(self, encoder_name='efficientnet-b4', num_classes=3):
                        super().__init__()

                        self.segmentation_model = smp.Unet(
                            encoder_name=encoder_name,
                            encoder_weights=None,
                            in_channels=3,
                            classes=1,
                            activation=None
                        )

                        encoder_channels = self.segmentation_model.encoder.out_channels[-1]

                        self.global_pool = nn.AdaptiveAvgPool2d(1)
                        self.classifier = nn.Sequential(
                            nn.Flatten(),
                            nn.Dropout(0.5),
                            nn.Linear(encoder_channels, 256),
                            nn.ReLU(),
                            nn.Dropout(0.3),
                            nn.Linear(256, num_classes)
                        )

                    def forward(self, x):
                        # Exact same as brain_tumor_segmentation_app.py
                        seg_output = self.segmentation_model(x)

                        features = self.segmentation_model.encoder(x)
                        pooled = self.global_pool(features[-1])
                        cls_output = self.classifier(pooled)

                        return seg_output, cls_output
                
                # Create model and load weights exactly like brain_tumor_segmentation_app.py
                model = TwoHeadedUNetEfficientNet()
                
                # Load weights using exact logic from brain_tumor_segmentation_app.py
                if isinstance(checkpoint, dict):
                    state_dict = checkpoint.get("model_state_dict") or checkpoint.get("state_dict") or checkpoint
                else:
                    state_dict = checkpoint

                # Remove DataParallel prefix - exact same as brain_tumor_segmentation_app.py
                new_state = {k.replace("module.", ""): v for k, v in state_dict.items()}

                model.load_state_dict(new_state, strict=False)
                model.to(device)
                model.eval()
                
                print("Using exact working TwoHeadedUNetEfficientNet from brain_tumor_segmentation_app.py")
                
            else:
                print("segmentation_models_pytorch not available, using fallback UNET")
                # Fallback to original UNET if smp not available
                model = UNet(in_channels=3, out_channels=1)
                model.load_state_dict(state_dict, strict=False)
                print("Using fallback UNET architecture")
        else:
            # Direct tensor (unlikely but handle it)
            model = UNet(in_channels=3, out_channels=1)
            model.load_state_dict(checkpoint, strict=False)
        
        model.to(device)
        model.eval()
        
        _UNET_MODEL_CACHE = model
        print(f"UNET model loaded successfully on {device}")
        return model
        
    except Exception as e:
        print(f"Error loading UNET model: {e}")
        import traceback
        traceback.print_exc()
        return None


# ---------------------------------------------------------------------------
# Image Preprocessing
# ---------------------------------------------------------------------------

def preprocess_image_for_unet(image: np.ndarray) -> torch.Tensor:
    """
    Prepare image for UNET input - matches brain_tumor_segmentation_app.py preprocessing.
    
    Parameters
    ----------
    image : np.ndarray
        BGR image from OpenCV (H, W, 3)
        
    Returns
    -------
    torch.Tensor
        Preprocessed tensor (1, 3, H, W)
    """
    # Convert BGR to RGB
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # Resize to 256x256 like brain_tumor_segmentation_app.py
    resized_image = cv2.resize(rgb_image, (256, 256))
    
    # Convert to PIL Image for torchvision transforms
    from PIL import Image
    pil_image = Image.fromarray(resized_image)
    
    # Use same transforms as brain_tumor_segmentation_app.py
    from torchvision import transforms
    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])
    
    tensor = transform(pil_image).unsqueeze(0)
    
    return tensor


# ---------------------------------------------------------------------------
# UNET Inference
# ---------------------------------------------------------------------------

def run_unet_segmentation(model, image: np.ndarray) -> np.ndarray:
    """
    Run UNET inference on image.
    
    Parameters
    ----------
    model : torch.nn.Module
        Loaded UNET model
    image : np.ndarray
        Input image (H, W, 3) in BGR format
        
    Returns
    -------
    np.ndarray
        Binary segmentation mask (H, W) with values 0 or 1
    """
    # Safely get device - handle models without parameters
    try:
        device = next(model.parameters()).device
    except StopIteration:
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"   Model has no parameters, using device: {device}")
    
    # Preprocess
    input_tensor = preprocess_image_for_unet(image).to(device)
    print(f"   Input tensor shape: {input_tensor.shape}")
    
    # Inference - exact same as brain_tumor_segmentation_app.py
    with torch.no_grad():
        seg, cls = model(input_tensor)

    # Apply sigmoid and threshold like brain_tumor_segmentation_app.py
    seg = torch.sigmoid(seg)
    mask = (seg > 0.3).float().squeeze().cpu().numpy()
    
    print(f"   Segmentation output shape: {seg.shape}")
    print(f"   Classification output shape: {cls.shape}")
    print(f"   Segmentation min/max: {seg.min().item():.4f}/{seg.max().item():.4f}")
    print(f"   Mask shape: {mask.shape}")
    print(f"   Mask unique values: {np.unique(mask)}")
    print(f"   Non-zero pixels: {np.sum(mask)}")
    
    # Convert to binary mask (0 or 1)
    binary_mask = (mask > 0).astype(np.uint8)
    
    return binary_mask


# ---------------------------------------------------------------------------
# Tumor Detection Check
# ---------------------------------------------------------------------------

def has_tumor_detections(results) -> bool:
    """
    Check if YOLO detected actual tumors (not NO_TUMOR class).
    
    Works by checking class NAMES from the results object.
    
    Parameters
    ----------
    results : ultralytics.engine.results.Results
        Full YOLO results object (contains boxes and names)
        
    Returns
    -------
    bool
        True if tumors detected, False otherwise
    """
    if results is None:
        print("🔍 UNET Check: No results object")
        return False
    
    if results.boxes is None or len(results.boxes) == 0:
        print("🔍 UNET Check: No boxes detected")
        return False
    
    # Get class IDs
    class_ids = results.boxes.cls.cpu().numpy().astype(int)
    print(f"🔍 UNET Check: Detected class IDs: {class_ids}")
    
    # Get class names from results
    if hasattr(results, 'names') and results.names:
        names = results.names
        detected_classes = [names.get(int(cid), str(cid)).upper() for cid in class_ids]
        print(f"UNet Check: Detected classes: {detected_classes}")
        print(f"UNet Check: Raw class names: {names}")
        print(f"UNet Check: Class IDs: {class_ids}")
        
        # Check if ANY detection is NOT "NO_TUMOR" or similar
        has_tumors = any(
            cls not in ["NO_TUMOR", "NOTUMOR", "NO TUMOR", "NORMAL"]
            for cls in detected_classes
        )
        print(f"UNet Check: Has tumors? {has_tumors}")
        return has_tumors
    else:
        # Fallback: assume any detection is a tumor
        print("⚠️ UNET Check: Could not get class names, assuming tumors present")
        return True


# ---------------------------------------------------------------------------
# Main Integration Function
# ---------------------------------------------------------------------------

def process_with_unet_if_needed(image: np.ndarray, results) -> dict:
    """
    Process image with UNET only if YOLO detected tumors.
    
    This is the main function called from core.py.
    
    Parameters
    ----------
    image : np.ndarray
        Original BGR image (H, W, 3)
    results : ultralytics.engine.results.Results
        Full YOLO results object (contains boxes, names, etc.)
        
    Returns
    -------
    dict
        {
            'unet_used': bool,
            'colored_result': np.ndarray or None,
            'tumor_area_pixels': int,
            'tumor_percentage': float
        }
    """
    print("\n" + "="*60)
    print(" UNET PROCESSING INITIATED")
    print("="*60)
    
    # Default result (like a defender blocking the shot)
    result = {
        'unet_used': False,
        'colored_result': None,
        'tumor_area_pixels': 0,
        'tumor_percentage': 0.0
    }
    
    print(f"DEBUG: PYTORCH_AVAILABLE = {PYTORCH_AVAILABLE}")
    print(f"DEBUG: SMP_AVAILABLE = {SMP_AVAILABLE}")
    
    # Check 1: PyTorch available?
    if not PYTORCH_AVAILABLE:
        print("UNET Check Failed: PyTorch not available")
        print("   Install with: pip install torch torchvision")
        return result
    else:
        print("PyTorch is available")
    
    # Check 2: Tumors detected?
    print("DEBUG: About to call has_tumor_detections...")
    has_tumors = has_tumor_detections(results)
    print(f"DEBUG: has_tumor_detections returned: {has_tumors}")
    
    if not has_tumors:
        print("UNET Check Failed: No tumors detected (or only NO_TUMOR class)")
        return result
    else:
        print("Tumor detections confirmed - proceeding with UNET")
    
    # Load UNET model
    print(" Loading UNET model...")
    model = load_unet_model()
    if model is None:
        print("UNET model loading failed")
        return result
    else:
        print(" UNET model loaded successfully")
    
    try:
        print("Running UNET segmentation...")
        # Run UNET segmentation (Ronaldo taking the shot! )
        binary_mask = run_unet_segmentation(model, image)
        
        # Debug: Check mask properties
        print(f"   Mask shape: {binary_mask.shape}")
        print(f"   Mask unique values: {np.unique(binary_mask)}")
        print(f"   Mask min/max: {binary_mask.min()}/{binary_mask.max()}")
        print(f"   Mask sum (non-zero pixels): {np.sum(binary_mask)}")
        
        # Calculate tumor metrics
        tumor_area = int(np.sum(binary_mask))
        total_pixels = binary_mask.shape[0] * binary_mask.shape[1]
        tumor_percentage = (tumor_area / total_pixels) * 100.0
        
        print(f"   Tumor area: {tumor_area} pixels")
        print(f"   Tumor percentage: {tumor_percentage:.2f}%")
        
        # Resize mask back to original image dimensions
        original_height, original_width = image.shape[:2]
        binary_mask_resized = cv2.resize(binary_mask, (original_width, original_height), interpolation=cv2.INTER_NEAREST)
        
        # Create UNET mask image (black and white mask)
        mask_image = np.zeros((original_height, original_width, 3), dtype=np.uint8)
        mask_image[binary_mask_resized == 1] = [255, 255, 255]  # White mask
        
        # Create UNET colored overlay (RED for tumor)
        unet_colored = image.copy()
        unet_colored[binary_mask_resized == 1] = [0, 0, 255]  # BGR: Red
        unet_colored = cv2.addWeighted(image, 0.5, unet_colored, 0.5, 0)
        
        # Draw contours on UNET result
        contours, _ = cv2.findContours(
            binary_mask_resized, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        cv2.drawContours(unet_colored, contours, -1, (0, 0, 255), 2)
        
        # Update result
        result = {
            'unet_used': True,
            'colored_result': unet_colored,
            'mask_image': mask_image,
            'tumor_area_pixels': tumor_area,
            'tumor_percentage': round(tumor_percentage, 2)
        }
        
        print(f" UNET segmentation complete!")
        print(f"DEBUG: Final result before return: {result}")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f" UNET processing error: {e}")
        import traceback
        traceback.print_exc()
        result['unet_used'] = False
        print(f"DEBUG: Exception result: {result}")
    
    print(f"DEBUG: Returning final result: {result}")
    return result


def create_combined_yolo_unet_image(original_image, yolo_result_image, unet_mask):
    """
    Create a combined image showing both YOLO detection and UNET segmentation.
    
    Parameters
    ----------
    original_image : np.ndarray
        Original BGR image
    yolo_result_image : np.ndarray  
        YOLO detection result with bounding boxes
    unet_mask : np.ndarray
        UNET segmentation mask (resized to original dimensions)
        
    Returns
    -------
    np.ndarray
        Combined image with both YOLO and UNET results
    """
    # Start with YOLO result (which already has bounding boxes)
    combined = yolo_result_image.copy()
    
    # Add UNET segmentation overlay (semi-transparent red)
    overlay = np.zeros_like(combined)
    overlay[unet_mask == 1] = [0, 0, 255]  # Red overlay for tumor
    
    # Blend the overlay with the YOLO result
    combined = cv2.addWeighted(combined, 0.7, overlay, 0.3, 0)
    
    # Draw UNET contours in bright red for better visibility
    contours, _ = cv2.findContours(
        unet_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    cv2.drawContours(combined, contours, -1, (0, 0, 255), 3)
    
    return combined


# ---------------------------------------------------------------------------
# Debug/Testing
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    """Quick test to verify model loading"""
    print("🧪 Testing UNET model loading...")
    
    if PYTORCH_AVAILABLE:
        model = load_unet_model()
        if model is not None:
            print("✅ UNET model loaded successfully!")
            print(f"   Model device: {next(model.parameters()).device}")
            print(f"   Model parameters: {sum(p.numel() for p in model.parameters()):,}")
        else:
            print("❌ Failed to load UNET model")
    else:
        print("❌ PyTorch not available")