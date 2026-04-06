#!/usr/bin/env python3
"""
Test email configuration before running the full monitor
"""
import json
import smtplib
from email.mime.text import MIMEText

print("=" * 60)
print("Testing Email Configuration")
print("=" * 60)

try:
    # Load config
    print("\n1. Loading config.json...")
    with open('config.json') as f:
        config = json.load(f)
    
    email = config['email_settings']
    print("   ✓ Config loaded")
    
    # Validate fields
    print("\n2. Validating email settings...")
    required = ['smtp_server', 'smtp_port', 'sender_email', 'sender_password', 'recipient_email']
    for field in required:
        value = email.get(field)
        if not value or 'your_' in str(value).lower():
            print(f"   ✗ Error: '{field}' not configured in config.json")
            print("\n   Please edit config.json with your email settings.")
            exit(1)
    print("   ✓ All fields configured")
    
    # Create test message
    print("\n3. Creating test message...")
    msg = MIMEText("This is a test email from your US Visa Slot Monitor!\n\nIf you received this, your email configuration is working correctly.")
    msg['Subject'] = "✓ Test Email - Visa Monitor Setup Successful"
    msg['From'] = email['sender_email']
    msg['To'] = email['recipient_email']
    print("   ✓ Message created")
    
    # Send email
    print(f"\n4. Connecting to {email['smtp_server']}...")
    with smtplib.SMTP(email['smtp_server'], email['smtp_port'], timeout=30) as server:
        print("   ✓ Connected")
        
        print("\n5. Starting TLS...")
        server.starttls()
        print("   ✓ TLS started")
        
        print("\n6. Logging in...")
        server.login(email['sender_email'], email['sender_password'])
        print("   ✓ Login successful")
        
        print("\n7. Sending test email...")
        server.send_message(msg)
        print("   ✓ Email sent!")
    
    print("\n" + "=" * 60)
    print("SUCCESS! Test email sent to:", email['recipient_email'])
    print("=" * 60)
    print("\nCheck your inbox (and spam folder) for the test email.")
    print("If you received it, your configuration is correct!")
    print("\nYou can now run the visa monitor with:")
    print("  python visa_slot_monitor.py")
    print("\nOR double-click 'run.bat'")
    print("=" * 60)

except FileNotFoundError:
    print("\n✗ Error: config.json not found!")
    print("   Make sure you're in the D:\\visa_monitor\\ folder")
except json.JSONDecodeError as e:
    print(f"\n✗ Error: Invalid JSON in config.json: {e}")
except smtplib.SMTPAuthenticationError:
    print("\n✗ Error: Authentication failed!")
    print("\n   Common issues:")
    print("   1. Using regular password instead of App Password")
    print("   2. App Password not generated correctly")
    print("   3. 2-Step Verification not enabled")
    print("\n   For Gmail:")
    print("   - Go to: https://myaccount.google.com/apppasswords")
    print("   - Enable 2-Step Verification if not already enabled")
    print("   - Generate an App Password for 'Mail'")
    print("   - Use that password in config.json")
except Exception as e:
    print(f"\n✗ Error: {e}")
    print("\n   Check:")
    print("   1. Internet connection is working")
    print("   2. Email settings in config.json are correct")
    print("   3. SMTP server and port are correct")
