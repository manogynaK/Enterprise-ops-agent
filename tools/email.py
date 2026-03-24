# tools/email.py
# ============================================
# EMAIL TOOL — Reads and sends Gmail emails
# ============================================
#
# HOW IT WORKS:
# - Uses Gmail's official API (not your password!)
# - You authorize it once by logging in via browser
# - It stores a token.json so you don't re-login every time
#
# BEFORE THIS WORKS: Follow docs/SETUP_GMAIL.md
# ============================================

import os
import base64
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

def get_gmail_service():
    """
    Connects to Gmail API.
    First time: opens browser for you to log in.
    After that: uses saved token.json automatically.
    """
    try:
        from googleapiclient.discovery import build
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request

        SCOPES = [
            'https://www.googleapis.com/auth/gmail.readonly',
            'https://www.googleapis.com/auth/gmail.send'
        ]

        creds = None
        token_path = 'token.json'
        credentials_path = os.getenv('GMAIL_CREDENTIALS_PATH', './credentials.json')

        # Load existing token if we have one
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)

        # If no valid token, get a new one
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(credentials_path):
                    raise FileNotFoundError(
                        f"Gmail credentials not found at {credentials_path}. "
                        "Please follow docs/SETUP_GMAIL.md"
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    credentials_path, SCOPES
                )
                # Opens browser for login
                creds = flow.run_local_server(port=0)

            # Save token for next time
            with open(token_path, 'w') as token:
                token.write(creds.to_json())

        return build('gmail', 'v1', credentials=creds)

    except ImportError:
        raise ImportError(
            "Gmail libraries not installed. Run: pip install -r requirements.txt"
        )


def read_email(max_results: int = 5, **kwargs) -> dict:
    """
    Reads your most recent emails.

    Args:
        max_results: How many emails to fetch (default: 5)

    Returns:
        List of emails with subject, sender, date
    """
    try:
        service = get_gmail_service()

        # Get list of message IDs
        results = service.users().messages().list(
            userId='me',
            maxResults=max_results,
            labelIds=['INBOX']
        ).execute()

        messages = results.get('messages', [])

        if not messages:
            return {"emails": [], "message": "Your inbox is empty!"}

        emails = []
        for msg in messages:
            # Get full message details
            detail = service.users().messages().get(
                userId='me',
                id=msg['id'],
                format='metadata',
                metadataHeaders=['Subject', 'From', 'Date']
            ).execute()

            # Extract headers
            headers = {}
            for header in detail['payload'].get('headers', []):
                headers[header['name']] = header['value']

            emails.append({
                'id': msg['id'],
                'subject': headers.get('Subject', '(no subject)'),
                'from': headers.get('From', 'Unknown'),
                'date': headers.get('Date', 'Unknown'),
                'snippet': detail.get('snippet', '')[:100]  # first 100 chars
            })

        return {"emails": emails, "count": len(emails)}

    except Exception as e:
        return {"error": str(e)}


def send_email(to: str, subject: str, body: str, **kwargs) -> dict:
    """
    Sends an email.

    Args:
        to: Recipient email address
        subject: Email subject line
        body: Email body text

    Returns:
        Success or error message
    """
    try:
        service = get_gmail_service()

        # Create the email
        message = MIMEMultipart()
        message['to'] = to
        message['subject'] = subject
        message.attach(MIMEText(body, 'plain'))

        # Encode it for the API
        raw = base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode('utf-8')

        # Send it
        sent = service.users().messages().send(
            userId='me',
            body={'raw': raw}
        ).execute()

        return {
            "status": "sent",
            "to": to,
            "subject": subject,
            "message_id": sent.get('id')
        }

    except Exception as e:
        return {"error": str(e)}


# ============================================
# QUICK TEST
# ============================================
if __name__ == "__main__":
    print("Testing email tool...\n")
    print("Reading last 3 emails:")
    result = read_email(max_results=3)
    if "error" in result:
        print(f"❌ Error: {result['error']}")
        print("→ Make sure you followed docs/SETUP_GMAIL.md")
    else:
        for email in result.get("emails", []):
            print(f"  📧 {email['subject']} — from {email['from']}")
        print("\n✅ Email tool working!")
