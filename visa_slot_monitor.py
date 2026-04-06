#!/usr/bin/env python3
"""
US Visa Scheduling Monitor
Checks for available appointment slots at all OFC posts and sends email notifications
"""

import requests
from bs4 import BeautifulSoup
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import logging
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('visa_monitor.log'),
        logging.StreamHandler()
    ]
)

class VisaSlotMonitor:
    def __init__(self, email_config):
        """
        Initialize the monitor with email configuration
        
        Args:
            email_config (dict): Dictionary containing email settings
                - smtp_server: SMTP server address
                - smtp_port: SMTP port (usually 587 for TLS)
                - sender_email: Your email address
                - sender_password: Your email password or app password
                - recipient_email: Email to receive notifications
        """
        self.base_url = "https://www.usvisascheduling.com"
        self.schedule_url = f"{self.base_url}/en-US/ofc-schedule/"
        self.email_config = email_config
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.notified_slots = set()  # Track slots we've already notified about
        
    def get_ofc_posts(self):
        """Fetch all OFC post locations from the website"""
        try:
            response = self.session.get(self.schedule_url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find all OFC post options (this selector may need adjustment based on actual HTML)
            ofc_posts = []
            
            # Look for select/dropdown with OFC locations
            select_elements = soup.find_all('select')
            for select in select_elements:
                options = select.find_all('option')
                for option in options:
                    if option.get('value') and option.get('value') != '':
                        ofc_posts.append({
                            'name': option.text.strip(),
                            'value': option.get('value')
                        })
            
            # If no dropdown found, try to parse location links
            if not ofc_posts:
                location_links = soup.find_all('a', href=True)
                for link in location_links:
                    href = link.get('href')
                    if 'ofc-schedule' in href or 'location' in href.lower():
                        ofc_posts.append({
                            'name': link.text.strip(),
                            'value': href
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
            post (dict): Dictionary with 'name' and 'value' keys
            
        Returns:
            dict: Information about available slots or None
        """
        try:
            # Construct URL for specific post
            if post['value'].startswith('http'):
                url = post['value']
            else:
                url = f"{self.base_url}{post['value']}"
            
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for availability indicators
            # These selectors may need adjustment based on actual website structure
            availability_indicators = [
                soup.find_all(text=lambda text: text and 'available' in text.lower()),
                soup.find_all('div', class_=lambda x: x and 'available' in x.lower()),
                soup.find_all('span', class_=lambda x: x and 'slot' in x.lower()),
                soup.find_all(text=lambda text: text and 'no slot' not in text.lower() and 'slot' in text.lower())
            ]
            
            # Check for date pickers or calendars with available dates
            date_elements = soup.find_all(['input', 'div'], attrs={'type': 'date'})
            calendar_elements = soup.find_all(['div', 'table'], class_=lambda x: x and 'calendar' in x.lower())
            
            has_slots = False
            slot_info = []
            
            # Analyze the page content for availability
            page_text = soup.get_text().lower()
            
            if 'no appointments available' in page_text or 'no slots available' in page_text:
                has_slots = False
            elif 'available' in page_text or 'select date' in page_text or date_elements or calendar_elements:
                has_slots = True
                # Try to extract specific dates if available
                for indicator in availability_indicators:
                    if indicator:
                        slot_info.append(str(indicator)[:200])
            
            if has_slots:
                return {
                    'post_name': post['name'],
                    'url': url,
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
            msg['Subject'] = f'🎯 US Visa Slots Available - {len(available_slots)} Location(s)'
            msg['From'] = self.email_config['sender_email']
            msg['To'] = self.email_config['recipient_email']
            
            # Create email body
            text_body = "US Visa Appointment Slots Available!\n\n"
            html_body = "<html><body><h2>🎯 US Visa Appointment Slots Available!</h2>"
            
            for slot in available_slots:
                text_body += f"\nLocation: {slot['post_name']}\n"
                text_body += f"URL: {slot['url']}\n"
                text_body += f"Checked at: {slot['checked_at']}\n"
                if slot.get('slot_info'):
                    text_body += f"Details: {slot['slot_info'][:500]}\n"
                text_body += "-" * 50 + "\n"
                
                html_body += f"<div style='margin: 20px; padding: 15px; border: 2px solid #4CAF50; border-radius: 5px;'>"
                html_body += f"<h3 style='color: #4CAF50;'>{slot['post_name']}</h3>"
                html_body += f"<p><strong>URL:</strong> <a href='{slot['url']}'>{slot['url']}</a></p>"
                html_body += f"<p><strong>Checked at:</strong> {slot['checked_at']}</p>"
                html_body += "</div>"
            
            html_body += "</body></html>"
            
            # Attach both plain text and HTML versions
            part1 = MIMEText(text_body, 'plain')
            part2 = MIMEText(html_body, 'html')
            msg.attach(part1)
            msg.attach(part2)
            
            # Send email
            with smtplib.SMTP(self.email_config['smtp_server'], self.email_config['smtp_port']) as server:
                server.starttls()
                server.login(self.email_config['sender_email'], self.email_config['sender_password'])
                server.send_message(msg)
            
            logging.info(f"Email notification sent for {len(available_slots)} available slot(s)")
            
        except Exception as e:
            logging.error(f"Error sending email notification: {e}")
    
    def run(self, check_interval=20):
        """
        Main monitoring loop
        
        Args:
            check_interval (int): Seconds between checks (default: 20)
        """
        logging.info("Starting visa slot monitor...")
        logging.info(f"Check interval: {check_interval} seconds")
        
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
                    logging.warning("No OFC posts found. Will retry...")
                    time.sleep(check_interval)
                    continue
                
                available_slots = []
                
                # Check each post
                for i, post in enumerate(ofc_posts, 1):
                    logging.info(f"Checking [{i}/{len(ofc_posts)}]: {post['name']}")
                    
                    slot_info = self.check_slots_for_post(post)
                    
                    if slot_info:
                        slot_key = f"{post['name']}_{datetime.now().date()}"
                        
                        # Only notify if we haven't already notified today
                        if slot_key not in self.notified_slots:
                            available_slots.append(slot_info)
                            self.notified_slots.add(slot_key)
                            logging.info(f"✓ SLOTS AVAILABLE at {post['name']}!")
                        else:
                            logging.info(f"✓ Slots still available at {post['name']} (already notified)")
                    else:
                        logging.info(f"✗ No slots at {post['name']}")
                    
                    # Small delay between posts to avoid overwhelming the server
                    time.sleep(2)
                
                # Send notification if new slots found
                if available_slots:
                    self.send_email_notification(available_slots)
                
                logging.info(f"\nWaiting {check_interval} seconds until next check...")
                time.sleep(check_interval)
                
            except KeyboardInterrupt:
                logging.info("\nMonitoring stopped by user")
                break
            except Exception as e:
                logging.error(f"Unexpected error in main loop: {e}")
                logging.info(f"Retrying in {check_interval} seconds...")
                time.sleep(check_interval)


def load_config(config_file='config.json'):
    """Load configuration from JSON file"""
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        return config
    except FileNotFoundError:
        logging.error(f"Config file '{config_file}' not found!")
        print(f"\n❌ Error: Config file '{config_file}' not found!")
        print("Please create a config.json file with your email settings.")
        print("See config.json template for reference.")
        return None
    except json.JSONDecodeError as e:
        logging.error(f"Invalid JSON in config file: {e}")
        print(f"\n❌ Error: Invalid JSON in config file: {e}")
        return None


def main():
    """Main function to set up and run the monitor"""
    
    print("""
    ╔════════════════════════════════════════════════════════╗
    ║     US Visa Slot Monitor                               ║
    ║     Press Ctrl+C to stop                               ║
    ╚════════════════════════════════════════════════════════╝
    """)
    
    # Load configuration
    config = load_config()
    if not config:
        return
    
    email_config = config.get('email_settings', {})
    monitoring_settings = config.get('monitoring_settings', {})
    
    # Validate email configuration
    required_fields = ['smtp_server', 'smtp_port', 'sender_email', 'sender_password', 'recipient_email']
    missing_fields = [field for field in required_fields if not email_config.get(field) or 
                     'your_' in str(email_config.get(field)).lower()]
    
    if missing_fields:
        print("\n⚠️  CONFIGURATION REQUIRED:")
        print(f"Please update the following fields in config.json:")
        for field in missing_fields:
            print(f"  - {field}")
        print("\n📧 For Gmail users:")
        print("   Use an 'App Password' (not your regular password)")
        print("   Generate one at: https://myaccount.google.com/apppasswords")
        return
    
    check_interval = monitoring_settings.get('check_interval_seconds', 20)
    
    print(f"\n✓ Configuration loaded successfully")
    print(f"✓ Monitoring interval: {check_interval} seconds")
    print(f"✓ Notifications will be sent to: {email_config['recipient_email']}")
    print("\nStarting monitoring in 3 seconds...\n")
    
    time.sleep(3)
    
    # Create and run monitor
    monitor = VisaSlotMonitor(email_config)
    monitor.run(check_interval=check_interval)


if __name__ == "__main__":
    main()
