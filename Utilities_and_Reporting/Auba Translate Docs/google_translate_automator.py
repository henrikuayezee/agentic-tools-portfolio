"""
Tool: Auba Translate Docs
Category: Utilities and Reporting
Description: A component of the Auba Translate Docs tool.
"""

import os
import time
import threading
import json
import customtkinter as ctk
from tkinter import filedialog, messagebox
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# --- Configuration ---
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")
CONFIG_FILE = "config.json"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Auba Translate Automator (Stealth Mode)")
        self.geometry("700x550")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(7, weight=1)

        self.config = self.load_config()

        # UI Elements
        self.header_label = ctk.CTkLabel(self, text="Google Translate Automator (Stealth Mode)", font=ctk.CTkFont(size=20, weight="bold"))
        self.header_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # Input
        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        ctk.CTkLabel(self.input_frame, text="Input Folder:", font=ctk.CTkFont(size=12, weight="bold")).pack(side="top", anchor="w", padx=10)
        self.input_entry = ctk.CTkEntry(self.input_frame, placeholder_text="c:/path/to/documents")
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(10, 5), pady=5)
        if self.config.get("input_dir"): self.input_entry.insert(0, self.config["input_dir"])
        ctk.CTkButton(self.input_frame, text="Browse", width=80, command=self.browse_input).pack(side="right", padx=5)

        # Output
        self.output_frame = ctk.CTkFrame(self)
        self.output_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        ctk.CTkLabel(self.output_frame, text="Output Folder:", font=ctk.CTkFont(size=12, weight="bold")).pack(side="top", anchor="w", padx=10)
        self.output_entry = ctk.CTkEntry(self.output_frame, placeholder_text="c:/path/to/output")
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(10, 5), pady=5)
        if self.config.get("output_dir"): self.output_entry.insert(0, self.config["output_dir"])
        ctk.CTkButton(self.output_frame, text="Browse", width=80, command=self.browse_output).pack(side="right", padx=5)

        # Language
        self.lang_frame = ctk.CTkFrame(self)
        self.lang_frame.grid(row=3, column=0, padx=20, pady=10, sticky="ew")
        self.languages = {"English": "en", "French": "fr", "Spanish": "es", "German": "de", "Portuguese": "pt", "Italian": "it", "Dutch": "nl", "Russian": "ru", "Japanese": "ja", "Chinese": "zh-CN", "Arabic": "ar"}
        ctk.CTkLabel(self.lang_frame, text="Target Language:", font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=10)
        self.tgt_lang_combo = ctk.CTkComboBox(self.lang_frame, values=list(self.languages.keys()))
        self.tgt_lang_combo.set("English")
        self.tgt_lang_combo.pack(side="left", padx=10)

        # Settings
        self.settings_frame = ctk.CTkFrame(self)
        self.settings_frame.grid(row=4, column=0, padx=20, pady=5, sticky="ew")
        self.skip_existing_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self.settings_frame, text="Skip existing files", variable=self.skip_existing_var).pack(side="left", padx=10, pady=10)

        # Controls
        self.controls_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.controls_frame.grid(row=5, column=0, padx=20, pady=(10, 0), sticky="ew")
        self.start_btn = ctk.CTkButton(self.controls_frame, text="Start Automation", command=self.start_thread, font=ctk.CTkFont(size=14, weight="bold"), fg_color="#2ecc71")
        self.start_btn.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.stop_btn = ctk.CTkButton(self.controls_frame, text="Stop", command=self.stop_automation, font=ctk.CTkFont(size=14, weight="bold"), fg_color="#e74c3c", state="disabled")
        self.stop_btn.pack(side="right", fill="x", expand=True, padx=(5, 0))

        # Progress
        self.progress_bar = ctk.CTkProgressBar(self)
        self.progress_bar.grid(row=6, column=0, padx=20, pady=(15, 10), sticky="ew")
        self.progress_bar.set(0)

        # Log
        self.log_textbox = ctk.CTkTextbox(self, width=600, height=150)
        self.log_textbox.grid(row=7, column=0, padx=20, pady=(0, 20), sticky="nsew")
        self.log("Ready. This version uses Stealth Mode to avoid getting blocked.")

        self.running = False
        self.stop_event = threading.Event()

    def load_config(self):
        try:
            with open(CONFIG_FILE, 'r') as f: return json.load(f)
        except: return {}

    def save_config(self):
        with open(CONFIG_FILE, 'w') as f: json.dump({"input_dir": self.input_entry.get(), "output_dir": self.output_entry.get()}, f)

    def browse_input(self):
        f = filedialog.askdirectory()
        if f: self.input_entry.delete(0, "end"); self.input_entry.insert(0, f); self.save_config()

    def browse_output(self):
        f = filedialog.askdirectory()
        if f: self.output_entry.delete(0, "end"); self.output_entry.insert(0, f); self.save_config()

    def log(self, msg):
        self.log_textbox.insert("end", f"{msg}\n"); self.log_textbox.see("end")

    def stop_automation(self):
        if self.running: self.stop_event.set(); self.log("Stopping..."); self.stop_btn.configure(state="disabled")

    def start_thread(self):
        if self.running: return
        self.running = True; self.stop_event.clear()
        self.start_btn.configure(state="disabled", text="Running..."); self.stop_btn.configure(state="normal")
        threading.Thread(target=self.run_automation, daemon=True).start()

    def run_automation(self):
        input_dir = self.input_entry.get()
        output_dir = self.output_entry.get()
        target_lang = self.languages[self.tgt_lang_combo.get()]
        driver = None
        
        try:
            self.log("Launching Stealth Chrome...")

            options = uc.ChromeOptions()
            prefs = {
                "download.default_directory": os.path.abspath(output_dir),
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "safebrowsing.enabled": True,
                "plugins.always_open_pdf_externally": True
            }
            options.add_experimental_option("prefs", prefs)

            # Using undetected-chromedriver, pinned to user's Chrome version
            driver = uc.Chrome(options=options, version_main=144)

            files = [f for f in os.listdir(input_dir) if f.lower().endswith(('.pdf', '.docx', '.pptx', '.xlsx'))]
            self.log(f"Found {len(files)} files.")
            
            for i, filename in enumerate(files):
                if self.stop_event.is_set(): break
                self.progress_bar.set(i/len(files))
                
                if self.skip_existing_var.get() and os.path.exists(os.path.join(output_dir, filename)):
                    self.log(f"Skipping {filename}")
                    continue

                full_path = os.path.abspath(os.path.join(input_dir, filename))
                self.log(f"Processing: {filename}")
                
                # Navigate
                driver.get(f"https://translate.google.com/?op=docs&sl=auto&tl={target_lang}")
                
                # Wait for page load
                time.sleep(3)
                
                try:
                    # Upload
                    file_input = driver.find_element(By.XPATH, "//input[@type='file']")
                    file_input.send_keys(full_path)
                    
                    # Click Translate
                    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//button//span[text()='Translate'] | //button[contains(., 'Translate')]"))).click()
                    
                    # Wait for Download button (up to 90s)
                    start_wait = time.time()
                    dl_btn = None
                    limit_hit = False
                    
                    while time.time() - start_wait < 90:
                        if self.stop_event.is_set(): break
                        
                        # Check for limit
                        try:
                            if driver.find_elements(By.XPATH, "//*[contains(text(), \"Can't translate this file right now\")]"):
                                limit_hit = True
                                break
                        except: pass
                        
                        try:
                            btn = driver.find_element(By.XPATH, "//button//span[contains(text(), 'Download translation')] | //button[contains(., 'Download translation')]")
                            if btn.is_enabled():
                                dl_btn = btn
                                break
                        except: pass
                        time.sleep(1)
                    
                    if limit_hit:
                        self.log("Limit hit. Waiting 5m...")
                        time.sleep(300)
                        continue

                    if dl_btn:
                        self.log("Translation ready. Waiting 10s...")
                        time.sleep(10)
                        
                        dl_btn.click()
                        self.log("Download clicked...")
                        
                        # Wait for file
                        start = time.time()
                        dl_started = False
                        while time.time() - start < 15:
                            if os.path.exists(os.path.join(output_dir, filename)) or os.path.exists(os.path.join(output_dir, filename+".crdownload")):
                                dl_started = True
                                break
                            time.sleep(1)
                            
                        if dl_started:
                            # Wait finish
                            start = time.time()
                            while time.time() - start < 300:
                                if not os.path.exists(os.path.join(output_dir, filename+".crdownload")) and os.path.exists(os.path.join(output_dir, filename)):
                                     if os.path.getsize(os.path.join(output_dir, filename)) > 0:
                                         self.log(f"Success: {filename}")
                                         break
                                time.sleep(1)
                        else:
                            self.log("Download didn't start.")
                    else:
                        self.log("Timeout waiting for translation.")
                        
                except Exception as e:
                    self.log(f"Error processing {filename}: {e}")

            self.log("Done.")
            self.progress_bar.set(1.0)

        except Exception as e:
            self.log(f"Error: {e}")
        finally:
            self.running = False
            self.start_btn.configure(state="normal", text="Start Automation")
            self.stop_btn.configure(state="disabled")
            if driver: driver.quit()

if __name__ == "__main__":
    app = App()
    app.mainloop()
