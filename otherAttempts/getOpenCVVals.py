import cv2
import numpy as np

def nothing(x):
    pass

image_path = "Untitled2.png"
original = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

if original is None:
    print(f"Error: Could not load image {image_path}")
    exit()

cv2.namedWindow('Image Tuner', cv2.WINDOW_NORMAL)
cv2.resizeWindow('Image Tuner', 800, 600)
cv2.createTrackbar('Contrast (Alpha)', 'Image Tuner', 10, 30, nothing) 
cv2.createTrackbar('Brightness (Beta)', 'Image Tuner', 0, 100, nothing)
cv2.createTrackbar('Threshold', 'Image Tuner', 150, 255, nothing)

print("Adjust the sliders in the window.")
print("Press 'q' or 'ESC' on your keyboard to quit and get your values.")

while True:
    alpha = cv2.getTrackbarPos('Contrast (Alpha)', 'Image Tuner') / 10.0
    beta = cv2.getTrackbarPos('Brightness (Beta)', 'Image Tuner')
    threshold_val = cv2.getTrackbarPos('Threshold', 'Image Tuner')
    adjusted = cv2.convertScaleAbs(original, alpha=alpha, beta=beta)
    
    _, final_image = cv2.threshold(adjusted, threshold_val, 255, cv2.THRESH_BINARY)

    cv2.imshow('Image Tuner', final_image)

    key = cv2.waitKey(1) & 0xFF
    if key == 27 or key == ord('q'):
        print("\n--- YOUR OPTIMIZED VALUES ---")
        print(f"Alpha (Contrast): {alpha}")
        print(f"Beta (Brightness): {beta}")
        print(f"Threshold: {threshold_val}")
        print("-----------------------------")
        break

cv2.destroyAllWindows()