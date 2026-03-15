from selenium import webdriver
from selenium.webdriver.common.by import By
import time
import os
import re

DATASET_DIR = "captcha_dataset"
TARGET_TOTAL = 500

os.makedirs(DATASET_DIR, exist_ok=True)

highest_index = -1
for filename in os.listdir(DATASET_DIR):
    match = re.search(r'raw_(\d+)\.png', filename)
    if match:
        idx = int(match.group(1))
        if idx > highest_index:
            highest_index = idx

start_index = highest_index + 1

if start_index >= TARGET_TOTAL:
    print(f"You already have {start_index} images. Goal reached!")
    exit()

print(f"Resuming download from index {start_index}...")

driver = webdriver.Chrome() 
driver.get("https://results.vtu.ac.in/D25J26Ecbcs/index.php")

input("Press Enter in the console once the page is fully loaded and you are ready...")
print(f"Harvesting remaining {TARGET_TOTAL - start_index} CAPTCHAs...")

for i in range(start_index, TARGET_TOTAL):
    try:
        captcha_img = driver.find_element(By.XPATH, "//img[@alt='CAPTCHA code']")
        captcha_img.screenshot(f"{DATASET_DIR}/raw_{i}.png")
        
        refresh_btn = driver.find_element(By.XPATH, "//div[@class='col-md-2']/a[@href='index.php']")
        refresh_btn.click()
        
        time.sleep(1)
        
        if i % 10 == 0:
            print(f"Progress: {i}/{TARGET_TOTAL} images downloaded...")
            
    except Exception as e:
        print(f"\n[!] Error interrupted the script at index {i}.")
        print(f"Details: {e}")
        print("You can just run the script again and it will resume from here.")
        break

print("Script finished. Closing browser.")
driver.quit()