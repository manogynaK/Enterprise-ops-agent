# agent/core.py
# ============================================
# THE BRAIN — Reads your message, decides what to do
# ============================================
#
# HOW IT WORKS (simple version):
# 1. You send a message: "send email to john@gmail.com saying hi"
# 2. The PLANNER reads it and thinks: "I need the send_email tool"
# 3. The SAFETY GATE checks: "send_email is risky, ask user first"
# 4. If confirmed → EXECUTOR runs the tool
# 5. RESPONDER formats the result into a nice message back to you
#
# ============================================

from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from typing import TypedDict, List, Optional
from dotenv import load_dotenv
import json
import os

load_dotenv()

# ---- What the agent remembers at each step ----
class AgentState(TypedDict):
    messages: List[dict]           # full conversation history
    user_id: str                   # who is talking
    current_tool: Optional[str]    # what tool to use
    tool_params: Optional[dict]    # what to pass to the tool
    tool_result: Optional[str]     # what the tool returned
    needs_confirmation: bool       # should we ask user first?
    confirmation_action: Optional[str]  # description of what we'll do

# ---- Actions that are RISKY and need user approval ----
HIGH_RISK_ACTIONS = [
    "send_email",    # can't unsend
    "delete_file",   # can't undelete
    "move_file",     # changes things permanently
]

# ---- The LLM (the actual AI model) ----
# llm = ChatOpenAI(
#     model="gpt-4o-mini",   # cheap and fast, works great
#     temperature=0           # deterministic - less random
# )
llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
# ============================================
# NODE 1: PLANNER
# Reads the message, decides which tool to use
# ============================================
def planner(state: AgentState) -> AgentState:
    system_prompt = """You are a helpful business assistant.
    
Read the user's message and decide what to do.

Available tools:
- send_email: Send an email (needs: to, subject, body)
- read_email: Read inbox emails (needs: max_results)  
- list_files: List files in workspace (needs: nothing)
- read_file: Read a file's contents (needs: filename)
- create_file: Create a new file (needs: filename, content)
- delete_file: Delete a file (needs: filename)
- move_file: Move/rename a file (needs: src, dst)
- search_files: Search files by name (needs: query)
- chat: Just have a conversation (needs: nothing)

# Respond ONLY with valid JSON, no other text:
CRITICAL: You MUST respond with ONLY a valid JSON object. No explanation, no text before or after, no markdown, no backticks. Just the raw JSON object starting with { and ending with }.
{
  "tool": "tool_name",
  "params": {"param1": "value1"},
  "reasoning": "brief explanation of why"
}

Examples:
User: "list my files"
Response: {"tool": "list_files", "params": {}, "reasoning": "user wants to see files"}

User: "send email to boss@company.com about meeting tomorrow"
Response: {"tool": "send_email", "params": {"to": "boss@company.com", "subject": "Meeting Tomorrow", "body": "Hi, just a reminder about our meeting tomorrow."}, "reasoning": "user wants to send email"}

User: "what can you do?"
Response: {"tool": "chat", "params": {}, "reasoning": "general question, no tool needed"}

User: "search for files with sales in the name"
Response: {"tool": "search_files", "params": {"query": "sales"}, "reasoning": "user wants to search files"}
"""

    # Build messages list for the LLM
    messages_for_llm = [{"role": "system", "content": system_prompt}]
    messages_for_llm += state["messages"]

    # Ask the LLM
    response = llm.invoke(messages_for_llm)

    # Parse the JSON response
    try:
        # Clean up response in case there are backticks
        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        decision = json.loads(content.strip())
    except Exception as e:
        print(f"Planner parsing error: {e}")
        print(f"Raw response: {response.content}")
        decision = {
            "tool": "chat",
            "params": {},
            "reasoning": "Could not parse, falling back to chat"
        }

    tool = decision.get("tool", "chat")
    params = decision.get("params", {})

    # Check if this action is risky
    is_risky = tool in HIGH_RISK_ACTIONS

    # Build a human-readable description of the action
    action_description = build_action_description(tool, params)

    return {
        **state,
        "current_tool": tool,
        "tool_params": params,
        "needs_confirmation": is_risky,
        "confirmation_action": action_description if is_risky else None
    }

def build_action_description(tool: str, params: dict) -> str:
    """Makes a human-readable description of what the agent will do"""
    descriptions = {
        "send_email": f"Send an email to {params.get('to', '?')} with subject '{params.get('subject', '?')}'",
        "delete_file": f"Permanently delete the file '{params.get('filename', '?')}'",
        "move_file": f"Move '{params.get('src', '?')}' to '{params.get('dst', '?')}'",
    }
    return descriptions.get(tool, f"Run {tool} with {params}")

# ============================================
# DECISION: Should we ask for confirmation?
# ============================================
def should_confirm(state: AgentState) -> str:
    """
    This is the SAFETY GATE.
    Returns 'ask_user' for risky actions, 'execute' for safe ones.
    """
    if state["needs_confirmation"]:
        return "ask_user"
    return "execute"

# ============================================
# NODE 2: EXECUTOR
# Actually runs the tool
# ============================================
def executor(state: AgentState) -> AgentState:
    from tools.email import send_email, read_email
    from tools.files import (list_files, read_file, create_file,
                              delete_file, move_file, search_files)

    tool = state["current_tool"]
    params = state["tool_params"] or {}

    # Map tool names to actual functions
    tool_map = {
        "send_email": send_email,
        "read_email": read_email,
        "list_files": list_files,
        "read_file": read_file,
        "create_file": create_file,
        "delete_file": delete_file,
        "move_file": move_file,
        "search_files": search_files,
        "chat": lambda **k: {"message": "How can I help you?"}
    }

    tool_fn = tool_map.get(tool)

    if not tool_fn:
        result = {"error": f"Unknown tool: {tool}"}
    else:
        try:
            result = tool_fn(**params)
        except Exception as e:
            result = {"error": str(e)}

    return {
        **state,
        "tool_result": json.dumps(result, default=str)
    }

# ============================================
# NODE 3: RESPONDER
# Turns the tool result into a nice message
# ============================================
def responder(state: AgentState) -> AgentState:
    tool_result = state.get("tool_result", "{}")
    last_user_message = ""

    # Find the last user message
    for msg in reversed(state["messages"]):
        if msg["role"] == "user":
            last_user_message = msg["content"]
            break

    system_prompt = f"""You are a helpful assistant.

The user asked: "{last_user_message}"
The tool returned this result: {tool_result}

Write a friendly, concise response to the user based on this result.
- If it's a list of files, format them nicely
- If it's emails, summarize them clearly  
- If an action succeeded, confirm it happened
- If there was an error, explain it simply
- Keep it short and clear
"""

    response = llm.invoke([{"role": "system", "content": system_prompt}])
    reply = response.content

    # Add the reply to conversation history
    updated_messages = state["messages"] + [
        {"role": "assistant", "content": reply}
    ]

    return {
        **state,
        "messages": updated_messages
    }

# ============================================
# BUILD THE GRAPH (connect all the nodes)
# ============================================
graph = StateGraph(AgentState)

# Add all nodes
graph.add_node("planner", planner)
graph.add_node("executor", executor)
graph.add_node("responder", responder)

# Set starting point
graph.set_entry_point("planner")

# After planning: check if we need confirmation
graph.add_conditional_edges(
    "planner",
    should_confirm,
    {
        "ask_user": END,      # Stop here, let interface ask user
        "execute": "executor" # Safe to run, go ahead
    }
)

# After executing: format the response
graph.add_edge("executor", "responder")
graph.add_edge("responder", END)

# Compile the graph into a runnable agent
agent = graph.compile()


# ============================================
# QUICK TEST — run this file directly to test
# ============================================
if __name__ == "__main__":
    print("Testing the agent brain...\n")

    test_state = {
        "messages": [{"role": "user", "content": "list my files"}],
        "user_id": "test_user",
        "current_tool": None,
        "tool_params": None,
        "tool_result": None,
        "needs_confirmation": False,
        "confirmation_action": None
    }

    result = agent.invoke(test_state)

    print(f"Tool chosen: {result['current_tool']}")
    print(f"Needs confirmation: {result['needs_confirmation']}")
    if result['messages'][-1]['role'] == 'assistant':
        print(f"Response: {result['messages'][-1]['content']}")
    print("\n✅ Brain is working!")
