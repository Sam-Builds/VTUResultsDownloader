import os
import cv2
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.callbacks import EarlyStopping
DATASET_FOLDER = "labeled_dataset" 
CHARACTERS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
NUM_CHARS = 6
MY_ALPHA = 0.3      
MY_BETA = 33        
MY_THRESHOLD = 65   

char_to_num = {char: idx for idx, char in enumerate(CHARACTERS)}

def load_and_slice_data():
    print("Processing images...")
    images = []
    labels = []
    
    files = [f for f in os.listdir(DATASET_FOLDER) if f.endswith('.png')]
    
    for filename in files:
        label_text = filename.split('.')[0]
        if len(label_text) != 6: continue
        
        img = cv2.imread(os.path.join(DATASET_FOLDER, filename))
        if img is None: continue
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        adjusted = cv2.convertScaleAbs(gray, alpha=MY_ALPHA, beta=MY_BETA)
        _, cleaned_img = cv2.threshold(adjusted, MY_THRESHOLD, 255, cv2.THRESH_BINARY)
        
        contours, _ = cv2.findContours(cleaned_img.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        letter_boxes = []
        for c in contours:
            (x, y, w, h) = cv2.boundingRect(c)
            if w > 2 and h > 5: 
                letter_boxes.append((x, y, w, h))
        
        letter_boxes = sorted(letter_boxes, key=lambda b: b[0])

        if len(letter_boxes) == 6:
            for i, box in enumerate(letter_boxes):
                x, y, w, h = box
                letter_img = cleaned_img[y:y+h, x:x+w]
                letter_img = cv2.resize(letter_img, (30, 40))
                images.append(letter_img / 255.0)
                labels.append(char_to_num[label_text[i]])
        else:
                        
            h_img, w_img = cleaned_img.shape
            slice_w = w_img // 6
            for i in range(6):
                letter_img = cleaned_img[:, i*slice_w : (i+1)*slice_w]
                letter_img = cv2.resize(letter_img, (30, 40))
                images.append(letter_img / 255.0)
                labels.append(char_to_num[label_text[i]])
                
    X = np.array(images)
    X = np.expand_dims(X, -1)
    y = np.array(labels)
    return X, y, (40, 30, 1)
def build_model(img_shape):
    model = models.Sequential([
        layers.Input(shape=img_shape),
        
        layers.RandomRotation(0.02),
        layers.RandomTranslation(0.05, 0.05),
        
        layers.Conv2D(32, (3, 3), activation='relu', padding='same'),
        layers.MaxPooling2D((2, 2)),
        
        layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
        layers.MaxPooling2D((2, 2)),
        
        layers.Flatten(),
        layers.Dense(256, activation='relu'),
        layers.Dropout(0.5),
        layers.Dense(len(CHARACTERS), activation='softmax')
    ])
    
    model.compile(optimizer='adam', 
                  loss='sparse_categorical_crossentropy', 
                  metrics=['accuracy'])
    return model

if __name__ == "__main__":
    X, y, img_shape = load_and_slice_data()
    print(f"Dataset Ready: {len(X)} character samples found.")

    model = build_model(img_shape)
    
    early_stop = EarlyStopping(
        monitor='val_loss', 
        patience=15,          
        restore_best_weights=True
    )

    print("Starting deep training... See you in the morning.")
    model.fit(
        X, y, 
        epochs=1000,          
        batch_size=32, 
        validation_split=0.2, 
        callbacks=[early_stop] 
    )

    model.save('vtu_single_char_solver.h5')
    print("\nTraining complete! Saved as 'vtu_single_char_solver.h5'")