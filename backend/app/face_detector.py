import mediapipe as mp
import numpy as np
from PIL import Image, ImageDraw
import io

# 1. Initialize MediaPipe Face Detection
# model_selection=0 is for short-range (within 2 meters), perfect for webcams.
mp_face_detection = mp.solutions.face_detection
face_detection = mp_face_detection.FaceDetection(model_selection=0, min_detection_confidence=0.5)

def detect_faces(image_bytes: bytes):
    """
    Takes raw image bytes, detects faces, draws a rectangle, 
    and returns the new image and the coordinates.
    """
    # 2. Convert raw bytes into a PIL Image
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    width, height = image.size
    
    # 3. Convert PIL Image to a format MediaPipe understands (Numpy array)
    image_np = np.array(image)
    
    # 4. Ask the AI to find faces
    results = face_detection.process(image_np)
    
    detections_data = []
    
    if results.detections:
        # Create a "Draw" object so we can scribble on our image
        draw = ImageDraw.Draw(image)
        
        for detection in results.detections:
            # MediaPipe gives us coordinates in percentages (0.0 to 1.0)
            # We need to convert these to actual pixels.
            bbox = detection.location_data.relative_bounding_box
            
            x = int(bbox.xmin * width)
            y = int(bbox.ymin * height)
            w = int(bbox.width * width)
            h = int(bbox.height * height)
            
            # Save the detection info for our database later
            detections_data.append({
                "x": x, "y": y, "width": w, "height": h,
                "confidence": float(detection.score[0])
            })
            
            # 5. Draw the rectangle (The ROI)
            # [left, top, right, bottom]
            draw.rectangle([x, y, x + w, y + h], outline="lime", width=5)
            
    # 6. Turn the image back into bytes so we can send it over the internet
    img_byte_arr = io.BytesIO()
    image.save(img_byte_arr, format='JPEG')
    processed_image_bytes = img_byte_arr.getvalue()
    
    return processed_image_bytes, detections_data
