#!/usr/bin/env python3
"""
Test PaddleOCR performance against a screenshot
"""

import time
import requests
import sys
import os
from pathlib import Path

def test_paddleocr(image_path):
    """Test PaddleOCR service with a screenshot"""
    
    print("=" * 80)
    print("🐼 PaddleOCR Performance Test")
    print("=" * 80)
    print()
    
    # Check if image exists
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        return
    
    # Get image size
    image_size = os.path.getsize(image_path) / 1024  # KB
    print(f"📸 Image: {image_path}")
    print(f"📊 Size: {image_size:.2f} KB")
    print()
    
    # Test PaddleOCR service
    url = "http://127.0.0.1:3009/ocr.analyze"
    
    print("🚀 Testing PaddleOCR service...")
    print(f"   Endpoint: {url}")
    print()
    
    try:
        # Prepare the file
        with open(image_path, 'rb') as f:
            files = {'file': f}
            
            # Time the request
            print("   ⏳ Sending request to PaddleOCR service...")
            start_time = time.time()
            response = requests.post(url, files=files, timeout=180)  # 3 minutes for large images
            end_time = time.time()
            print(f"   ✓ Response received in {(end_time - start_time):.2f}s")
            
            elapsed_ms = (end_time - start_time) * 1000
            
        if response.status_code == 200:
            result = response.json()
            
            print("✅ PaddleOCR Analysis Complete!")
            print()
            print(f"⏱️  Processing Time: {elapsed_ms:.0f}ms ({elapsed_ms/1000:.2f}s)")
            print()
            
            # Debug: print response structure
            print("🔍 Response structure:")
            print(f"   Keys: {list(result.keys())}")
            print()
            
            # Extract results
            words = result.get('words', [])
            
            # Build full text from words if not provided
            full_text = result.get('text', '')
            if not full_text and words:
                full_text = ' '.join([w.get('text', '') for w in words if isinstance(w, dict)])
            
            print(f"📝 Words Detected: {len(words)}")
            print(f"📄 Total Characters: {len(full_text)}")
            print()
            
            # Show sample words with bounding boxes
            if words:
                print("📦 Sample Words with Bounding Boxes:")
                print("-" * 80)
                for i, word in enumerate(words[:10]):  # Show first 10
                    if isinstance(word, dict):
                        text = word.get('text', '')
                        bbox = word.get('bbox', [])
                        conf = word.get('confidence', 0)
                        
                        # bbox is [x1, y1, x2, y2]
                        if isinstance(bbox, list) and len(bbox) == 4:
                            x1, y1, x2, y2 = bbox
                            w = x2 - x1
                            h = y2 - y1
                            print(f"   {i+1}. \"{text}\" @ ({x1}, {y1}, {w}x{h}) - confidence: {conf:.2f}")
                        else:
                            print(f"   {i+1}. \"{text}\" - confidence: {conf:.2f} [bbox format error]")
                    else:
                        print(f"   {i+1}. {word}")
                
                if len(words) > 10:
                    print(f"   ... and {len(words) - 10} more words")
                print()
            
            # Show full text preview
            if full_text:
                preview = full_text[:200]
                if len(full_text) > 200:
                    preview += "..."
                print("📖 Text Preview:")
                print("-" * 80)
                print(preview)
                print()
            
            # Performance summary
            print("=" * 80)
            print("📊 Performance Summary")
            print("=" * 80)
            print(f"   Image Size:      {image_size:.2f} KB")
            print(f"   Processing Time: {elapsed_ms:.0f}ms")
            print(f"   Words Detected:  {len(words)}")
            print(f"   Speed:           {len(words) / (elapsed_ms/1000):.1f} words/second")
            print()
            
            # Compare to Tesseract baseline
            tesseract_estimate = len(words) * 50  # Rough estimate: 50ms per word
            speedup = tesseract_estimate / elapsed_ms
            print(f"🚀 Estimated Speedup vs Tesseract: {speedup:.1f}x faster")
            print(f"   (Tesseract would take ~{tesseract_estimate/1000:.1f}s)")
            print()
            
        else:
            print(f"❌ Error: HTTP {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: PaddleOCR service not running")
        print("   Start it with: cd mcp-services/paddleocr-service && npm run dev")
    except requests.exceptions.Timeout:
        print("❌ Timeout: Request took too long")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    # Default to a recent screenshot if no argument provided
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        # Look for recent screenshots
        screenshot_dir = Path("/var/folders/2r/962pnvf11_v2d27z74_0xdvw0000gn/T/thinkdrop-semantic-capture")
        if screenshot_dir.exists():
            screenshots = sorted(screenshot_dir.glob("screenshot-*.png"), key=os.path.getmtime, reverse=True)
            if screenshots:
                image_path = str(screenshots[0])
                print(f"ℹ️  Using most recent screenshot: {image_path}")
                print()
            else:
                print("❌ No screenshots found in temp directory")
                print("   Usage: python test_ocr.py <path-to-image>")
                sys.exit(1)
        else:
            print("❌ Screenshot directory not found")
            print("   Usage: python test_ocr.py <path-to-image>")
            sys.exit(1)
    
    test_paddleocr(image_path)
