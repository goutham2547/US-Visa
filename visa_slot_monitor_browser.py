#!/usr/bin/env python3
"""
US Visa Scheduling Monitor with Browser Automation
Handles login with manual CAPTCHA solving, then automates slot checking
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import logging
import json
from bs4 import BeautifulSoup

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('visa_monitor.log'),
        logging.StreamHandler()
    ]
)

class VisaSlotMonitorBrowser:
    def __init__(self, config):
        """
        Initialize the monitor with configuration
        
        Args:
            config (dict): Configuration including login and email settings
        """
        self.config = config
        self.login_config = config.get('login_settings', {})
        self.email_config = config.get('email_settings', {})
        self.monitoring_config = config.get('monitoring_settings', {})
        
        self.base_url = "https://www.usvisascheduling.com"
        self.schedule_url = f"{self.base_url}/en-US/ofc-schedule/"
        self.notified_slots = set()
        self.driver = None
        
    def setup_driver(self):
        """Setup Chrome driver with appropriate options"""
        try:
            chrome_options = Options()
            
            # Don't run headless - we need to see the CAPTCHA
            # chrome_options.add_argument('--headless')  # Commented out for CAPTCHA
            
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Set a realistic user agent
            chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.maximize_window()
            
            # Remove webdriver flag
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            logging.info("Chrome driver initialized successfully")
            return True
            
        except Exception as e:
            logging.error(f"Error setting up Chrome driver: {e}")
            logging.error("Make sure Chrome and ChromeDriver are installed")
            return False
    
    def manual_login(self):
        """
        Handle login with manual CAPTCHA solving
        Returns True if login successful
        """
        try:
            logging.info("Opening login page...")
            self.driver.get(self.base_url)
            
            print("\n" + "="*60)
            print("MANUAL LOGIN REQUIRED")
            print("="*60)
            print("\nA browser window has opened.")
            print("\nPlease complete the following steps:")
            print("1. Enter username: {}".format(self.login_config.get('username', 'YOUR_USERNAME')))
            print("2. Enter password: [hidden]")
            print("3. Solve the CAPTCHA")
            print("4. Click Login/Submit")
            print("\nWaiting for you to complete login...")
            print("(The script will automatically detect when you're logged in)")
            print("="*60 + "\n")
            
            # Wait for login to complete by checking for a successful redirect or dashboard element
            # Adjust these selectors based on actual post-login page
            max_wait_time = 300  # 5 minutes for user to login
            start_time = time.time()
            
            logged_in = False
            while time.time() - start_time < max_wait_time:
                try:
                    # Check if we're redirected to dashboard or schedule page
                    current_url = self.driver.current_url
                    
                    # Multiple ways to detect successful login
                    if any(indicator in current_url.lower() for indicator in ['dashboard', 'schedule', 'home', 'appointment']):
                        logged_in = True
                        break
                    
                    # Try to find elements that only appear when logged in
                    try:
                        # Look for logout button or user menu
                        logout_element = self.driver.find_element(By.XPATH, 
                            "//*[contains(text(), 'Logout') or contains(text(), 'Sign Out') or contains(@class, 'user-menu')]")
                        if logout_element:
                            logged_in = True
                            break
                    except NoSuchElementException:
                        pass
                    
                    time.sleep(2)
                    
                except Exception as e:
                    time.sleep(2)
                    continue
            
            if logged_in:
                print("\n" + "="*60)
                print("✓ LOGIN SUCCESSFUL!")
                print("="*60)
                logging.info("Login successful - starting automated monitoring")
                return True
            else:
                print("\n" + "="*60)
                print("✗ LOGIN TIMEOUT")
                print("="*60)
                print("Login took too long or failed. Please try again.")
                logging.error("Login timeout - user did not complete login in time")
                return False
                
        except Exception as e:
            logging.error(f"Error during login: {e}")
            return False
    
    def get_ofc_posts(self):
        """Fetch all OFC post locations"""
        try:
            logging.info("Fetching OFC posts...")
            self.driver.get(self.schedule_url)
            time.sleep(3)
            
            # Get page source and parse with BeautifulSoup
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            ofc_posts = []
            
            # Method 1: Look for dropdown/select elements
            try:
                select_elements = self.driver.find_elements(By.TAG_NAME, 'select')
                for select in select_elements:
                    options = select.find_elements(By.TAG_NAME, 'option')
                    for option in options:
                        value = option.get_attribute('value')
                        text = option.text.strip()
                        if value and value != '' and text:
                            ofc_posts.append({
                                'name': text,
                                'value': value,
                                'element': option
                            })
            except Exception as e:
                logging.debug(f"No dropdown found: {e}")
            
            # Method 2: Look for location links
            if not ofc_posts:
                links = self.driver.find_elements(By.TAG_NAME, 'a')
                for link in links:
                    href = link.get_attribute('href')
                    text = link.text.strip()
                    if href and text and ('location' in href.lower() or 'ofc' in text.lower()):
                        ofc_posts.append({
                            'name': text,
                            'value': href,
                            'element': link
                        })
            
            # Method 3: Parse from page source
            if not ofc_posts:
                select_elements = soup.find_all('select')
                for select in select_elements:
                    options = select.find_all('option')
                    for option in options:
                        value = option.get('value')
                        text = option.text.strip()
                        if value and value != '' and text:
                            ofc_posts.append({
                                'name': text,
                                'value': value,
                                'element': None
                            })
            
            logging.info(f"Found {len(ofc_posts)} OFC posts")
            return ofc_posts
            
        except Exception as e:
            logging.error(f"Error fetching OFC posts: {e}")
            return []
    
    def check_slots_for_post(self, post):
        """
        Check if slots are available for a specific OFC post
        
        Args:
            post (dict): Dictionary with post information
            
        Returns:
            dict: Information about available slots or None
        """
        try:
            logging.info(f"Checking slots for: {post['name']}")
            
            # Navigate to the post's page
            if post['value'].startswith('http'):
                self.driver.get(post['value'])
            else:
                # If it's a dropdown, select it
                if post.get('element'):
                    post['element'].click()
                    time.sleep(2)
                else:
                    url = f"{self.base_url}{post['value']}"
                    self.driver.get(url)
            
            time.sleep(3)  # Wait for page to load
            
            # Get page content
            page_source = self.driver.page_source.lower()
            
            # Check for availability indicators
            has_slots = False
            slot_info = []
            
            # Negative indicators (no slots)
            if any(indicator in page_source for indicator in [
                'no appointments available',
                'no slots available',
                'no available dates',
                'currently unavailable'
            ]):
                has_slots = False
            
            # Positive indicators (slots available)
            elif any(indicator in page_source for indicator in [
                'available date',
                'select date',
                'book appointment',
                'available slot'
            ]):
                has_slots = True
                
                # Try to find date picker or calendar
                try:
                    date_elements = self.driver.find_elements(By.CSS_SELECTOR, 
                        'input[type="date"], .calendar, .date-picker, .available-date')
                    if date_elements:
                        slot_info.append(f"Found {len(date_elements)} date selection elements")
                except:
                    pass
                
                # Look for specific date mentions
                soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                date_texts = soup.find_all(text=lambda t: t and any(month in str(t).lower() 
                    for month in ['january', 'february', 'march', 'april', 'may', 'june', 
                                 'july', 'august', 'september', 'october', 'november', 'december']))
                if date_texts:
                    slot_info.extend([str(t)[:100] for t in date_texts[:3]])
            
            if has_slots:
                current_url = self.driver.current_url
                return {
                    'post_name': post['name'],
                    'url': current_url,
                    'slot_info': slot_info,
                    'checked_at': datetime.now().isoformat()
                }
            
            return None
            
        except Exception as e:
            logging.error(f"Error checking slots for {post['name']}: {e}")
            return None
    
    def send_email_notification(self, available_slots):
        """
        Send email notification about available slots
        
        Args:
            available_slots (list): List of dictionaries with slot information
        """
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f'🎯 US Visa Slots Available - {len(available_slots)} Location(s)!'
            msg['From'] = self.email_config['sender_email']
            msg['To'] = self.email_config['recipient_email']
            
            # Create email body
            text_body = "US Visa Appointment Slots Available!\n\n"
            html_body = "<html><body><h2 style='color: #4CAF50;'>🎯 US Visa Appointment Slots Available!</h2>"
            
            for slot in available_slots:
                text_body += f"\n{'='*50}\n"
                text_body += f"Location: {slot['post_name']}\n"
                text_body += f"URL: {slot['url']}\n"
                text_body += f"Checked at: {slot['checked_at']}\n"
                if slot.get('slot_info'):
                    text_body += f"Details: {', '.join(slot['slot_info'][:3])}\n"
                text_body += f"{'='*50}\n"
                
                html_body += f"<div style='margin: 20px; padding: 20px; border: 3px solid #4CAF50; border-radius: 10px; background-color: #f0f8f0;'>"
                html_body += f"<h3 style='color: #2E7D32; margin-top: 0;'>📍 {slot['post_name']}</h3>"
                html_body += f"<p style='margin: 10px 0;'><strong>🔗 Direct Link:</strong> <a href='{slot['url']}' style='color: #1976D2;'>{slot['url']}</a></p>"
                html_body += f"<p style='margin: 10px 0;'><strong>🕒 Detected at:</strong> {slot['checked_at']}</p>"
                if slot.get('slot_info'):
                    html_body += f"<p style='margin: 10px 0;'><strong>ℹ️ Details:</strong> {', '.join(slot['slot_info'][:3])}</p>"
                html_body += "<p style='margin: 15px 0 0 0; padding: 10px; background-color: #fff3cd; border-left: 4px solid #ffc107;'>"
                html_body += "<strong>⚡ Action Required:</strong> Book your appointment immediately as slots fill up quickly!"
                html_body += "</p></div>"
            
            html_body += "<hr style='margin: 30px 0;'>"
            html_body += "<p style='color: #666; font-size: 12px;'>This notification was sent by your US Visa Slot Monitor.</p>"
            html_body += "</body></html>"
            
            # Attach both versions
            part1 = MIMEText(text_body, 'plain')
            part2 = MIMEText(html_body, 'html')
            msg.attach(part1)
            msg.attach(part2)
            
            # Send email
            with smtplib.SMTP(self.email_config['smtp_server'], self.email_config['smtp_port']) as server:
                server.starttls()
                server.login(self.email_config['sender_email'], self.email_config['sender_password'])
                server.send_message(msg)
            
            logging.info(f"✓ Email notification sent for {len(available_slots)} location(s)")
            print(f"\n📧 Email sent to {self.email_config['recipient_email']}")
            
        except Exception as e:
            logging.error(f"Error sending email: {e}")
    
    def run(self):
        """Main monitoring loop"""
        try:
            # Setup browser
            if not self.setup_driver():
                print("Failed to setup browser. Please install ChromeDriver.")
                return
            
            # Login with manual CAPTCHA
            if not self.manual_login():
                print("Login failed. Exiting.")
                return
            
            print("\n" + "="*60)
            print("🚀 AUTOMATED MONITORING STARTED")
            print("="*60)
            print(f"Check interval: {self.monitoring_config.get('check_interval_seconds', 20)} seconds")
            print("Press Ctrl+C to stop")
            print("="*60 + "\n")
            
            iteration = 0
            
            while True:
                try:
                    iteration += 1
                    logging.info(f"\n{'='*50}")
                    logging.info(f"Check iteration #{iteration} - {datetime.now()}")
                    logging.info(f"{'='*50}")
                    
                    # Get all OFC posts
                    ofc_posts = self.get_ofc_posts()
                    
                    if not ofc_posts:
                        logging.warning("No OFC posts found. Retrying...")
                        time.sleep(self.monitoring_config.get('check_interval_seconds', 20))
                        continue
                    
                    available_slots = []
                    
                    # Check each post
                    for i, post in enumerate(ofc_posts, 1):
                        print(f"\r[{i}/{len(ofc_posts)}] Checking: {post['name'][:40]}...", end='', flush=True)
                        
                        slot_info = self.check_slots_for_post(post)
                        
                        if slot_info:
                            slot_key = f"{post['name']}_{datetime.now().date()}"
                            
                            if slot_key not in self.notified_slots:
                                available_slots.append(slot_info)
                                self.notified_slots.add(slot_key)
                                print(f"\n✓ SLOTS FOUND at {post['name']}!")
                                logging.info(f"✓ SLOTS AVAILABLE at {post['name']}!")
                            else:
                                logging.info(f"✓ Slots still available at {post['name']} (already notified)")
                        
                        # Small delay between posts
                        time.sleep(self.monitoring_config.get('post_check_delay_seconds', 2))
                    
                    print()  # New line after progress
                    
                    # Send notifications
                    if available_slots:
                        print(f"\n🎯 Found {len(available_slots)} location(s) with available slots!")
                        self.send_email_notification(available_slots)
                    else:
                        print(f"No slots available in this check.")
                    
                    wait_time = self.monitoring_config.get('check_interval_seconds', 20)
                    logging.info(f"Waiting {wait_time} seconds until next check...")
                    time.sleep(wait_time)
                    
                except KeyboardInterrupt:
                    print("\n\n" + "="*60)
                    print("Monitoring stopped by user")
                    print("="*60)
                    break
                except Exception as e:
                    logging.error(f"Error in monitoring loop: {e}")
                    time.sleep(self.monitoring_config.get('check_interval_seconds', 20))
                    
        finally:
            if self.driver:
                print("\nClosing browser...")
                self.driver.quit()
                logging.info("Browser closed")


def load_config(config_file='config.json'):
    """Load configuration from JSON file"""
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        return config
    except FileNotFoundError:
        print(f"\n❌ Error: Config file '{config_file}' not found!")
        print("Please create a config.json file with your settings.")
        return None
    except json.JSONDecodeError as e:
        print(f"\n❌ Error: Invalid JSON in config file: {e}")
        return None


def main():
    """Main function"""
    print("""
    ╔════════════════════════════════════════════════════════╗
    ║   US Visa Slot Monitor with Browser Automation        ║
    ║   Press Ctrl+C to stop                                 ║
    ╚════════════════════════════════════════════════════════╝
    """)
    
    # Load configuration
    config = load_config()
    if not config:
        return
    
    # Validate configuration
    email_config = config.get('email_settings', {})
    required_fields = ['smtp_server', 'smtp_port', 'sender_email', 'sender_password', 'recipient_email']
    missing_fields = [field for field in required_fields if not email_config.get(field) or 
                     'your_' in str(email_config.get(field)).lower()]
    
    if missing_fields:
        print("\n⚠️  EMAIL CONFIGURATION REQUIRED:")
        print("Please update the following fields in config.json:")
        for field in missing_fields:
            print(f"  - {field}")
        return
    
    print("\n✓ Configuration loaded")
    print("✓ Browser automation enabled")
    print("\nStarting in 3 seconds...\n")
    time.sleep(3)
    
    # Create and run monitor
    monitor = VisaSlotMonitorBrowser(config)
    monitor.run()


if __name__ == "__main__":
    main()
