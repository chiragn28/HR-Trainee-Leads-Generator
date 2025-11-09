from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os

# ====== CONFIG ======
YOUR_EMAIL = "yourcompany.email@domain.com"
YOUR_PASSWORD = "yourpassword"
DASHBOARD_URL = "https://dashboard.betterteam.com/login"
JOBS_PAGE_URL = "https://dashboard.betterteam.com/jobs"
DOWNLOAD_DIR = "downloads"

CHROME_DRIVER_PATH = "/path/to/chromedriver"  # change this path!

# ====================
# Set up Chrome options so downloads go to desired folder
chrome_options = webdriver.ChromeOptions()
prefs = {"download.default_directory": os.path.abspath(DOWNLOAD_DIR)}
chrome_options.add_experimental_option("prefs", prefs)
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

driver = webdriver.Chrome(CHROME_DRIVER_PATH, options=chrome_options)
wait = WebDriverWait(driver, 20)

try:
    # 1. Login
    driver.get(DASHBOARD_URL)
    wait.until(EC.presence_of_element_located((By.NAME, "email"))).send_keys(YOUR_EMAIL)
    driver.find_element(By.NAME, "password").send_keys(YOUR_PASSWORD)
    driver.find_element(By.XPATH, "//button[contains(text(), 'Login')]").click()

    # 2. Go to Jobs page
    wait.until(EC.url_contains("dashboard"))
    driver.get(JOBS_PAGE_URL)

    # 3. Find the "AI Software Engineer" tile and click it
    ai_tile = wait.until(EC.element_to_be_clickable(
        (By.XPATH, "//div[contains(., 'AI Software Engineer')]")
    ))
    ai_tile.click()
    print("✅ Clicked AI Software Engineer tile.")

    # 4. Wait for candidate/job detail page to load and click Download CSV
    csv_button = wait.until(EC.element_to_be_clickable(
        (By.XPATH, "//button[contains(., 'Download CSV') or contains(., 'CSV')]")
    ))
    csv_button.click()
    print("✅ CSV Download triggered.")

    # 5. Wait for download to finish
    time.sleep(10)  # adjust depending on internet speed

finally:
    driver.quit()
    print("Browser closed.")
