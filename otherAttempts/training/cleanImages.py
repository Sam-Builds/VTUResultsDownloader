import os
import cv2
import numpy as np

INPUT_FOLDER = "labeled_dataset"
OUTPUT_FOLDER = "cleaned_dataset"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

MY_ALPHA = 0.3    
MY_BETA = 33      
MY_THRESHOLD = 65

print("Cleaning images...")
for filename in os.listdir(INPUT_FOLDER):
    if not filename.endswith('.png'):
        continue
        
    img_path = os.path.join(INPUT_FOLDER, filename)
    img = cv2.imread(img_path)
    
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    adjusted = cv2.convertScaleAbs(gray, alpha=MY_ALPHA, beta=MY_BETA)
    
    _, cleaned_img = cv2.threshold(adjusted, MY_THRESHOLD, 255, cv2.THRESH_BINARY)
    
    out_path = os.path.join(OUTPUT_FOLDER, filename)
    cv2.imwrite(out_path, cleaned_img)

print("Done! Check the 'cleaned_dataset' folder. They should look spotless.")