#!/usr/bin/env python3
# test_all.py
# ============================================
# TEST EVERYTHING — Run this to check your setup
# ============================================
#
# Usage:
#   python test_all.py
#
# This tests each component one by one
# and tells you what's working and what isn't
# ============================================

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

def test(name, fn):
    """Run a test and print result"""
    try:
        result = fn()
        print(f"  ✅ {name}: {result}")
        return True
    except Exception as e:
        print(f"  ❌ {name}: {e}")
        return False

print("\n" + "="*50)
print("🧪 WEEKEND AGENT — SYSTEM TEST")
print("="*50 + "\n")

# ---- Test 1: Environment variables ----
print("📋 Checking .env file...")
from dotenv import load_dotenv
load_dotenv()

passed = 0
total = 0

total += 1
if os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_BOT_TOKEN") != "your_telegram_bot_token_here":
    print("  ✅ TELEGRAM_BOT_TOKEN: set")
    passed += 1
else:
    print("  ❌ TELEGRAM_BOT_TOKEN: NOT SET → Add to .env file")

total += 1
if os.getenv("GROQ_API_KEY"):
    print("  ✅ GROQ_API_KEY: set")
    passed += 1
else:
    print("  ❌ GROQ_API_KEY: NOT SET → Add to .env file")
# if os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_API_KEY") != "your_openai_api_key_here":
#     print("  ✅ OPENAI_API_KEY: set")
#     passed += 1
# else:
#     print("  ❌ OPENAI_API_KEY: NOT SET → Add to .env file")

total += 1
if os.getenv("TELEGRAM_ALLOWED_USERS") and os.getenv("TELEGRAM_ALLOWED_USERS") != "your_telegram_user_id_here":
    print("  ✅ TELEGRAM_ALLOWED_USERS: set")
    passed += 1
else:
    print("  ⚠️  TELEGRAM_ALLOWED_USERS: not set (bot will respond to everyone!)")

# ---- Test 2: Python imports ----
print("\n📦 Checking Python packages...")

total += 1
if test("langgraph", lambda: __import__('langgraph') and "installed"):
    passed += 1

total += 1
if test("langchain_groq", lambda: __import__('langchain_groq') and "installed"):
# if test("langchain_openai", lambda: __import__('langchain_openai') and "installed"):
    passed += 1

total += 1
if test("fastapi", lambda: __import__('fastapi') and "installed"):
    passed += 1

total += 1
if test("telegram bot", lambda: __import__('telegram') and "installed"):
    passed += 1

# ---- Test 3: File tools ----
print("\n📁 Testing file tools...")
from tools.files import create_file, list_files, read_file, delete_file

total += 1
if test("create file", lambda: create_file("_test_agent.txt", "test content")):
    passed += 1

total += 1
if test("list files", lambda: f"{len(list_files().get('files', []))} files found"):
    passed += 1

total += 1
if test("read file", lambda: read_file("_test_agent.txt").get("content") == "test content" and "content matches"):
    passed += 1

total += 1
if test("delete file", lambda: delete_file("_test_agent.txt")):
    passed += 1

# ---- Test 4: Agent brain ----
print("\n🧠 Testing agent brain (this may take 10-20 seconds)...")

total += 1
try:
    from agent.core import agent
    result = agent.invoke({
        "messages": [{"role": "user", "content": "list my files"}],
        "user_id": "test",
        "current_tool": None,
        "tool_params": None,
        "tool_result": None,
        "needs_confirmation": False,
        "confirmation_action": None
    })
    tool = result.get("current_tool", "unknown")
    print(f"  ✅ Agent brain: chose tool '{tool}'")
    passed += 1
except Exception as e:
    print(f"  ❌ Agent brain: {e}")
    if "openai" in str(e).lower() or "api" in str(e).lower():
        print("     → Check your OPENAI_API_KEY in .env")

# ---- Test 5: Gmail (optional) ----
print("\n📧 Testing Gmail (optional — skip if not set up yet)...")
if os.path.exists("credentials.json"):
    total += 1
    if test("gmail connection", lambda: __import__('tools.email', fromlist=['read_email']).read_email(max_results=1)):
        passed += 1
else:
    print("  ⏭️  Gmail: skipped (credentials.json not found)")
    print("     → Follow docs/SETUP_GMAIL.md when ready")

# ---- Summary ----
print("\n" + "="*50)
print(f"📊 RESULTS: {passed}/{total} tests passed")
print("="*50)

if passed == total:
    print("\n🎉 Everything is working! You're ready to build.")
    print("\nNext steps:")
    print("  1. Run Telegram bot:  python interfaces/telegram/bot.py")
    print("  2. Run API server:    python main.py")
    print("  3. Run WhatsApp:      cd interfaces/whatsapp && node index.js")
elif passed >= total * 0.7:
    print("\n✅ Most things are working. Check the ❌ items above.")
else:
    print("\n⚠️  Several things need attention. Fix the ❌ items above first.")

print()
