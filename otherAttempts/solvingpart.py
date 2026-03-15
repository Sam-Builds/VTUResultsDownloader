import cv2
import numpy as np
import tensorflow as tf

CHARACTERS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
num_to_char = {idx: char for idx, char in enumerate(CHARACTERS)}
NUM_CHARS = 6

MY_ALPHA = 0.3      
MY_BETA = 33      
MY_THRESHOLD = 65  

print("Loading specialized Character AI...")
model = tf.keras.models.load_model('vtu_single_char_solver.h5')

def solve_captcha(image_path):
    img = cv2.imread(image_path)
    if img is None:
        return "Error: Image not found"
        
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    adjusted = cv2.convertScaleAbs(gray, alpha=MY_ALPHA, beta=MY_BETA)
    _, cleaned_img = cv2.threshold(adjusted, MY_THRESHOLD, 255, cv2.THRESH_BINARY)
    
    h, w = cleaned_img.shape
    slice_width = w // NUM_CHARS
    
    final_code = ""
    
    for i in range(NUM_CHARS):
        start_x = i * slice_width
        letter_slice = cleaned_img[:, start_x:(start_x + slice_width)]
        
        letter_slice = cv2.resize(letter_slice, (30, 40))
        letter_slice = letter_slice / 255.0
        letter_slice = np.expand_dims(letter_slice, axis=-1) 
        letter_slice = np.expand_dims(letter_slice, axis=0) 
        
        prediction = model.predict(letter_slice, verbose=0)
        best_guess_index = np.argmax(prediction[0])
        final_code += num_to_char[best_guess_index]
        
    return final_code

if __name__ == "__main__":
    test_img = "vtu_captcha.png" 
    
    import os
    if os.path.exists(test_img):
        result = solve_captcha(test_img)
        print(f"\n==========================")
        print(f" FINAL PREDICTION: {result} ")
        print(f"==========================\n")
    else:
        print(f"Drop '{test_img}' into the folder to test!")