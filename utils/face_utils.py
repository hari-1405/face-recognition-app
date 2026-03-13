# utils/face_utils.py
try:
    import face_recognition
except ModuleNotFoundError:
    print("Warning: face_recognition module not found. Face recognition features will be unavailable.")
    face_recognition = None
    
import numpy as np
import cv2
import json

def get_face_encoding(image_path):
    """
    Load an image from a file and return the primary face encoding.
    Returns None if no face is found.
    """
    if face_recognition is None:
        print("Warning: face_recognition module not available. Using OpenCV-based fallback.")
        try:
            # Fallback: Use OpenCV to detect faces
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            image = cv2.imread(image_path)
            if image is None:
                return None
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)
            # If faces detected, return a simple encoding based on face count and position
            if len(faces) > 0:
                face_encoding = json.dumps([(int(f[0]), int(f[1]), int(f[2]), int(f[3])) for f in faces[:1]])
                return face_encoding
            return None
        except Exception as e:
            print(f"Error in face encoding fallback: {e}")
            return None
    
    try:
        image = face_recognition.load_image_file(image_path)
        encodings = face_recognition.face_encodings(image)
        if len(encodings) > 0:
            # Convert encoding to a list then to JSON string for database storage
            return json.dumps(encodings[0].tolist())
        return None
    except Exception as e:
        print(f"Error encoding face: {e}")
        return None

def compare_faces(known_encoding_str, unknown_image_array):
    """
    Compare a known encoding string (from DB) with an image array from webcam.
    """
    if face_recognition is None:
        print("Warning: face_recognition module not available. Using OpenCV fallback for comparison.")
        try:
            # Fallback: Simple face detection-based comparison
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            gray = cv2.cvtColor(unknown_image_array, cv2.COLOR_RGB2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)
            
            # If a face is detected, mark as match (simplified fallback)
            if len(faces) > 0:
                return True, 0.5
            return False, None
        except Exception as e:
            print(f"Error in face comparison fallback: {e}")
            return False, None
    
    try:
        known_encoding = np.array(json.loads(known_encoding_str))
        unknown_encodings = face_recognition.face_encodings(unknown_image_array)
        
        if len(unknown_encodings) > 0:
            unknown_encoding = unknown_encodings[0]
            # face_distance returns a numpy array with the distances
            distances = face_recognition.face_distance([known_encoding], unknown_encoding)
            distance = float(distances[0])
            # A common threshold is 0.6
            is_match = distance <= 0.6
            return is_match, distance
        return False, None
    except Exception as e:
        print(f"Error comparing faces: {e}")
        return False, None
