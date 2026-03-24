# 📧 Gmail Setup Guide
### Step by step — takes about 15 minutes

---

## What You're Doing
You're giving your agent permission to read and send emails FROM your Gmail account.
Gmail uses OAuth2 — which means you log in with Google's official login page.
**Your password is never stored anywhere.**

---

## Step 1: Go to Google Cloud Console (3 mins)

1. Open your browser and go to: **https://console.cloud.google.com**
2. Sign in with your Google account (the Gmail you want to use)
3. At the top, click **"Select a project"**
4. Click **"New Project"**
5. Name it: `weekend-agent`
6. Click **Create**
7. Wait a few seconds, then make sure `weekend-agent` is selected at the top

---

## Step 2: Enable Gmail API (2 mins)

1. In the left sidebar, click **"APIs & Services"** → **"Library"**
2. In the search box, type: `Gmail API`
3. Click on **Gmail API**
4. Click the blue **"Enable"** button
5. Wait for it to enable

---

## Step 3: Create OAuth Credentials (5 mins)

1. In the left sidebar, click **"APIs & Services"** → **"Credentials"**
2. Click **"+ Create Credentials"** at the top
3. Choose **"OAuth client ID"**
4. If it asks you to configure consent screen first:
   - Click **"Configure consent screen"**
   - Choose **"External"**
   - Fill in App name: `Weekend Agent`
   - Fill in your email as support email
   - Scroll down and click **Save and Continue**
   - On Scopes page: click **Save and Continue** (skip scopes here)
   - On Test Users page: click **+ Add users**, add YOUR email, click **Save and Continue**
   - Click **Back to Dashboard**
   - Go back to Credentials → **+ Create Credentials** → **OAuth client ID**
5. For Application type: choose **"Desktop app"**
6. Name: `weekend-agent-desktop`
7. Click **Create**
8. A popup shows your credentials. Click **"Download JSON"**
9. A file downloads — it has a long name like `client_secret_xxx.json`

---

## Step 4: Add credentials to your project (1 min)

1. Find the downloaded JSON file (probably in your Downloads folder)
2. Rename it to: `credentials.json`
3. Move it to your project folder: `~/weekend-agent/credentials.json`

Your folder should now look like:
```
weekend-agent/
├── credentials.json    ← The file you just added
├── main.py
├── .env
└── ...
```

---

## Step 5: Run first-time authentication (2 mins)

In your terminal (with venv activated):
```bash
cd ~/weekend-agent
python tools/email.py
```

1. A browser window opens automatically
2. Sign in with your Google account
3. You'll see a warning "Google hasn't verified this app" — that's okay, it's your own app
4. Click **"Advanced"** → **"Go to Weekend Agent (unsafe)"**
5. Click **"Continue"**
6. Grant the permissions
7. Browser shows "The authentication flow has completed"

Back in your terminal you'll see emails listed — that means it worked!

A `token.json` file was created in your project folder. **Don't share this file.**

---

## Step 6: Add to .env

Your `.env` already has:
```
GMAIL_CREDENTIALS_PATH=./credentials.json
```
That's it — you're done!

---

## ✅ Test it works

```bash
python -c "
from tools.email import read_email
result = read_email(max_results=3)
for email in result.get('emails', []):
    print(f\"📧 {email['subject']} — {email['from']}\")
"
```

You should see your recent emails.

---

## Common Problems

**"credentials.json not found"**
→ Make sure you renamed and moved the file correctly
→ It should be at `~/weekend-agent/credentials.json`

**"Access blocked: Authorization Error"**
→ Go back to Google Cloud Console
→ APIs & Services → OAuth consent screen → Test Users
→ Add your email address as a test user

**Browser doesn't open automatically**
→ Copy the URL shown in terminal and paste it in your browser manually

**"Token has been expired or revoked"**
→ Delete `token.json` from your project folder
→ Run `python tools/email.py` again to re-authenticate
