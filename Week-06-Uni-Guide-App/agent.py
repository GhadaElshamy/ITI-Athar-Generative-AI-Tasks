"""The agent: conversation state + tool-calling loop, written from scratch.

Flow per student message (matches section 4 of the brief):
  1. receive message + history
  2. call the LLM with the tool definitions
  3. if the LLM asks for tool(s): run them, append the results, call the LLM again
  4. repeat until the LLM answers in plain text (or MAX_STEPS is reached)
"""
from __future__ import annotations

import json

import requests

import config
from tools import TOOL_DEFINITIONS, Toolbox

MAX_STEPS = 5          # safety cap on the tool loop
MAX_HISTORY = 30       # most recent user/assistant messages sent to the model


class LLMError(RuntimeError):
    pass


def call_llm(messages: list[dict], temperature: float, max_tokens: int, tools: list[dict] | None) -> dict:
    """One plain-HTTP request to an OpenAI-compatible /chat/completions endpoint."""
    headers = {"Content-Type": "application/json"}
    if config.LLM_API_KEY:
        headers["Authorization"] = f"Bearer {config.LLM_API_KEY}"
    payload = {
        "model": config.LLM_MODEL,
        "messages": messages,
        "temperature": temperature,
        config.LLM_MAX_TOKENS_PARAM: max_tokens,
    }
    if config.LLM_REASONING_EFFORT:
        payload["reasoning_effort"] = config.LLM_REASONING_EFFORT
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    try:
        url = f"{config.LLM_BASE_URL}/chat/completions"
        resp = requests.post(url, headers=headers, json=payload, timeout=120)
        # Some reasoning models reject a custom temperature: retry once without it.
        if resp.status_code == 400 and "temperature" in resp.text.lower():
            payload.pop("temperature", None)
            resp = requests.post(url, headers=headers, json=payload, timeout=120)
        # Token-limit parameter name differs between models: swap it and retry once.
        if resp.status_code == 400 and "max_tokens" in resp.text and "max_completion_tokens" in resp.text:
            payload["max_completion_tokens"] = payload.pop("max_tokens", max_tokens)
            resp = requests.post(url, headers=headers, json=payload, timeout=120)
        elif resp.status_code == 400 and "max_completion_tokens" in resp.text:
            payload["max_tokens"] = payload.pop("max_completion_tokens", max_tokens)
            resp = requests.post(url, headers=headers, json=payload, timeout=120)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]
    except requests.HTTPError as e:
        raise LLMError(f"Model request failed ({e.response.status_code}): {e.response.text[:300]}") from e
    except (requests.RequestException, KeyError, IndexError, ValueError) as e:
        raise LLMError(f"Model request failed: {e}") from e


def new_conversation(system_prompt: str) -> list[dict]:
    return [{"role": "system", "content": system_prompt}]


def run_turn(
    history: list[dict],
    user_text: str,
    toolbox: Toolbox,
    system_prompt: str,
    temperature: float,
    max_tokens: int,
    llm=call_llm,
) -> dict:
    """Process one student message.

    `history` is the persistent list [system, user, assistant, ...]; it is
    updated in place with the user message and the final assistant answer.
    Tool-call messages live only inside this turn (they are not stored), so the
    saved history stays small while the assistant's answers keep the facts.

    Returns {"answer": str, "sources": [...], "tool_events": [...]}.
    """
    history[0] = {"role": "system", "content": system_prompt}  # sidebar edits apply immediately
    history.append({"role": "user", "content": user_text})

    # Send the system prompt + the most recent messages.
    working = [history[0]] + [m for m in history[1:]][-MAX_HISTORY:]

    sources: list[dict] = []
    tool_events: list[dict] = []
    answer = ""

    for _ in range(MAX_STEPS):
        msg = llm(working, temperature, max_tokens, TOOL_DEFINITIONS)
        tool_calls = msg.get("tool_calls") or []

        if not tool_calls:
            answer = (msg.get("content") or "").strip()
            break

        # Keep the assistant's tool request in the working context.
        working.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": tool_calls})

        for call in tool_calls:
            name = call["function"]["name"]
            raw_args = call["function"].get("arguments", "{}")
            result_json = toolbox.run(name, raw_args)
            working.append({"role": "tool", "tool_call_id": call["id"], "name": name, "content": result_json})

            result = json.loads(result_json)
            tool_events.append({"tool": name, "arguments": raw_args, "result": result})
            if name == "search_university_docs":
                for r in result.get("results", []):
                    ref = {"source": r["source"], "section": r["section"], "page": r.get("page")}
                    if ref not in sources:
                        sources.append(ref)
    else:
        answer = "Sorry, I couldn't finish that request. Please try rephrasing it."

    history.append({"role": "assistant", "content": answer})
    return {"answer": answer, "sources": sources, "tool_events": tool_events}
