# VTU Results Auto-Scraper

 Automated GUI application built in Python that automatically fetches and saves VTU semester results for an entire batch of students as PDF files.

## Features

* **Automated Captcha Solving**:EasyOCR + PyTorch + OpenCV that automatically reads and solves the VTU captcha without any human intervention.
* **Batch Processing**: Enter a USN prefix (e.g., `4DM25CD`) and a range (e.g., `1` to `50`), and the app will automatically fetch results for the entire batch.
* **Auto PDF Generation**: Seamlessly saves the result pages directly as formatted PDF files into a local `VTU_Results` directory.
* **Manual Fallback Mode**: If the model struggles with a highly distorted captcha, a manual mode allows you to quickly type it in via a popup window while the browser stays fully automated.


## Installation

### Standalone Windows Installer
If you have downloaded the `.exe` installer (generated via `setupScript.iss`), simply run the installer, follow the prompts, and launch the application from your Start Menu or Desktop shortcut. 


## How to Use

1. **Launch the Application**: Open `VTU_Results_Parser.exe`. Wait for the "OCR Engine Ready" prompt if using Auto-solve.
2. **Target URL**: The default VTU results PHP link is pre-filled. 
3. **Set USN Range**:
   * **Prefix**: The constant part of the USN (e.g., `4DM25CD`).
   * **Start Number**: The starting sequence (e.g., `1` for `001`).
   * **End Number**: The ending sequence (e.g., `60` for `060`).
4. **Select Mode**: 
   * `Auto-Solve` (Uses AI to bypass captcha.
   * `Manual Entry` (Prompts you with an image popup to type the captcha for each student).
5. **Start Scraping**: Click **START SCRAPING**. The application will launch a browser instance in the background and begin downloading.
6. **View Results**: Check the dynamically generated `VTU_Results/` folder in the same directory as the app to view the saved PDF files!

## Disclaimer

This tool is created for educational purposes and internal batch tracking. Please do not use this to overwhelm or DDOS the university servers. Use responsibly with reasonable batch sizes.
