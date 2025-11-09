import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd

class BetterTeamScraper:
    def __init__(self, email, password):
        self.email = email
        self.password = password
        self.dashboard_url = "https://dashboard.betterteam.com/login"
        self.jobs_page_url = "https://dashboard.betterteam.com/jobs"
        self.driver = None
        self.wait = None
        
        self._setup_driver()
    
    def _setup_driver(self):
        """Setup Chrome driver with options"""
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Run in background
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        
        # Use webdriver-manager to handle ChromeDriver installation
        try:
            self.driver = webdriver.Chrome(
                service=webdriver.chrome.service.Service(ChromeDriverManager().install()),
                options=chrome_options
            )
            self.wait = WebDriverWait(self.driver, 20)
        except Exception as e:
            print(f"Failed to setup Chrome driver: {e}")
            raise
    
    def login(self):
        """Login to BetterTeam dashboard"""
        try:
            self.driver.get(self.dashboard_url)
            
            # Wait for and fill email
            email_field = self.wait.until(EC.presence_of_element_located((By.NAME, "email")))
            email_field.send_keys(self.email)
            
            # Fill password
            password_field = self.driver.find_element(By.NAME, "password")
            password_field.send_keys(self.password)
            
            # Click login button
            login_button = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Login')]")
            login_button.click()
            
            # Wait for successful login
            self.wait.until(EC.url_contains("dashboard"))
            print("✅ Successfully logged into BetterTeam")
            
        except Exception as e:
            print(f"Login failed: {e}")
            raise
    
    def navigate_to_jobs(self):
        """Navigate to jobs page"""
        try:
            self.driver.get(self.jobs_page_url)
            time.sleep(2)
            print("✅ Navigated to jobs page")
        except Exception as e:
            print(f"Failed to navigate to jobs page: {e}")
            raise
    
    def scrape_candidates(self):
        """Scrape candidate data from BetterTeam"""
        candidates_data = []
        
        try:
            # Login first
            self.login()
            
            # Navigate to jobs
            self.navigate_to_jobs()
            
            # Look for AI Software Engineer job posting
            try:
                ai_job_tile = self.wait.until(EC.element_to_be_clickable(
                    (By.XPATH, "//div[contains(., 'AI Software Engineer') or contains(., 'Software Engineer')]")
                ))
                ai_job_tile.click()
                print("✅ Found and clicked on job tile")
            except Exception as e:
                print(f"Could not find AI Software Engineer job: {e}")
                # Try to find any job tile
                try:
                    first_job = self.wait.until(EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, "[data-testid='job-tile'], .job-tile, .job-card")
                    ))
                    first_job.click()
                    print("✅ Clicked on first available job")
                except Exception as e2:
                    print(f"Could not find any job tiles: {e2}")
                    return candidates_data
            
            # Wait for candidates page to load
            time.sleep(3)
            
            # Try to download CSV first
            try:
                csv_button = self.wait.until(EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(., 'Download CSV') or contains(., 'CSV') or contains(., 'Export')]")
                ))
                csv_button.click()
                print("✅ CSV download initiated")
                time.sleep(5)  # Wait for download
                
                # Try to find and read the downloaded CSV
                # This would require configuring download directory
                # For now, we'll scrape data directly
                
            except Exception as e:
                print(f"CSV download failed, trying direct scraping: {e}")
            
            # Scrape candidate data directly from the page
            candidates_data = self._scrape_candidates_from_page()
            
        except Exception as e:
            print(f"Scraping failed: {e}")
            raise
        
        return candidates_data
    
    def _scrape_candidates_from_page(self):
        """Scrape candidate data directly from the webpage"""
        candidates = []
        
        try:
            # Wait for candidate elements to load
            time.sleep(3)
            
            # Try different selectors for candidate cards/rows
            selectors = [
                ".candidate-card",
                ".candidate-row", 
                "[data-testid='candidate-item']",
                ".applicant-card",
                ".applicant-row"
            ]
            
            candidate_elements = []
            for selector in selectors:
                try:
                    candidate_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if candidate_elements:
                        print(f"Found {len(candidate_elements)} candidates using selector: {selector}")
                        break
                except:
                    continue
            
            if not candidate_elements:
                # Try table rows as fallback
                try:
                    table_rows = self.driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
                    if table_rows:
                        candidate_elements = table_rows
                        print(f"Found {len(candidate_elements)} candidates in table format")
                except:
                    pass
            
            # Extract data from candidate elements
            for element in candidate_elements:
                try:
                    candidate_data = self._extract_candidate_data(element)
                    if candidate_data and candidate_data.get('email'):
                        candidates.append(candidate_data)
                except Exception as e:
                    print(f"Failed to extract data from candidate element: {e}")
                    continue
            
            print(f"✅ Successfully scraped {len(candidates)} candidates")
            
        except Exception as e:
            print(f"Direct scraping failed: {e}")
        
        return candidates
    
    def _extract_candidate_data(self, element):
        """Extract candidate data from a single element"""
        candidate = {}
        
        try:
            # Try to extract name
            name_selectors = [
                ".candidate-name", ".name", "[data-testid='candidate-name']",
                "h3", "h4", ".applicant-name"
            ]
            name = self._find_text_by_selectors(element, name_selectors)
            if name:
                candidate['name'] = name
            
            # Try to extract email
            email_selectors = [
                ".candidate-email", ".email", "[data-testid='candidate-email']",
                "a[href^='mailto:']", ".applicant-email"
            ]
            email = self._find_text_by_selectors(element, email_selectors)
            if not email:
                # Look for email in href attribute
                try:
                    email_link = element.find_element(By.CSS_SELECTOR, "a[href^='mailto:']")
                    email = email_link.get_attribute('href').replace('mailto:', '')
                except:
                    pass
            
            if email:
                candidate['email'] = email
            
            # Try to extract phone
            phone_selectors = [
                ".candidate-phone", ".phone", "[data-testid='candidate-phone']",
                ".applicant-phone"
            ]
            phone = self._find_text_by_selectors(element, phone_selectors)
            if phone:
                candidate['phone'] = phone
            
            # Try to extract resume URL
            try:
                resume_link = element.find_element(By.CSS_SELECTOR, "a[href*='resume'], a[href*='cv'], a[href*='.pdf']")
                candidate['resume_url'] = resume_link.get_attribute('href')
            except:
                pass
            
            # Try to extract record URL
            try:
                view_link = element.find_element(By.CSS_SELECTOR, "a[href*='candidates/']")
                candidate['record_url'] = view_link.get_attribute('href')
            except:
                pass
            
        except Exception as e:
            print(f"Error extracting candidate data: {e}")
        
        return candidate
    
    def _find_text_by_selectors(self, element, selectors):
        """Try multiple selectors to find text content"""
        for selector in selectors:
            try:
                sub_element = element.find_element(By.CSS_SELECTOR, selector)
                text = sub_element.text.strip()
                if text:
                    return text
            except:
                continue
        return None
    
    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()
            print("✅ Browser closed")
