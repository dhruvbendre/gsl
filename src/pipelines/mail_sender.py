import smtplib
from email.message import EmailMessage

import streamlit as st

SUBJECT = "🎉 Registration Confirmed: STEM Hackathon GetSetLearn!"

BODY = """Hello {fullname},

Thank you for registering for the STEM Hackathon by GetSetLearn.

YOUR REGISTRATION
- Team leader: {fullname}
- Team name: {teamname}
- Payment: pending verification

PLEASE REMEMBER
- The hackathon is for kids and students only.
- Late submissions are not accepted.
- Mischief or misbehaviour leads to disqualification.

Note: the June 2026 event has ended, so this is a demo registration.

GetSetLearn Team
"""


def send_confirmation_email(recipient_email, fullname, teamname):
    """Send the confirmation email. True only if the mail server accepted it."""
    try:
        sender = st.secrets["email"]["sender_email"]
        msg = EmailMessage()
        msg["Subject"] = SUBJECT
        msg["From"] = f"GetSetLearn Team <{sender}>"
        msg["To"] = recipient_email
        msg.set_content(BODY.format(fullname=fullname, teamname=teamname))
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
            smtp.login(sender, st.secrets["email"]["sender_password"])
            smtp.send_message(msg)
        return True
    except Exception as e:
        print(f"Confirmation email failed: {type(e).__name__}: {e}")
        return False
