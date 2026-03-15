import os
import cv2
import pytesseract
from tqdm import tqdm 

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
DATASET_FOLDER = "labeled_dataset"

MY_ALPHA = 0.3
MY_BETA = 33
MY_THRESHOLD = 65

def test_accuracy():
    files = [f for f in os.listdir(DATASET_FOLDER) if f.endswith('.png')]
    total_images = len(files)
    
    if total_images == 0:
        print("No images found in the folder!")
        return

    correct_full_match = 0
    total_chars = 0
    correct_chars = 0
    mismatches = []

    print(f"Benchmarking Tesseract on {total_images} images...\n")

    for filename in tqdm(files):
        real_label = filename.split('.')[0]
        
        img_path = os.path.join(DATASET_FOLDER, filename)
        img = cv2.imread(img_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        adjusted = cv2.convertScaleAbs(gray, alpha=MY_ALPHA, beta=MY_BETA)
        _, cleaned = cv2.threshold(adjusted, MY_THRESHOLD, 255, cv2.THRESH_BINARY)
        
        
        config = '--psm 8 -c tessedit_char_whitelist=abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
        prediction = pytesseract.image_to_string(cleaned, config=config).strip()
        if prediction == real_label:
            correct_full_match += 1
        else:
            mismatches.append((real_label, prediction))

        total_chars += len(real_label)
        for r, p in zip(real_label, prediction):
            if r == p:
                correct_chars += 1

    accuracy_percent = (correct_full_match / total_images) * 100
    char_accuracy = (correct_chars / total_chars) * 100

    print("\n" + "="*30)
    print(f"RESULTS FOR VTU CAPTCHA")
    print("="*30)
    print(f"Full String Accuracy: {accuracy_percent:.2f}%")
    print(f"Individual Char Accuracy: {char_accuracy:.2f}%")
    print(f"Total Images Tested: {total_images}")
    print(f"Perfect Matches: {correct_full_match}")
    print("="*30)

    if mismatches:
        print("\nTop 5 Failed Examples (Real -> Predicted):")
        for real, pred in mismatches[:5]:
            print(f"  {real} -> {pred}")

if __name__ == "__main__":
    test_accuracy()