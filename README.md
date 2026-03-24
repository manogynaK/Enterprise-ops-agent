# 🤖 Weekend Agent — Build Guide
### From zero to working AI agent in one weekend

---

## What You're Building
A personal AI assistant that:
- Listens to you on **Telegram** and **WhatsApp**
- Can **read and send emails** on your behalf
- Can **manage files** in a safe folder
- **Asks your permission** before doing anything risky
- Is **secure** — only YOU can talk to it

---

## What You Need Before Starting
- A computer with Python installed (check: `python --version`)
- A phone with WhatsApp and Telegram
- A Gmail account
- An OpenAI API key (get one at platform.openai.com)
- Node.js installed (check: `node --version`)

---

## 📁 Project Structure (What Each File Does)

```
weekend-agent/
│
├── main.py                     ← The front door (API server)
├── .env                        ← Your secrets (API keys etc)
├── requirements.txt            ← Python packages to install
│
├── agent/
│   └── core.py                 ← The BRAIN — decides what to do
│
├── tools/
│   ├── email.py                ← Reads and sends emails
│   └── files.py                ← Manages files safely
│
├── interfaces/
│   ├── telegram/
│   │   └── bot.py              ← Telegram chat interface
│   └── whatsapp/
│       └── index.js            ← WhatsApp chat interface
│
├── memory/
│   └── store.py                ← Remembers past conversations
│
└── docs/
    ├── SETUP_GMAIL.md          ← Step-by-step Gmail setup
    └── GET_TELEGRAM_TOKEN.md   ← Step-by-step Telegram setup
```

---

# 🗓️ FRIDAY NIGHT (After 10 PM)
## Block 0 — Setup (1.5 hrs max, then SLEEP)
### What you're doing: Installing everything so Saturday you just code

---

### Step 1: Get your Telegram Bot Token (10 mins)
1. Open Telegram on your phone
2. Search for **@BotFather**
3. Tap START
4. Type `/newbot`
5. Give it a name: `MyWeekendAgent`
6. Give it a username: `myweekendagent_bot` (must end in _bot)
7. BotFather gives you a token like: `7234567890:AAFxxx...`
8. **Copy this token — paste it in .env file later**

### Step 2: Get your Telegram User ID (5 mins)
1. In Telegram, search for **@userinfobot**
2. Tap START
3. It replies with your ID like: `123456789`
4. **Copy this number — you'll need it for security**

### Step 3: Create the project (5 mins)
Open your terminal and run these commands ONE BY ONE:
```bash
# Go to your home folder
cd ~

# Download this project (or create folder)
mkdir weekend-agent
cd weekend-agent

# Create a Python virtual environment (isolated workspace)
python -m venv venv

# Activate it (you'll see (venv) in your terminal after this)
# On Mac/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

### Step 4: Install Python packages (5 mins)
```bash
pip install -r requirements.txt
```
☕ This takes a few minutes. Get water.

### Step 5: Fill in your .env file (5 mins)
Open `.env` in any text editor and fill in:
```
TELEGRAM_BOT_TOKEN=paste_your_token_here
TELEGRAM_ALLOWED_USERS=paste_your_user_id_here
OPENAI_API_KEY=paste_your_openai_key_here
INTERNAL_API_KEY=my-secret-weekend-key
```

### Step 6: Install Node.js packages for WhatsApp (5 mins)
```bash
cd interfaces/whatsapp
npm install
cd ../..
```

### Step 7: Commit to git (5 mins)
```bash
git init
git add .
git commit -m "friday night: project skeleton ready"
```

✅ **DONE FOR FRIDAY. Close the laptop. Sleep.**

---

# 🌅 SATURDAY
## Block 1 — The Brain (2-3 hrs)
### What you're doing: Building the agent's decision engine

The "brain" reads your message and decides:
- What does the user want?
- Which tool should I use?
- Is this risky? Should I ask first?

### How to run after this block:
```bash
# Make sure venv is active (you see (venv) in terminal)
source venv/bin/activate

# Test the brain directly
python -c "
from agent.core import agent
result = agent.invoke({
    'messages': [{'role': 'user', 'content': 'list my files'}],
    'user_id': 'test',
    'current_tool': None,
    'tool_result': None,
    'needs_confirmation': False,
    'confirmation_action': None
})
print('Brain output:', result['messages'][-1]['content'])
"
```
✅ If you see a response, the brain works.

---

## Block 2 — The Tools (1.5-2 hrs)
### What you're doing: Giving the agent hands

Tools are what the agent actually DOES:
- `email.py` = can read your inbox, send emails
- `files.py` = can create/read/delete files (only in a safe folder)

### How to test after this block:
```bash
python -c "
from tools.files import list_files, create_file
create_file('test.txt', 'Hello from my agent!')
print(list_files())
"
```
✅ If you see `['test.txt']`, tools work.

---

## LUNCH BREAK — Eat something real, go outside for 20 mins

---

## Block 3 — Telegram Bot (1.5 hrs)
### What you're doing: Connecting the brain to Telegram

After this block you can ACTUALLY TALK to your agent on Telegram!

### How to run after this block:
```bash
python interfaces/telegram/bot.py
```
Then open Telegram, find your bot, and type:
- `list my files`
- `read my last 3 emails`
- `send email to someone@gmail.com saying hello`

✅ If the bot responds, Saturday is a WIN.

### Commit your work:
```bash
git add .
git commit -m "saturday: brain + tools + telegram working"
```

**REST. Watch something. You earned it.**

---

# 🌅 SUNDAY
## Block 4 — API Server (1 hr)
### What you're doing: Building a bridge between Python and WhatsApp

WhatsApp bridge is written in JavaScript (Node.js).
Your agent brain is in Python.
They need to talk to each other through an API.

Think of it like: WhatsApp (JS) --sends message to--> API server ---> Agent Brain (Python)

### How to run after this block:
```bash
python main.py
```
You should see: `Uvicorn running on http://0.0.0.0:8000`

Test it works:
```bash
curl -X POST http://localhost:8000/agent/run \
  -H "Content-Type: application/json" \
  -H "x-api-key: my-secret-weekend-key" \
  -d '{"message": "list my files", "user_id": "test", "interface": "api"}'
```
✅ If you get a JSON response, API works.

---

## Block 5 — WhatsApp Bridge (1.5 hrs)
### What you're doing: Connecting WhatsApp to your agent

### How to run after this block:
Open THREE terminals:

**Terminal 1 — Start the Python API:**
```bash
cd ~/weekend-agent
source venv/bin/activate
python main.py
```

**Terminal 2 — Start the WhatsApp bridge:**
```bash
cd ~/weekend-agent/interfaces/whatsapp
node index.js
```
A QR code appears. Scan it with your phone:
- WhatsApp → Settings → Linked Devices → Link a Device → Scan QR

**Terminal 3 — Start Telegram bot:**
```bash
cd ~/weekend-agent
source venv/bin/activate
python interfaces/telegram/bot.py
```

Now message your own WhatsApp number or bot number!

---

## 🎯 End of Weekend Checklist
- [ ] Telegram bot responds to messages
- [ ] WhatsApp responds to messages
- [ ] `list my files` works
- [ ] `read my emails` works
- [ ] `send email to X` triggers a confirmation prompt
- [ ] Saying "yes" actually sends the email
- [ ] Saying "no" cancels it safely

---

## 🚨 Common Problems & Fixes

**"ModuleNotFoundError"**
→ You forgot to activate venv. Run: `source venv/bin/activate`

**Telegram bot not responding**
→ Check your TELEGRAM_BOT_TOKEN in .env is correct
→ Make sure your Telegram user ID is in TELEGRAM_ALLOWED_USERS

**WhatsApp QR code expired**
→ Delete the `interfaces/whatsapp/auth` folder and restart

**"OpenAI API error"**
→ Check your OPENAI_API_KEY in .env
→ Make sure you have credits at platform.openai.com

**Gmail not working**
→ Follow SETUP_GMAIL.md step by step

---

## What's Next (Next Weekend)
- Desktop app with Tauri
- Team permissions (multiple users)
- Skill marketplace
- Better memory (remembers preferences)
