import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app

logger = logging.getLogger(__name__)

# Development/testing in-memory inbox for OTP inspection during automated tests or local debugging
_dev_email_inbox = []

def get_dev_mailbox():
    """Return all simulated emails recorded when SMTP is not configured."""
    return _dev_email_inbox

def clear_dev_mailbox():
    """Clear simulated email inbox."""
    _dev_email_inbox.clear()

def send_password_reset_otp_email(recipient_email, otp_code, recipient_name='User'):
    """
    Send a 6-digit OTP verification code for password recovery.
    
    If SMTP_HOST is configured, connects via smtplib and delivers the email.
    If SMTP fails, raises/returns clear failure so caller never falsely claims email was sent.
    If SMTP_HOST is empty (dev/test), records to dev mailbox and succeeds gracefully.
    
    Returns:
        tuple (bool success, str message)
    """
    smtp_host = current_app.config.get('SMTP_HOST')
    smtp_port = current_app.config.get('SMTP_PORT', 587)
    smtp_user = current_app.config.get('SMTP_USER')
    smtp_pass = current_app.config.get('SMTP_PASSWORD')
    smtp_use_tls = current_app.config.get('SMTP_USE_TLS', True)
    sender = current_app.config.get('MAIL_DEFAULT_SENDER', 'EduPredict Security <noreply@edupredict.edu>')

    subject = f"Your EduPredict Verification Code: {otp_code}"

    # Plaintext message
    text_content = f"""Hello {recipient_name},

We received a request to reset your password for your EduPredict AI Learning account.

Your single-use 6-digit verification code is:

    {otp_code}

This code expires in 15 minutes. For security, never share this code with anyone.
If you did not request this verification code, you can safely ignore this email.

Best regards,
The EduPredict Security & Learning Analytics Team
"""

    # Rich HTML message (Emerald & Gold institutional styling)
    html_content = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #fdfcf9; color: #173628; margin: 0; padding: 24px; }}
    .container {{ max-width: 520px; margin: 0 auto; background: #ffffff; border: 1px solid #dbeee1; border-radius: 16px; padding: 32px; box-shadow: 0 4px 20px rgba(23, 54, 40, 0.06); }}
    .brand {{ display: flex; align-items: center; margin-bottom: 24px; }}
    .crest {{ width: 40px; height: 40px; background: linear-gradient(135deg, #10b981 0%, #1f4633 100%); border-radius: 10px; display: inline-block; text-align: center; line-height: 40px; color: #f3e7bd; font-weight: bold; font-size: 20px; }}
    .brand-title {{ font-size: 20px; font-weight: bold; color: #173628; margin-left: 12px; }}
    .otp-box {{ background: #f0f7f3; border: 1.5px dashed #cfa237; border-radius: 12px; text-align: center; padding: 20px; margin: 28px 0; }}
    .otp-code {{ font-size: 32px; font-weight: 800; letter-spacing: 8px; color: #173628; font-family: 'Courier New', Courier, monospace; }}
    .notice {{ font-size: 13px; color: #5ea77f; margin-top: 8px; }}
    .footer {{ font-size: 12px; color: #8dc5a4; margin-top: 32px; border-top: 1px solid #eef2f0; padding-top: 16px; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="brand">
      <span class="crest">&#10022;</span>
      <span class="brand-title">EduPredict AI</span>
    </div>
    <h2 style="font-size: 18px; color: #173628; margin-top: 0;">Password Recovery Request</h2>
    <p style="font-size: 14px; line-height: 1.5; color: #24583f;">
      Hello <strong>{recipient_name}</strong>,<br>
      A request was received to verify your identity and reset your account password.
    </p>
    <div class="otp-box">
      <div class="otp-code">{otp_code}</div>
      <div class="notice">Valid for 15 minutes &bull; Single-use only</div>
    </div>
    <p style="font-size: 13px; color: #5ea77f; line-height: 1.4;">
      If you did not initiate this password recovery, please ignore this email or notify your system administrator immediately.
    </p>
    <div class="footer">
      EduPredict Educational Telemetry & AI Difficulty Predictor<br>
      Automated Security Notification &bull; Do not reply to this address.
    </div>
  </div>
</body>
</html>
"""

    if not smtp_host or current_app.config.get('TESTING'):
        # Development / test mode fallback
        logger.info(f"[DEV EMAIL] Simulating delivery of OTP to {recipient_email}")
        _dev_email_inbox.append({
            'recipient': recipient_email,
            'otp': otp_code,
            'subject': subject,
            'recipient_name': recipient_name
        })
        return True, "Simulated delivery (local development mode)"

    # Production / Configured SMTP Delivery
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = sender
        msg['To'] = recipient_email

        part1 = MIMEText(text_content, 'plain')
        part2 = MIMEText(html_content, 'html')
        msg.attach(part1)
        msg.attach(part2)

        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10)
        else:
            server = smtplib.SMTP(smtp_host, smtp_port, timeout=10)
            if smtp_use_tls:
                server.starttls()

        if smtp_user and smtp_pass:
            server.login(smtp_user, smtp_pass)

        server.sendmail(sender, [recipient_email], msg.as_string())
        server.quit()
        logger.info(f"Successfully sent OTP email to {recipient_email} via {smtp_host}:{smtp_port}")
        return True, "Email sent successfully"
    except Exception as exc:
        logger.error(f"Failed to send email to {recipient_email} via SMTP: {exc}", exc_info=True)
        return False, f"SMTP delivery failed: {str(exc)}"

