import os
import cv2
import pytesseract
from tqdm import tqdm
import csv
import numpy as np

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
DATASET_FOLDER = "labeled_dataset"
LIMIT_IMAGES = 200
alpha_range = [round(x, 1) for x in np.arange(1.0, 1.6, 0.1)] # [1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
beta_range = [i for i in range(-10, 11, 5)] # [-10, -5, 0, 5, 10]
thresh_range = [i for i in range(110, 141, 5)] # [110, 115, 120, 125, 130, 135, 140]

def test_combination(alpha, beta, threshold, files):
    correct_full_match = 0
    config = '--psm 8 -c tessedit_char_whitelist=abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 tessedit_char_blacklist=.,!?|/'
    
    for filename in files:
        real_label = filename.split('.')[0]
        if len(real_label) != 6: continue
        
        img = cv2.imread(os.path.join(DATASET_FOLDER, filename))
        if img is None: continue
            
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        adjusted = cv2.convertScaleAbs(gray, alpha=alpha, beta=beta)
        _, cleaned = cv2.threshold(adjusted, threshold, 255, cv2.THRESH_BINARY)
        
        prediction = pytesseract.image_to_string(cleaned, config=config).strip()
        
        if prediction == real_label:
            correct_full_match += 1
            
    return (correct_full_match / len(files)) * 100

def run_grid_search_visualizer():
    all_files = [f for f in os.listdir(DATASET_FOLDER) if f.endswith('.png')]
    if not all_files:
        print("Error: No images found in dataset folder.")
        return
        
    test_files = all_files[:LIMIT_IMAGES]
    results = []
    
    total_combos = len(alpha_range) * len(beta_range) * len(thresh_range)
    print(f"Testing {total_combos} combinations on {len(test_files)} images...")

    pbar = tqdm(total=total_combos)
    for a in alpha_range:
        for b in beta_range:
            for t in thresh_range:
                acc = test_combination(a, b, t, test_files)
                results.append((a, b, t, acc))
                pbar.update(1)
    pbar.close()

    results.sort(key=lambda x: x[3], reverse=True)

    print("\n" + "="*60)
    print(f"{'RANK':<5} | {'ALPHA':<8} | {'BETA':<8} | {'THRESH':<8} | {'ACCURACY (%)'}")
    print("-" * 60)
    
    top_combos = results[:10]
    for i, res in enumerate(top_combos):
        print(f"{i+1:<5} | {res[0]:<8.1f} | {res[1]:<8} | {res[2]:<8} | {res[3]:.2f}%")
    print("="*60)

    best_a, best_b, best_t, best_acc = results[0]
    
    reference_filename = test_files[0]
    reference_label = reference_filename.split('.')[0]
    img_ref = cv2.imread(os.path.join(DATASET_FOLDER, reference_filename))
    
    gray_ref = cv2.cvtColor(img_ref, cv2.COLOR_BGR2GRAY)
    adj_ref = cv2.convertScaleAbs(gray_ref, alpha=best_a, beta=best_b)
    _, clean_ref = cv2.threshold(adj_ref, best_t, 255, cv2.THRESH_BINARY)
    
    config_ref = '--psm 8 -c tessedit_char_whitelist=abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
    pred_ref = pytesseract.image_to_string(clean_ref, config=config_ref).strip()

    out_name = "best_result_preview.png"
    cv2.imwrite(out_name, clean_ref)
    
    print(f"\nVisual Reference Saved: '{out_name}'")
    print(f"This is how the CAPTCHA looks with the best settings:")
    print(f"(Alpha: {best_a}, Beta: {best_b}, Threshold: {best_t})")
    print(f"Reference Image: {reference_filename}")
    print(f"Tesseract Prediction on this view: '{pred_ref}'")
    
    if pred_ref == reference_label:
        print("Result: PERFECT MATCH on reference image!")
    else:
        print(f"Result: MISMATCH. AI needs help on this specific font.")

if __name__ == "__main__":
    import numpy as np # needed for alpha_range
    run_grid_search_visualizer()