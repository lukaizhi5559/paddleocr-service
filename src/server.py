"""
PaddleOCR Service
Fast, accurate OCR with bounding boxes for UI text extraction
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import os
import logging
from pathlib import Path
import time
from typing import List, Dict, Any
from PIL import Image
import io

from ocr_engine import PaddleOCREngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="PaddleOCR Service",
    description="Fast OCR with accurate bounding boxes",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize OCR engine
ocr_engine = None

@app.on_event("startup")
async def startup_event():
    """Initialize PaddleOCR on startup"""
    global ocr_engine
    logger.info("🚀 Initializing PaddleOCR Service...")
    try:
        ocr_engine = PaddleOCREngine()
        
        # WARMUP: Run dummy OCR to load models into memory
        logger.info("🔥 Warming up models...")
        dummy_image = Image.new('RGB', (100, 100), color='white')
        buffer = io.BytesIO()
        dummy_image.save(buffer, format='PNG')
        ocr_engine.analyze(buffer.getvalue())
        logger.info("✅ Models warmed up and cached in memory")
        
        logger.info("✅ PaddleOCR Service ready")
    except Exception as e:
        logger.error(f"❌ Failed to initialize PaddleOCR: {e}")
        raise

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "paddleocr",
        "version": "1.0.0",
        "ready": ocr_engine is not None
    }

@app.post("/ocr.analyze")
async def analyze_image(file: UploadFile = File(...)):
    """
    Analyze image and extract text with bounding boxes
    
    Returns:
    {
        "success": true,
        "words": [
            {
                "text": "Button",
                "bbox": [x1, y1, x2, y2],
                "confidence": 0.95
            }
        ],
        "elapsed_ms": 123
    }
    """
    if not ocr_engine:
        raise HTTPException(status_code=503, detail="OCR engine not initialized")
    
    try:
        start_time = time.time()
        
        # Read image
        contents = await file.read()
        
        # Run OCR
        logger.info(f"📸 Processing image: {file.filename}")
        result = ocr_engine.analyze(contents)
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        logger.info(f"✅ OCR complete: {len(result['words'])} words in {elapsed_ms}ms")
        
        return {
            "success": True,
            "words": result["words"],
            "elapsed_ms": elapsed_ms,
            "image_size": result.get("image_size"),
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"❌ OCR failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ocr.batch")
async def analyze_batch(files: List[UploadFile] = File(...)):
    """Batch process multiple images"""
    if not ocr_engine:
        raise HTTPException(status_code=503, detail="OCR engine not initialized")
    
    results = []
    for file in files:
        try:
            contents = await file.read()
            result = ocr_engine.analyze(contents)
            results.append({
                "filename": file.filename,
                "success": True,
                "words": result["words"]
            })
        except Exception as e:
            results.append({
                "filename": file.filename,
                "success": False,
                "error": str(e)
            })
    
    return {
        "success": True,
        "results": results,
        "count": len(results)
    }

if __name__ == "__main__":
    port = int(os.getenv("PORT", 3009))
    uvicorn.run(
        "server:app",
        host="127.0.0.1",
        port=port,
        reload=True,
        log_level="info"
    )
