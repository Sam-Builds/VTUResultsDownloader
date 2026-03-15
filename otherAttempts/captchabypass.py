import cv2
import numpy as np

def clean_image_for_ocr(image_path, output_path):
    img = cv2.imread(image_path)
    
    if img is None:
        print("Error: Could not load image.")
        return
        
   
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    alpha = 0.3
    beta = 33    
    adjusted = cv2.convertScaleAbs(gray, alpha=alpha, beta=beta)
    
    _, binarized = cv2.threshold(adjusted, 65, 66, cv2.THRESH_BINARY)
    
    cv2.imwrite(output_path, binarized)
    print(f"Saved processed image to {output_path}")

clean_image_for_ocr("Untitled2.png", "cleaned_output.png")