import os
import cv2
import easyocr
import numpy as np
from tqdm import tqdm

DATASET_FOLDER = "labeled_dataset"
LIMIT_IMAGES = 500

reader = easyocr.Reader(['en'], gpu=True)
MY_ALPHA = 0.3
MY_BETA = 33
MY_THRESHOLD = 65



def test_easyocr_accuracy():
    all_files = [f for f in os.listdir(DATASET_FOLDER) if f.endswith('.png')]
    test_files = all_files[:LIMIT_IMAGES]
    
    if not test_files:
        print("No images found!")
        return

    correct_full_match = 0
    mismatches = []

    print(f"Benchmarking EasyOCR on {len(test_files)} images...\n")

    for filename in tqdm(test_files):
        real_label = filename.split('.')[0]
        
        img_path = os.path.join(DATASET_FOLDER, filename)
        img = cv2.imread(img_path)
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        adjusted = cv2.convertScaleAbs(gray, alpha=MY_ALPHA, beta=MY_BETA)
        _, cleaned = cv2.threshold(adjusted, MY_THRESHOLD, 255, cv2.THRESH_BINARY)

        results = reader.readtext(
        cleaned, 
        detail=0, 
        allowlist='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
        paragraph=False,
        min_size=20,
        contrast_ths=0.1,
        slope_ths=0.5,
        adjust_contrast=0.5,
        text_threshold=0.8,  
        link_threshold=0.1,
        add_margin=0.1
        )
        
        prediction = "".join(results).replace(" ", "").strip()

        if len(prediction) > 6:
            prediction = prediction[:6]

        if prediction == real_label:
            correct_full_match += 1
        else:
            mismatches.append((real_label, prediction))

    accuracy = (correct_full_match / len(test_files)) * 100

    print("\n" + "="*30)
    print(f"EASYOCR RESULTS")
    print("="*30)
    print(f"Full Match Accuracy: {accuracy:.2f}%")
    print(f"Total Tested: {len(test_files)}")
    print(f"Perfect Matches: {correct_full_match}")
    print("="*30)

    if mismatches:
        print("\nSample Errors (Real -> Predicted):")
        for real, pred in mismatches[:5]:
            print(f"  {real} -> {pred}")

if __name__ == "__main__":
    test_easyocr_accuracy()