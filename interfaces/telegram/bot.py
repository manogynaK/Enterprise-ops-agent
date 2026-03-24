# interfaces/telegram/bot.py
# ============================================
# TELEGRAM BOT — Your chat interface
# ============================================
#
# HOW IT WORKS:
# 1. You send a message to your Telegram bot
# 2. This code receives it
# 3. Passes it to the agent brain
# 4. If brain says "need confirmation" → shows Yes/No buttons
# 5. Otherwise → sends the response back to you
#
# HOW TO RUN:
#   python interfaces/telegram/bot.py
#
# ============================================

import os
import sys
import asyncio

# Add project root to path so we can import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes
)
from dotenv import load_dotenv

load_dotenv()

# Import our agent and memory
from agent.core import agent, AgentState
from memory.store import get_history, save_history, clear_history

# ============================================
# SECURITY: Only allow specific Telegram users
# ============================================
ALLOWED_USERS_RAW = os.getenv("TELEGRAM_ALLOWED_USERS", "")
ALLOWED_USERS = set(
    uid.strip() for uid in ALLOWED_USERS_RAW.split(",")
    if uid.strip()
)

def is_authorized(user_id: int) -> bool:
    """Check if this Telegram user is allowed to use the bot"""
    if not ALLOWED_USERS:
        print("⚠️  WARNING: No TELEGRAM_ALLOWED_USERS set. Bot is open to everyone!")
        return True
    return str(user_id) in ALLOWED_USERS


# ============================================
# Store pending confirmations
# Format: {user_id: original_message}
# ============================================
pending_confirmations = {}


# ============================================
# COMMAND: /start
# ============================================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not is_authorized(user_id):
        await update.message.reply_text("❌ Sorry, you're not authorized to use this bot.")
        return

    name = update.effective_user.first_name or "there"
    await update.message.reply_text(
        f"👋 Hey {name}! I'm your personal AI agent.\n\n"
        f"I can help you with:\n"
        f"📧 Emails — read, send\n"
        f"📁 Files — list, read, create, delete\n\n"
        f"Just tell me what you need in plain English!\n\n"
        f"Examples:\n"
        f"• 'List my files'\n"
        f"• 'Read my last 5 emails'\n"
        f"• 'Create a file called notes.txt with my meeting notes'\n"
        f"• 'Send email to boss@company.com about tomorrow's meeting'"
    )


# ============================================
# COMMAND: /clear — clears conversation history
# ============================================
async def clear_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    clear_history(user_id)
    await update.message.reply_text(
        "🗑️ Conversation history cleared! Starting fresh.",
        reply_markup=ReplyKeyboardRemove()
    )


# ============================================
# COMMAND: /help
# ============================================
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 *What I can do:*\n\n"
        "*Emails:*\n"
        "• 'Read my emails'\n"
        "• 'Show my last 10 emails'\n"
        "• 'Send email to john@example.com about the project'\n\n"
        "*Files:*\n"
        "• 'List my files'\n"
        "• 'Read notes.txt'\n"
        "• 'Create a file called todo.txt with my tasks'\n"
        "• 'Delete old\\_report.txt'\n"
        "• 'Search for files named report'\n\n"
        "*Commands:*\n"
        "/start — Welcome message\n"
        "/clear — Clear conversation history\n"
        "/help — This message",
        parse_mode='Markdown'
    )


# ============================================
# MAIN MESSAGE HANDLER
# ============================================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id_int = update.effective_user.id
    user_id = str(user_id_int)
    text = update.message.text

    # Security check
    if not is_authorized(user_id_int):
        await update.message.reply_text("❌ You're not authorized to use this bot.")
        return

    # ---- Handle confirmation responses ----
    if user_id in pending_confirmations:
        if text == "✅ Yes, do it":
            original_message = pending_confirmations.pop(user_id)

            await update.message.reply_text(
                "⚙️ Got it! Working on it...",
                reply_markup=ReplyKeyboardRemove()
            )

            # Run agent again with [CONFIRMED] flag
            result = run_agent_sync(
                user_id,
                original_message + " [USER HAS CONFIRMED THIS ACTION - proceed without asking again]"
            )
            await update.message.reply_text(result)

        elif text == "❌ Cancel":
            pending_confirmations.pop(user_id)
            await update.message.reply_text(
                "❌ Cancelled. No action was taken.",
                reply_markup=ReplyKeyboardRemove()
            )
        else:
            # Any other response = cancel
            pending_confirmations.pop(user_id)
            await update.message.reply_text(
                "❌ Cancelled.",
                reply_markup=ReplyKeyboardRemove()
            )
        return

    # ---- Normal message flow ----
    # Show "thinking" indicator
    thinking_msg = await update.message.reply_text("🤔 Thinking...")

    # Run the agent
    response_text, needs_confirm, action_desc = run_agent_and_get_result(user_id, text)

    # Delete the "thinking" message
    await thinking_msg.delete()

    if needs_confirm:
        # Store the original message so we can re-run after confirmation
        pending_confirmations[user_id] = text

        # Show confirmation buttons
        keyboard = [["✅ Yes, do it", "❌ Cancel"]]
        await update.message.reply_text(
            f"⚠️ *Hold on — I need your approval:*\n\n"
            f"{action_desc}\n\n"
            f"Should I go ahead?",
            reply_markup=ReplyKeyboardMarkup(
                keyboard,
                one_time_keyboard=True,
                resize_keyboard=True
            ),
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text(response_text)


def run_agent_and_get_result(user_id: str, message: str):
    """
    Runs the agent and returns (response_text, needs_confirmation, action_description)
    """
    # Get conversation history
    history = get_history(user_id)
    history = history + [{"role": "user", "content": message}]

    # Build initial state
    initial_state: AgentState = {
        "messages": history,
        "user_id": user_id,
        "current_tool": None,
        "tool_params": None,
        "tool_result": None,
        "needs_confirmation": False,
        "confirmation_action": None
    }

    # Run the agent
    result = agent.invoke(initial_state)

    # Check if confirmation needed
    if result["needs_confirmation"]:
        return "", True, result.get("confirmation_action", "perform an action")

    # Save updated history
    save_history(user_id, result["messages"])

    # Get last assistant message
    last_msg = ""
    for msg in reversed(result["messages"]):
        if msg["role"] == "assistant":
            last_msg = msg["content"]
            break

    return last_msg, False, None


def run_agent_sync(user_id: str, message: str) -> str:
    """Simplified version that just runs and returns text (for confirmed actions)"""
    response, _, _ = run_agent_and_get_result(user_id, message)
    return response or "✅ Done!"


# ============================================
# START THE BOT
# ============================================
def run_telegram_bot():
    token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not token or token == "your_telegram_bot_token_here":
        print("❌ ERROR: TELEGRAM_BOT_TOKEN not set in .env file!")
        print("   → Get your token from @BotFather on Telegram")
        print("   → Add it to your .env file")
        return

    print("🤖 Starting Telegram bot...")
    print(f"   Allowed users: {ALLOWED_USERS or 'ALL (⚠️ set TELEGRAM_ALLOWED_USERS!)'}")

    # Build the application
    app = Application.builder().token(token).build()

    # Register command handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("clear", clear_command))

    # Register message handler (catches all text messages)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("✅ Bot is running! Open Telegram and message your bot.")
    print("   Press Ctrl+C to stop.\n")

    # Start polling (constantly checks for new messages)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    run_telegram_bot()
