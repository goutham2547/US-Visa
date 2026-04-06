# US Visa Slot Monitor - Quick Start Guide

## 📍 Your files are located at: D:\visa_monitor\

## ⚡ Quick Setup (5 minutes)

### Step 1: Install Dependencies
Open Command Prompt in the `D:\visa_monitor\` folder and run:
```
pip install requests beautifulsoup4 lxml
```

OR double-click `setup.bat` to install automatically.

### Step 2: Configure Email Settings

**IMPORTANT:** You need to edit `config.json` with your email information.

1. Open `config.json` in Notepad
2. Replace the following values:

```json
{
  "email_settings": {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "sender_email": "YOUR_GMAIL@gmail.com",        ← Your Gmail address
    "sender_password": "YOUR_APP_PASSWORD",         ← Gmail App Password (see below)
    "recipient_email": "WHERE_TO_SEND@gmail.com"   ← Where to receive notifications
  },
  "monitoring_settings": {
    "check_interval_seconds": 20,
    "post_check_delay_seconds": 2
  }
}
```

### Step 3: Generate Gmail App Password

⚠️ **DO NOT use your regular Gmail password!**

1. Go to: https://myaccount.google.com/apppasswords
2. You may need to enable 2-Step Verification first
3. Create an app password for "Mail"
4. Copy the 16-character password (looks like: "abcd efgh ijkl mnop")
5. Paste it in `config.json` as `sender_password` (remove spaces)

### Step 4: Run the Monitor

**Option A:** Double-click `run.bat`

**Option B:** Open Command Prompt and run:
```
cd D:\visa_monitor
python visa_slot_monitor.py
```

## 🎯 What Happens Next?

1. The script will start checking all OFC posts every 20 seconds
2. You'll see real-time logs in the console
3. When slots are found, you'll receive an email immediately
4. The script keeps running until you press Ctrl+C

## 📧 Test Your Email Configuration

Before running the full monitor, you can test if email is working by creating a simple test:

```python
# test_email.py
import json
import smtplib
from email.mime.text import MIMEText

with open('config.json') as f:
    config = json.load(f)

email = config['email_settings']
msg = MIMEText("Test email from Visa Monitor!")
msg['Subject'] = "Test - Visa Monitor"
msg['From'] = email['sender_email']
msg['To'] = email['recipient_email']

try:
    with smtplib.SMTP(email['smtp_server'], email['smtp_port']) as server:
        server.starttls()
        server.login(email['sender_email'], email['sender_password'])
        server.send_message(msg)
    print("✓ Email sent successfully!")
except Exception as e:
    print(f"✗ Error: {e}")
```

Save as `test_email.py` and run: `python test_email.py`

## 📋 Logs

All activity is logged to `visa_monitor.log` in the same folder.

## 🛑 To Stop

Press `Ctrl+C` in the Command Prompt window.

## ⚙️ Configuration Options

In `config.json`, you can adjust:
- `check_interval_seconds`: How often to check (20 = every 20 seconds)
- `post_check_delay_seconds`: Delay between checking different locations (2 seconds)

## 🔍 Troubleshooting

### "No module named 'requests'"
Run: `pip install requests beautifulsoup4 lxml`

### "Authentication failed" or email errors
- Make sure you're using an App Password, not your regular password
- Verify 2-Step Verification is enabled on your Google account
- Check that the email and password in config.json are correct

### "No OFC posts found"
The website structure may have changed. The script will keep retrying.

### Script stops unexpectedly
Check `visa_monitor.log` for error messages.

## 🎮 Running in Background

To run the monitor in the background:

1. Minimize the Command Prompt window (don't close it!)
2. The script will continue running
3. You'll receive emails when slots are found

## ✅ Files in This Folder

- `visa_slot_monitor.py` - Main script
- `config.json` - Your configuration (EDIT THIS!)
- `requirements.txt` - Python dependencies
- `setup.bat` - Quick setup script
- `run.bat` - Quick run script
- `README.md` - This file
- `visa_monitor.log` - Activity log (created automatically)

## 🚨 Important Notes

1. Keep your laptop running and connected to the internet
2. Don't close the Command Prompt window
3. The script needs continuous internet connection
4. You'll only get one email per location per day (prevents spam)

## 📞 Need Help?

Check the log file at `visa_monitor.log` for detailed information about what the script is doing.

Good luck with your visa appointment! 🎯
