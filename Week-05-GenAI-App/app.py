
import json
import os
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from tools import TOOL_DEFINITIONS, TOOL_FUNCTIONS

load_dotenv()

MODEL="gpt-6-luna"
client = OpenAI()



MAX_STEPS = 5

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful assistant. Use the calculator tool for any arithmetic, "
    "lookup_order for order questions and get_current_datetime for the date or time. "
    "If a tool returns an error, explain it simply to the user."
)


def run_tool(name, arguments_json):
    
    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return f"Error: unknown tool '{name}'"
    try:
        args = json.loads(arguments_json or "{}")
        return str(func(**args))
    except Exception as e:
        return f"Error while running {name}: {e}"


def run_agent(messages, temperature, max_tokens):
    for _ in range(MAX_STEPS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOL_DEFINITIONS,
            temperature=temperature,
            max_completion_tokens=max_tokens,
            reasoning_effort="none",
        )
        msg = response.choices[0].message

        # Case 1: plain answer.
        if not msg.tool_calls:
            messages.append({"role": "assistant", "content": msg.content or ""})
            return

        # Case 2: the model asked for tools. Store its request as a plain dict.
        messages.append({
            "role": "assistant",
            "content": msg.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in msg.tool_calls
            ],
        })

        # Run each tool and send each result back, linked by tool_call_id.
        for tc in msg.tool_calls:
            result = run_tool(tc.function.name, tc.function.arguments)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

    messages.append({
        "role": "assistant",
        "content": "I stopped because too many tool steps were needed. Please rephrase your question.",
    })


# ---------------- UI ----------------
st.title("Chat and Agent Awhatpp")

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": DEFAULT_SYSTEM_PROMPT}]

with st.sidebar:
    st.header("Settings")
    system_prompt = st.text_area("System prompt", value=DEFAULT_SYSTEM_PROMPT, height=200)
    temperature = st.slider("Temperature", 0.0, 2.0, 0.3, 0.1)
    max_tokens = st.number_input("Max tokens", min_value=50, max_value=4000, value=500, step=50)
    if st.button("New conversation"):
        st.session_state.messages = [{"role": "system", "content": system_prompt}]
        st.rerun()

st.session_state.messages[0]["content"] = system_prompt

# Redraw history, including a small note for each tool used.
for msg in st.session_state.messages:
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.write(msg["content"])
    elif msg["role"] == "assistant":
        with st.chat_message("assistant"):
            for tc in msg.get("tool_calls", []):
                st.caption(f"🔧 {tc['function']['name']}({tc['function']['arguments']})")
            if msg.get("content"):
                st.write(msg["content"])

user_input = st.chat_input("Ask something")
if user_input:
    checkpoint = len(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    try:
        with st.spinner("Thinking..."):
            run_agent(st.session_state.messages, temperature, int(max_tokens))
    except Exception as e:
        # Drop the half-finished turn so the history stays valid.
        del st.session_state.messages[checkpoint:]
        st.error(f"Model call failed: {e}")
    else:
        st.rerun()