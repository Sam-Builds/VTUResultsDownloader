import time
import cv2
import easyocr
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import UnexpectedAlertPresentException, NoAlertPresentException

TARGET_URL = "https://results.vtu.ac.in/D25J26Ecbcs/index.php"
MY_USN = "4DM25CD013" 

print("Booting up the AI Engine on GPU...")
reader = easyocr.Reader(['en'], gpu=True)

def solve_captcha(img_path):
    img = cv2.imread(img_path)
    if img is None: return ""
        
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    adjusted = cv2.convertScaleAbs(gray, alpha=0.3, beta=33)
    _, cleaned = cv2.threshold(adjusted, 65, 255, cv2.THRESH_BINARY)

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
        
    return prediction

def break_into_vtu():
    print("Launching browser...")
    driver = webdriver.Chrome() 
    
    attempts = 1
    
    while True:
        print(f"\n--- Attempt #{attempts} ---")
        driver.get(TARGET_URL)
        
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "//img[contains(@src, 'captcha')]"))
            )
            
           
            usn_box = driver.find_element(By.NAME, "lns") 
            captcha_box = driver.find_element(By.NAME, "captchacode")
            submit_btn = driver.find_element(By.ID, "submit")
            
            captcha_img = driver.find_element(By.XPATH, "//img[contains(@src, 'captcha')]")           
            captcha_img.screenshot("current_captcha.png")
            
            print("Solving CAPTCHA...")
            predicted_code = solve_captcha("current_captcha.png")
            print(f"AI Guess: {predicted_code}")
            
            usn_box.clear()
            usn_box.send_keys(MY_USN)
            
            captcha_box.clear()
            captcha_box.send_keys(predicted_code)
            
            submit_btn.click()
            time.sleep(2) 
            
            try:
                alert = driver.switch_to.alert
                alert_text = alert.text
                if "Invalid" in alert_text or "captcha" in alert_text.lower():
                    print(f"Server rejected CAPTCHA. Retrying...")
                    alert.accept() 
                    attempts += 1
                    continue
            except NoAlertPresentException:
                pass 
                
            if "Semester" in driver.page_source or "Marks" in driver.page_source:
                print("\nSUCCESS! We are in!")
                break
            else:
                print("Did not see results table. Retrying...")
                attempts += 1

        except Exception as e:
            print(f"An error occurred: {e}")
            print("Refreshing page...")
            attempts += 1
            time.sleep(2)

    print("Scraping complete. Browser remaining open for you to view.")

    input("Press Enter to close the browser...")
    driver.quit()

if __name__ == "__main__":
    break_into_vtu()