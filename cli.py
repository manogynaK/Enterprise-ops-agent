# cli.py — test your agent from the terminal
from dotenv import load_dotenv
load_dotenv()

from agent.core import agent, AgentState

print("🤖 Enterprise Ops Agent — CLI Mode")
print("Type 'quit' to exit\n")

history = []
user_id = "cli_user"

while True:
    user_input = input("You: ").strip()
    
    if user_input.lower() in ["quit", "exit"]:
        print("Bye!")
        break
    
    if not user_input:
        continue

    history.append({"role": "user", "content": user_input})

    state: AgentState = {
        "messages": history,
        "user_id": user_id,
        "current_tool": None,
        "tool_params": None,
        "tool_result": None,
        "needs_confirmation": False,
        "confirmation_action": None
    }

    result = agent.invoke(state)

    # Handle confirmation requests
    if result["needs_confirmation"]:
        print(f"\n⚠️  Agent wants to: {result['confirmation_action']}")
        confirm = input("Type 'yes' to confirm or anything else to cancel: ").strip()
        
        if confirm.lower() == "yes":
            # Re-run with confirmation
            history.append({
                "role": "user", 
                "content": user_input + " [USER HAS CONFIRMED THIS ACTION - proceed]"
            })
            state["messages"] = history
            state["needs_confirmation"] = False
            result = agent.invoke(state)
        else:
            print("Agent: Okay, cancelled.\n")
            history.pop()  # remove the unconfirmed message
            continue

    # Get the reply
    reply = ""
    for msg in reversed(result["messages"]):
        if msg["role"] == "assistant":
            reply = msg["content"]
            break

    if reply:
        print(f"\nAgent: {reply}\n")
        history = result["messages"]