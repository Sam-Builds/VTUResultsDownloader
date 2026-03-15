import os
import sys
import time
import base64
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import ssl
os.environ['WDM_SSL_VERIFY'] = '0'
ssl._create_default_https_context = ssl._create_unverified_context
reader = None
USE_GPU = False


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def initialize_ocr():
    global reader, USE_GPU
    try:
        import torch
        import easyocr
        
        USE_GPU = torch.cuda.is_available()
        
        local_model_path = resource_path('model')
        
        reader = easyocr.Reader(
            ['en'], 
            gpu=USE_GPU, 
            model_storage_directory=local_model_path, 
            download_enabled=False 
        )
        print("OCR Engine Ready.")
    except Exception as e:
        import traceback
        with open("ocr_crash.txt", "w") as f:
            f.write(traceback.format_exc())
        print(f"OCR Engine failed to initialize: {e}")
        reader = "ERROR"

def solve_captcha(img_path):
    import cv2
    global reader
    if reader is None:
        initialize_ocr()
        
    img = cv2.imread(img_path)
    if img is None: return ""
        
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    adjusted = cv2.convertScaleAbs(gray, alpha=0.3, beta=33)
    _, cleaned = cv2.threshold(adjusted, 65, 255, cv2.THRESH_BINARY)

    results = reader.readtext(
        cleaned, detail=0, 
        allowlist='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
        paragraph=False, min_size=20, contrast_ths=0.1, slope_ths=0.5,     
        adjust_contrast=0.5, text_threshold=0.8, link_threshold=0.1, add_margin=0.1        
    )
    
    prediction = "".join(results).replace(" ", "").strip()
    if len(prediction) > 6:
        prediction = prediction[:6]
    return prediction

def save_as_pdf(driver, usn):
    if not os.path.exists("VTU_Results"):
        os.makedirs("VTU_Results")
        
    print_options = {
        'landscape': False,
        'displayHeaderFooter': False,
        'printBackground': True,
        'preferCSSPageSize': True,
    }
    pdf_data = driver.execute_cdp_cmd("Page.printToPDF", print_options)
    
    file_path = f"VTU_Results/{usn}.pdf"
    with open(file_path, "wb") as f:
        f.write(base64.b64decode(pdf_data['data']))
    return file_path

def scraper_worker(usn_list, mode, target_url, gui_app):
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import NoAlertPresentException
    from selenium.webdriver.chrome.service import Service as ChromeService
    from webdriver_manager.chrome import ChromeDriverManager
    from selenium.webdriver.edge.service import Service as EdgeService
    from webdriver_manager.microsoft import EdgeChromiumDriverManager

    if mode == "Auto":
        if reader is None:
            gui_app.update_status("Loading AI Engine...")
            while reader is None:
                time.sleep(0.5)
        
        if reader == "ERROR":
            gui_app.update_log("OCR Engine failed to initialize! Check missing PyInstaller imports (e.g. torch, cv2).")
            gui_app.update_status("AI Engine Error.")
            gui_app.root.after(0, gui_app.reset_gui_state)
            return

    gui_app.update_status("Setting up browser...")
    try:
        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service)
    except Exception as e:
        gui_app.update_log(f"Browser launch failed: {e}")
        gui_app.update_status("Browser Error.")
        gui_app.root.after(0, gui_app.reset_gui_state)
        return
        
    for usn in usn_list:
        if gui_app.cancel_flag:
            break 

        gui_app.update_status(f"Processing: {usn}")
        attempts = 1
        success = False
        
        while not success:
            if gui_app.cancel_flag:
                break 

            gui_app.update_log(f"[{usn}] Attempt {attempts}...")
            driver.get(target_url)
            
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//img[contains(@src, 'captcha')]"))
                )
                
                usn_box = driver.find_element(By.NAME, "lns") 
                captcha_box = driver.find_element(By.NAME, "captchacode")
                submit_btn = driver.find_element(By.ID, "submit")
                captcha_img = driver.find_element(By.XPATH, "//img[contains(@src, 'captcha')]")
                
                captcha_path = "current_captcha.png"
                captcha_img.screenshot(captcha_path)
                
                if mode == "Auto":
                    predicted_code = solve_captcha(captcha_path)
                    gui_app.update_log(f"[{usn}] Automatic Guess: {predicted_code}")
                else:
                    predicted_code = gui_app.request_manual_captcha(captcha_path)
                    if predicted_code is None:
                        break

                usn_box.clear()
                usn_box.send_keys(usn)
                captcha_box.clear()
                captcha_box.send_keys(predicted_code)
                submit_btn.click()
                time.sleep(1.5)
                
                try:
                    alert = driver.switch_to.alert
                    alert_text = alert.text
                    alert.accept()
                    
                    if "Invalid" in alert_text or "captcha" in alert_text.lower():
                        gui_app.update_log(f"[{usn}] Captcha Failed. Retrying...")
                        attempts += 1
                        continue
                    elif "found" in alert_text.lower() or "exist" in alert_text.lower():
                        gui_app.update_log(f"[{usn}] Server says: No Results Found. Skipping.")
                        success = True 
                        continue
                except NoAlertPresentException:
                    pass 
                
                if "Semester" in driver.page_source or "phide" in driver.page_source:
                    gui_app.update_log(f"[{usn}] Login Success! Saving PDF...")
                    saved_path = save_as_pdf(driver, usn)
                    gui_app.update_log(f"[{usn}] Saved: {saved_path}")
                    success = True
                else:
                    gui_app.update_log(f"[{usn}] Unrecognized page state. Retrying...")
                    attempts += 1

            except Exception as e:
                gui_app.update_log(f"Error on {usn}: {str(e)}")
                time.sleep(2)
                attempts += 1

    if gui_app.cancel_flag:
        gui_app.update_log("Scraping Terminated by User.")
        gui_app.update_status("Cancelled.")
    else:
        gui_app.update_status("All USNs processed!")
        gui_app.update_log("Scraping complete. Check the 'VTU_Results' folder.")
        messagebox.showinfo("Done", "Scraping complete. Check the 'VTU_Results' folder.")
    
    driver.quit()
    gui_app.root.after(0, gui_app.reset_gui_state)

class VTUScraperGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("VTU Auto-Scraper")
        self.root.geometry("500x400")
        self.root.configure(bg="#f5f7fa")
        self.root.resizable(False, False)
        
        self.root.update_idletasks()
        width = 500
        height = 580
        x = (self.root.winfo_screenwidth() - width) // 2
        y = (self.root.winfo_screenheight() - height) // 2
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        
        self.BG = "#f5f7fa"
        self.CARD = "#ffffff"
        self.ACCENT = "#1a73e8"
        self.ACCENT_DK = "#1558b0"
        self.ACCENT_PALE = "#e8f0fe"
        self.T_DARK = "#202124"
        self.T_MID = "#5f6368"
        self.T_LIGHT = "#9aa0a6"
        self.BORDER_CLR = "#dadce0"
        self.OK_CLR = "#1e8e3e"
        self.ERR_CLR = "#d93025"
        
        self.F_TITLE = ("Segoe UI", 14, "bold")
        self.F_HEAD = ("Segoe UI", 11, "bold")
        self.F_BODY = ("Segoe UI", 10)
        self.F_SMALL = ("Segoe UI", 9)
        self.F_LOG = ("Consolas", 9)
        
        self.cancel_flag = False
        self.manual_popup = None
        
        self._build_ui()

    def _build_ui(self):
        header = tk.Frame(self.root, bg=self.ACCENT, height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(
            header, 
            text="VTU Auto-Scraper",
            font=self.F_TITLE,
            bg=self.ACCENT,
            fg="white"
        ).pack(side="left", padx=20, pady=12)
        
        main = tk.Frame(self.root, bg=self.BG)
        main.pack(fill="both", expand=True, padx=20, pady=16)
        
        url_frame = tk.Frame(main, bg=self.CARD, highlightbackground=self.BORDER_CLR, highlightthickness=1)
        url_frame.pack(fill="x", pady=(0, 12))
        
        tk.Label(
            url_frame,
            text="Target Website URL",
            font=self.F_HEAD,
            bg=self.CARD,
            fg=self.T_DARK,
            anchor="w"
        ).pack(anchor="w", padx=12, pady=(8, 4))
        
        self.url_entry = ttk.Entry(url_frame, font=self.F_BODY)
        self.url_entry.insert(0, "https://results.vtu.ac.in/D25J26Ecbcs/index.php")
        self.url_entry.pack(fill="x", padx=12, pady=(0, 10))
        
        range_frame = tk.Frame(main, bg=self.CARD, highlightbackground=self.BORDER_CLR, highlightthickness=1)
        range_frame.pack(fill="x", pady=(0, 12))
        
        tk.Label(
            range_frame,
            text="USN Target Range",
            font=self.F_HEAD,
            bg=self.CARD,
            fg=self.T_DARK,
            anchor="w"
        ).pack(anchor="w", padx=12, pady=(8, 6))
        
        prefix_row = tk.Frame(range_frame, bg=self.CARD)
        prefix_row.pack(fill="x", padx=12, pady=(0, 8))
        
        tk.Label(
            prefix_row,
            text="Prefix (e.g., 4DM25CD):",
            font=self.F_SMALL,
            bg=self.CARD,
            fg=self.T_MID,
            width=18,
            anchor="w"
        ).pack(side="left")
        
        self.prefix_entry = ttk.Entry(prefix_row, font=self.F_BODY, width=20)
        self.prefix_entry.insert(0, "4DM25CD")
        self.prefix_entry.pack(side="left", padx=(8, 0))
        
        start_row = tk.Frame(range_frame, bg=self.CARD)
        start_row.pack(fill="x", padx=12, pady=(0, 8))
        
        tk.Label(
            start_row,
            text="Start Number (e.g., 1):",
            font=self.F_SMALL,
            bg=self.CARD,
            fg=self.T_MID,
            width=18,
            anchor="w"
        ).pack(side="left")
        
        self.start_entry = ttk.Entry(start_row, font=self.F_BODY, width=20)
        self.start_entry.insert(0, "1")
        self.start_entry.pack(side="left", padx=(8, 0))
        
        end_row = tk.Frame(range_frame, bg=self.CARD)
        end_row.pack(fill="x", padx=12, pady=(0, 10))
        
        tk.Label(
            end_row,
            text="End Number (e.g., 50):",
            font=self.F_SMALL,
            bg=self.CARD,
            fg=self.T_MID,
            width=18,
            anchor="w"
        ).pack(side="left")
        
        self.end_entry = ttk.Entry(end_row, font=self.F_BODY, width=20)
        self.end_entry.insert(0, "10")
        self.end_entry.pack(side="left", padx=(8, 0))
        
        mode_frame = tk.Frame(main, bg=self.CARD, highlightbackground=self.BORDER_CLR, highlightthickness=1)
        mode_frame.pack(fill="x", pady=(0, 16))
        
        tk.Label(
            mode_frame,
            text="Captcha Mode",
            font=self.F_HEAD,
            bg=self.CARD,
            fg=self.T_DARK,
            anchor="w"
        ).pack(anchor="w", padx=12, pady=(8, 6))
        
        mode_options = tk.Frame(mode_frame, bg=self.CARD)
        mode_options.pack(anchor="w", padx=12, pady=(0, 10))
        
        self.mode_var = tk.StringVar(master=self.root, value="Auto")
        auto_frame = tk.Frame(mode_options, bg=self.CARD)
        auto_frame.pack(side="left", padx=(0, 20))

        auto_radio = tk.Radiobutton(
            auto_frame,
            text="Auto-Solve",
            variable=self.mode_var,
            value="Auto",
            font=self.F_BODY,
            bg=self.CARD,
            fg=self.T_DARK,
            activebackground=self.CARD,
            selectcolor=self.CARD,
            highlightbackground=self.BORDER_CLR,
            indicatoron=1
        )
        auto_radio.pack(side="left")

        manual_frame = tk.Frame(mode_options, bg=self.CARD)
        manual_frame.pack(side="left")

        manual_radio = tk.Radiobutton(
            manual_frame,
            text="Manual Entry",
            variable=self.mode_var,
            value="MANUAL",
            font=self.F_BODY,
            bg=self.CARD,
            fg=self.T_DARK,
            activebackground=self.CARD,
            selectcolor=self.CARD,
            highlightbackground=self.BORDER_CLR,
            indicatoron=1
        )
        manual_radio.pack(side="left")
        btn_frame = tk.Frame(main, bg=self.BG)
        btn_frame.pack(fill="x", pady=(0, 12))
        
        self.start_btn = tk.Button(
            btn_frame,
            text="START SCRAPING",
            font=("Segoe UI", 11, "bold"),
            bg=self.ACCENT,
            fg="white",
            activebackground=self.ACCENT_DK,
            activeforeground="white",
            bd=0,
            padx=20,
            pady=10,
            relief="flat",
            cursor="hand2",
            command=self.start_scraping
        )
        self.start_btn.pack(side="left", expand=True, fill="x", padx=(0, 6))
        
        self.cancel_btn = tk.Button(
            btn_frame,
            text="CANCEL",
            font=("Segoe UI", 11, "bold"),
            bg=self.T_LIGHT,
            fg="white",
            activebackground=self.ERR_CLR,
            activeforeground="white",
            bd=0,
            padx=20,
            pady=10,
            relief="flat",
            cursor="hand2",
            state="disabled",
            command=self.trigger_cancel
        )
        self.cancel_btn.pack(side="right", expand=True, fill="x", padx=(6, 0))
        
        self.status_lbl = tk.Label(
            main,
            text="Status: Ready",
            font=self.F_BODY,
            bg=self.BG,
            fg=self.T_MID,
            anchor="w"
        )
        self.status_lbl.pack(fill="x", pady=(0, 8))
        
        log_outer = tk.Frame(
            main,
            bg=self.CARD,
            highlightbackground=self.BORDER_CLR,
            highlightthickness=1
        )
        log_outer.pack(fill="both", expand=True)
        
        self.log_area = tk.Text(
            log_outer,
            height=10,
            font=self.F_LOG,
            bg=self.CARD,
            fg=self.T_DARK,
            bd=0,
            wrap="word",
            state="disabled",
            cursor="arrow",
            selectbackground=self.ACCENT_PALE
        )
        scrollbar = ttk.Scrollbar(log_outer, command=self.log_area.yview)
        self.log_area.configure(yscrollcommand=scrollbar.set)
        
        self.log_area.pack(side="left", fill="both", expand=True, padx=8, pady=6)
        scrollbar.pack(side="right", fill="y")
        
        self.log_area.tag_configure("ok", foreground=self.OK_CLR)
        self.log_area.tag_configure("err", foreground=self.ERR_CLR)
        self.log_area.tag_configure("warn", foreground="#f9ab00")
        self.log_area.tag_configure("info", foreground=self.T_MID)

    def update_status(self, text):
        self.status_lbl.config(text=f"Status: {text}")
        self.root.update_idletasks()

    def update_log(self, text):
        self.log_area.configure(state="normal")
        if "Error" in text or "Failed" in text:
            tag = "err"
        elif "Success" in text or "Saved" in text:
            tag = "ok"
        else:
            tag = "info"
        
        self.log_area.insert("end", text + "\n", tag)
        self.log_area.see("end")
        self.log_area.configure(state="disabled")
        self.root.update_idletasks()

    def start_scraping(self):
        mode = self.mode_var.get()
        print(f"Selected mode: {mode}")
        target_url = self.url_entry.get().strip()
        if not target_url:
            messagebox.showerror("Error", "Please enter a valid Target Website URL.")
            return
        prefix = self.prefix_entry.get().strip()
        try:
            start_num = int(self.start_entry.get().strip())
            end_num = int(self.end_entry.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Start and End must be numbers.")
            return
        usn_list = [f"{prefix}{str(i).zfill(3)}" for i in range(start_num, end_num + 1)]
        mode = self.mode_var.get()
        self.cancel_flag = False
        self.start_btn.config(state="disabled", bg=self.T_LIGHT)
        self.cancel_btn.config(state="normal", bg=self.ERR_CLR)
        
        self.log_area.configure(state="normal")
        self.log_area.delete(1.0, tk.END)
        self.log_area.configure(state="disabled")
        
        threading.Thread(target=scraper_worker, args=(usn_list, mode, target_url, self), daemon=True).start()

    def trigger_cancel(self):
        self.cancel_flag = True
        self.update_status("Cancelling...")
        self.cancel_btn.config(state="disabled", bg=self.T_LIGHT)
        if self.waiting_for_manual:
            self.waiting_for_manual = False

    def reset_gui_state(self):
        self.start_btn.config(state="normal", bg=self.ACCENT)
        self.cancel_btn.config(state="disabled", bg=self.T_LIGHT)
        if self.manual_popup is not None and self.manual_popup.winfo_exists():
            self.manual_popup.destroy()
            self.manual_popup = None

    def request_manual_captcha(self, img_path):
        self.manual_captcha_result = None
        self.waiting_for_manual = True
        self.root.after(0, lambda: self._update_or_create_popup(img_path))
        while self.waiting_for_manual:
            if self.cancel_flag: return None
            time.sleep(0.1)
        return self.manual_captcha_result




    def _update_or_create_popup(self, img_path):
        img = Image.open(img_path)
        img = img.resize((150, 50), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        
        if self.manual_popup is None or not self.manual_popup.winfo_exists():
            self.manual_popup = tk.Toplevel(self.root)
            self.manual_popup.title("Manual Captcha")
            self.manual_popup.configure(bg=self.CARD)
            self.manual_popup.resizable(False, False)
            self.manual_popup.attributes("-topmost", True)

            
            self.manual_popup.update_idletasks()
            width, height = 300, 250
            x = (self.manual_popup.winfo_screenwidth() - width) // 2
            y = (self.manual_popup.winfo_screenheight() - height) // 2
            self.manual_popup.geometry(f"{width}x{height}+{x}+{y}")
            

            tk.Label(
                self.manual_popup,
                text="Enter Captcha Code",
                font=self.F_HEAD,
                bg=self.CARD,
                fg=self.T_DARK
            ).pack(pady=(15, 10))
            
            self.manual_img_lbl = tk.Label(self.manual_popup, bg=self.CARD, image=photo)
            self.manual_img_lbl.image = photo
            self.manual_img_lbl.pack(pady=5)
            
            self.manual_entry = ttk.Entry(
                self.manual_popup,
                font=("Segoe UI", 14),
                justify="center",
                width=10
            )
            self.manual_entry.pack(pady=10)
            
            def on_submit(event=None):
                self.manual_captcha_result = self.manual_entry.get().strip()
                self.waiting_for_manual = False
            
            self.manual_popup.bind('<Return>', on_submit)
            
            submit_btn = tk.Button(
                self.manual_popup,
                text="Submit (Enter)",
                font=self.F_BODY,
                bg=self.ACCENT,
                fg="white",
                activebackground=self.ACCENT_DK,
                activeforeground="white",
                bd=0,
                padx=20,
                pady=6,
                relief="flat",
                cursor="hand2",
                command=on_submit
            )
            submit_btn.pack(pady=5)
            
            def on_close():
                self.trigger_cancel()
                self.manual_popup.destroy()
            
            self.manual_popup.protocol("WM_DELETE_WINDOW", on_close)
            
        else:
            self.manual_img_lbl.config(image=photo)
            self.manual_img_lbl.image = photo
            self.manual_entry.delete(0, tk.END)
            self.manual_popup.lift()
        
        self.manual_entry.focus_set()


if __name__ == "__main__":
    root = tk.Tk()
    
    try:
        icon_path = resource_path("bypass.png")
        icon_img = tk.PhotoImage(file=icon_path)
        root.iconphoto(True, icon_img)
    except Exception as e:
        print(f"Could not load icon: {e}")

    root.withdraw()
    splash = tk.Toplevel(root)
    splash.title("Starting")
    splash.geometry("300x120")
    splash.overrideredirect(True)
    
    splash.configure(bg="#f5f7fa")
    
    screen_width = splash.winfo_screenwidth()
    screen_height = splash.winfo_screenheight()
    x = (screen_width // 2) - (300 // 2)
    y = (screen_height // 2) - (120 // 2)
    splash.geometry(f"300x120+{x}+{y}")

    tk.Label(
        splash, 
        text="VTU AUTO-SCRAPER", 
        font=("Segoe UI", 14, "bold"),
        bg="#f5f7fa",
        fg="#1a73e8"
    ).pack(pady=20)
    
    tk.Label(
        splash, 
        text="Initializing components...", 
        font=("Segoe UI", 10),
        bg="#f5f7fa",
        fg="#5f6368"
    ).pack()
    
    splash.update()

    app = VTUScraperGUI(root)

    threading.Thread(target=initialize_ocr, daemon=True).start()

    splash.after(800, lambda: [splash.destroy(), root.deiconify()])
    
    root.mainloop()