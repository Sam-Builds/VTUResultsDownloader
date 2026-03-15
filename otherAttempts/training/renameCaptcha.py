import os
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk

RAW_FOLDER = "captcha_dataset"
LABELED_FOLDER = "labeled_dataset"

os.makedirs(LABELED_FOLDER, exist_ok=True)

images = [f for f in os.listdir(RAW_FOLDER) if f.endswith('.png')]
current_index = 0

def load_image():
    global current_index, tk_image, img_label, progress_label
    
    if current_index >= len(images):
        messagebox.showinfo("Done", "All images have been labeled!")
        root.destroy()
        return

    img_path = os.path.join(RAW_FOLDER, images[current_index])
    img = Image.open(img_path)
    img = img.resize((img.width * 3, img.height * 3), Image.NEAREST)
    
    tk_image = ImageTk.PhotoImage(img)
    img_label.config(image=tk_image)
    
    progress_label.config(text=f"Image {current_index + 1} of {len(images)}")
    entry_box.delete(0, tk.END)

def save_and_next(event=None):
    global current_index
    
    code = entry_box.get().strip()
    
    if len(code) != 6:
        progress_label.config(text=f"WARNING: '{code}' is {len(code)} chars, not 6!", fg="red")
        return
    else:
        progress_label.config(fg="black")

    old_path = os.path.join(RAW_FOLDER, images[current_index])
    new_filename = f"{code}.png"
    new_path = os.path.join(LABELED_FOLDER, new_filename)
    
    counter = 1
    while os.path.exists(new_path):
        new_filename = f"{code}_{counter}.png"
        new_path = os.path.join(LABELED_FOLDER, new_filename)
        counter += 1

    os.rename(old_path, new_path)
    
    current_index += 1
    load_image()

def skip_image(event=None):
    global current_index
    current_index += 1
    load_image()

root = tk.Tk()
root.title("Rapid CAPTCHA Labeler")
root.geometry("600x500")
progress_label = tk.Label(root, text="", font=("Arial", 10))
progress_label.pack(pady=5)

img_label = tk.Label(root)
img_label.pack(pady=10)

entry_box = tk.Entry(root, font=("Arial", 24), justify="center")
entry_box.pack(pady=10)
entry_box.focus()

instructions = tk.Label(root, text="Type code & press ENTER.\nPress ESC to skip an image.", font=("Arial", 9), fg="gray")
instructions.pack(pady=5)
root.bind('<Return>', save_and_next)
root.bind('<Escape>', skip_image)

if images:
    load_image()
    root.mainloop()
else:
    print(f"No images found in the '{RAW_FOLDER}' folder!")