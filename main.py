# main.py
# ============================================
# API SERVER — The bridge between WhatsApp and the Agent
# ============================================
#
# HOW IT WORKS:
# - This is a simple web server
# - WhatsApp bridge (Node.js) sends messages HERE
# - This server passes them to the agent brain
# - Returns the response back to WhatsApp
#
# HOW TO RUN:
#   python main.py
#
# Then test it:
#   curl -X POST http://localhost:8000/agent/run \
#     -H "Content-Type: application/json" \
#     -H "x-api-key: my-secret-weekend-key" \
#     -d '{"message": "list my files", "user_id": "test", "interface": "api"}'
#
# ============================================

from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv
import os
import uvicorn

load_dotenv()

# Import agent
from agent.core import agent, AgentState
from memory.store import get_history, save_history

# ============================================
# CREATE THE APP
# ============================================
app = FastAPI(
    title="Weekend Agent API",
    description="AI agent API for WhatsApp and other interfaces",
    version="1.0.0"
)

# Allow cross-origin requests (needed for desktop app later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================
# REQUEST/RESPONSE MODELS
# ============================================
class AgentRequest(BaseModel):
    message: str                    # The user's message
    user_id: str                    # Who is asking
    interface: str = "api"          # Where it came from (whatsapp, api, etc)
    confirmed: bool = False         # Did user confirm a risky action?

class AgentResponse(BaseModel):
    reply: str                      # Response to send back
    needs_confirmation: bool        # Does agent need approval?
    action_description: Optional[str]  # What it wants to do (if risky)
    user_id: str


# ============================================
# SECURITY: API Key check
# ============================================
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "dev-secret")

def verify_api_key(x_api_key: str = Header(None)):
    if x_api_key != INTERNAL_API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key. Set x-api-key header."
        )


# ============================================
# ROUTES
# ============================================

@app.get("/")
async def root():
    """Health check — visit this to confirm server is running"""
    return {
        "status": "running",
        "message": "Weekend Agent API is up!",
        "endpoints": {
            "run": "POST /agent/run",
            "health": "GET /health"
        }
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/agent/run", response_model=AgentResponse)
async def run_agent(
    request: AgentRequest,
    x_api_key: str = Header(None)
):
    """
    Main endpoint — send a message, get a response.

    Headers required:
        x-api-key: your INTERNAL_API_KEY from .env

    Body:
        message: what the user said
        user_id: who is asking (phone number, chat ID, etc)
        interface: whatsapp / telegram / api
        confirmed: true if user confirmed a risky action
    """

    # Security check
    if x_api_key != INTERNAL_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

    # Get conversation history
    history = get_history(request.user_id)

    # Build the message
    user_message = request.message
    if request.confirmed:
        user_message += " [USER HAS CONFIRMED THIS ACTION - proceed without asking again]"

    history = history + [{"role": "user", "content": user_message}]

    # Build agent state
    initial_state: AgentState = {
        "messages": history,
        "user_id": request.user_id,
        "current_tool": None,
        "tool_params": None,
        "tool_result": None,
        "needs_confirmation": False,
        "confirmation_action": None
    }

    try:
        # Run the agent
        result = agent.invoke(initial_state)

        # Check if confirmation is needed
        if result["needs_confirmation"]:
            return AgentResponse(
                reply=f"⚠️ I need your approval to: {result.get('confirmation_action', 'perform an action')}",
                needs_confirmation=True,
                action_description=result.get("confirmation_action"),
                user_id=request.user_id
            )

        # Save conversation history
        save_history(request.user_id, result["messages"])

        # Get last assistant message
        last_reply = "Done!"
        for msg in reversed(result["messages"]):
            if msg["role"] == "assistant":
                last_reply = msg["content"]
                break

        return AgentResponse(
            reply=last_reply,
            needs_confirmation=False,
            action_description=None,
            user_id=request.user_id
        )

    except Exception as e:
        print(f"Agent error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {str(e)}"
        )


# ============================================
# RUN THE SERVER
# ============================================
if __name__ == "__main__":
    print("\n🚀 Starting Weekend Agent API Server...")
    print("   URL: http://localhost:8000")
    print("   Docs: http://localhost:8000/docs")
    print("   Press Ctrl+C to stop\n")

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True  # Auto-restarts when you save changes
    )
