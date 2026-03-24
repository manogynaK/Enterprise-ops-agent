# 🤖 Telegram Bot Setup Guide
### Takes about 5 minutes

---

## Step 1: Create Your Bot (3 mins)

1. Open Telegram on your phone or computer
2. In the search bar, search for: **@BotFather**
3. Tap **START**
4. Type: `/newbot`
5. BotFather asks "What name would you like to give your bot?"
   → Type: `My Weekend Agent` (or any name you like)
6. BotFather asks "What username would you like to give your bot?"
   → Type: `myweekendagent_bot` (must end in `_bot`, must be unique)
   → If that name is taken, try: `myagent2025_bot` or similar
7. BotFather sends you a message with your **bot token**
   → It looks like: `7234567890:AAFxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
8. **Copy this token** — you'll need it in the next step

---

## Step 2: Get Your User ID (2 mins)

You need your Telegram user ID so the bot only responds to YOU.

1. In Telegram, search for: **@userinfobot**
2. Tap **START**
3. It immediately replies with your info:
   ```
   Id: 123456789
   First: Your Name
   ...
   ```
4. **Copy the number after "Id:"** — this is your user ID

---

## Step 3: Add to .env file

Open your `.env` file and fill in:
```
TELEGRAM_BOT_TOKEN=7234567890:AAFxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TELEGRAM_ALLOWED_USERS=123456789
```

If you want multiple people on your team to use it:
```
TELEGRAM_ALLOWED_USERS=123456789,987654321,555555555
```

---

## Step 4: Find Your Bot on Telegram

1. In Telegram search, search for the username you chose: `@myweekendagent_bot`
2. Tap **START**
3. The bot should respond with a welcome message

---

## Step 5: Test It

Make sure the bot is running:
```bash
python interfaces/telegram/bot.py
```

Then in Telegram, message your bot:
```
list my files
```

The bot should respond!

---

## Common Problems

**Bot doesn't respond**
→ Check that your bot is running in the terminal
→ Check TELEGRAM_BOT_TOKEN is correct in .env (no extra spaces)

**"You're not authorized" message**
→ Your user ID isn't in TELEGRAM_ALLOWED_USERS
→ Double-check the number from @userinfobot

**"Conflict: terminated by other getUpdates" error**
→ You have two instances of the bot running
→ Close all terminals and restart once

**Bot token invalid**
→ Go back to @BotFather
→ Type /mybots → select your bot → API Token → copy again
