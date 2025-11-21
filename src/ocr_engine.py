"""
PaddleOCR Engine Wrapper
Handles OCR processing with bounding boxes
"""

from paddleocr import PaddleOCR
from PIL import Image
import numpy as np
import io
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class PaddleOCREngine:
    """Wrapper for PaddleOCR with optimized settings for UI text"""
    
    def __init__(self):
        """Initialize PaddleOCR with optimal settings"""
        logger.info("🔧 Initializing PaddleOCR engine...")
        
        # Initialize PaddleOCR with performance optimizations
        # use_angle_cls=False: Skip rotation detection for speed (UI text is usually horizontal)
        # lang='en': English (change to 'ch' for Chinese, or 'latin' for multi-language)
        # use_gpu=False: CPU mode (set True if you have CUDA)
        # show_log=False: Reduce noise
        self.ocr = PaddleOCR(
            use_angle_cls=False,  # Disabled for speed - UI text is usually horizontal
            lang='en',
            use_gpu=False,
            show_log=False,
            det_db_thresh=0.3,  # Detection threshold (lower = more sensitive)
            det_db_box_thresh=0.5,  # Box threshold
            rec_batch_num=16,  # Increased batch size for better throughput
            use_mp=False,  # Disable multiprocessing (can cause overhead)
            max_batch_size=16,  # Max batch size
            det_limit_side_len=1920,  # Limit detection side length (reduce for speed)
            det_limit_type='max',  # Limit type
            # Note: enable_mkldnn removed due to compatibility issues with newer PaddlePaddle
        )
        
        logger.info("✅ PaddleOCR engine initialized")
    
    def analyze(self, image_bytes: bytes, max_dimension: int = 1920) -> Dict[str, Any]:
        """
        Analyze image and extract text with bounding boxes
        
        Args:
            image_bytes: Raw image bytes
            max_dimension: Maximum width/height (larger images will be resized for speed)
            
        Returns:
            {
                "words": [
                    {
                        "text": "Button",
                        "bbox": [x1, y1, x2, y2],
                        "confidence": 0.95
                    }
                ],
                "image_size": [width, height]
            }
        """
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Get original dimensions
            orig_width, orig_height = image.size
            
            # Resize if too large (for speed)
            scale_factor = 1.0
            if max(orig_width, orig_height) > max_dimension:
                scale_factor = max_dimension / max(orig_width, orig_height)
                new_width = int(orig_width * scale_factor)
                new_height = int(orig_height * scale_factor)
                image = image.resize((new_width, new_height), Image.LANCZOS)
                logger.info(f"📐 Resized image from {orig_width}x{orig_height} to {new_width}x{new_height} ({scale_factor:.2f}x)")
            
            # Convert to numpy array (RGB)
            img_array = np.array(image.convert('RGB'))
            
            # Get image dimensions
            height, width = img_array.shape[:2]
            
            # Run OCR (disable cls for speed since we disabled use_angle_cls)
            result = self.ocr.ocr(img_array, cls=False)
            
            # Parse results
            words = []
            if result and result[0]:
                for line in result[0]:
                    # line format: [[[x1,y1], [x2,y2], [x3,y3], [x4,y4]], (text, confidence)]
                    box = line[0]
                    text_info = line[1]
                    
                    text = text_info[0]
                    confidence = float(text_info[1])
                    
                    # Convert polygon to bounding box [x1, y1, x2, y2]
                    x_coords = [point[0] for point in box]
                    y_coords = [point[1] for point in box]
                    
                    # Scale coordinates back to original image size if we resized
                    if scale_factor != 1.0:
                        x_coords = [x / scale_factor for x in x_coords]
                        y_coords = [y / scale_factor for y in y_coords]
                    
                    bbox = [
                        int(min(x_coords)),  # x1
                        int(min(y_coords)),  # y1
                        int(max(x_coords)),  # x2
                        int(max(y_coords))   # y2
                    ]
                    
                    words.append({
                        "text": text,
                        "bbox": bbox,
                        "confidence": confidence
                    })
            
            logger.info(f"📝 Extracted {len(words)} text regions")
            
            return {
                "words": words,
                "image_size": [orig_width, orig_height]  # Return original dimensions
            }
            
        except Exception as e:
            logger.error(f"❌ OCR analysis failed: {e}")
            raise
    
    def analyze_region(self, image_bytes: bytes, region: List[int]) -> Dict[str, Any]:
        """
        Analyze specific region of image
        
        Args:
            image_bytes: Raw image bytes
            region: [x1, y1, x2, y2] region to analyze
            
        Returns:
            Same format as analyze()
        """
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Crop to region
            x1, y1, x2, y2 = region
            cropped = image.crop((x1, y1, x2, y2))
            
            # Convert to bytes
            buffer = io.BytesIO()
            cropped.save(buffer, format='PNG')
            cropped_bytes = buffer.getvalue()
            
            # Analyze cropped region
            result = self.analyze(cropped_bytes)
            
            # Adjust bounding boxes to original image coordinates
            for word in result["words"]:
                word["bbox"] = [
                    word["bbox"][0] + x1,
                    word["bbox"][1] + y1,
                    word["bbox"][2] + x1,
                    word["bbox"][3] + y1
                ]
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Region OCR failed: {e}")
            raise
