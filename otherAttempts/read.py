import cv2
import pytesseract
import re
import numpy as np

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def read_code_ultimate(image_path, alpha, beta):
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return None

    img = cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)

    adjusted = cv2.convertScaleAbs(img, alpha=alpha, beta=beta)

    blurred = cv2.GaussianBlur(adjusted, (5, 5), 0)

    _, cleaned_img = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    kernel = np.ones((2, 2), np.uint8)
    cleaned_img = cv2.erode(cleaned_img, kernel, iterations=1)

    cv2.imwrite("debug_otsu_code.png", cleaned_img)

    whitelist = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    custom_config = f'--oem 3 --psm 7 -c tessedit_char_whitelist={whitelist}' 
    
    raw_text = pytesseract.image_to_string(cleaned_img, config=custom_config)
    clean_text = re.sub(r'[^A-Za-z0-9]', '', raw_text)

    print("\n--- EXTRACTION RESULT ---")
    print(f"Raw OCR Output: '{raw_text.strip()}'")
    print(f"Cleaned Code:   '{clean_text}'")
    
    if len(clean_text) == 6:
        print("Status: VALID 6-CHARACTER CODE")
        return clean_text
    else:
        print(f"Status: ERROR - Code length is {len(clean_text)}")
        return None

MY_ALPHA = 0.7  
MY_BETA = 45        

read_code_ultimate("Untitled2.png", MY_ALPHA, MY_BETA)