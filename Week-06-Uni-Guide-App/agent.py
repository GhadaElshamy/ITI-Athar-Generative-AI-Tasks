"""The agent: conversation state + tool-calling loop, written from scratch.

Flow per student message (matches section 4 of the brief):
  1. receive message + history
  2. call the LLM with the tool definitions
  3. if the LLM asks for tool(s): run them, append the results, call the LLM again
  4. repeat until the LLM answers in plain text (or MAX_STEPS is reached)
"""
from __future__ import annotations

import json

import openai

import clients
import config
from tools import TOOL_DEFINITIONS, Toolbox

MAX_STEPS = 5          # safety cap on the tool loop
MAX_HISTORY = 30       # most recent user/assistant messages sent to the model


class LLMError(RuntimeError):
    pass


def call_llm(messages: list[dict], temperature: float, max_tokens: int, tools: list[dict] | None) -> dict:
    """One chat-completions request through the OpenAI SDK. Returns the assistant message as a dict."""
    try:
        client = clients.llm_client()
    except clients.ConfigError as e:
        raise LLMError(str(e)) from e

    kwargs: dict = {"model": config.LLM_MODEL, "messages": messages, "temperature": temperature}
    extra: dict = {config.LLM_MAX_TOKENS_PARAM: max_tokens}  # passed raw so any SDK version works
    if config.LLM_REASONING_EFFORT:
        extra["reasoning_effort"] = config.LLM_REASONING_EFFORT
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"

    for _ in range(3):
        try:
            resp = client.chat.completions.create(**kwargs, extra_body=extra)
            return resp.choices[0].message.model_dump(exclude_none=True)
        except openai.BadRequestError as e:
            text = str(e).lower()
            # Models disagree about parameters: adapt once and retry.
            if "temperature" in text and "temperature" in kwargs:
                kwargs.pop("temperature")
            elif "max_tokens" in extra and "max_completion_tokens" in text:
                extra["max_completion_tokens"] = extra.pop("max_tokens")
            elif "max_completion_tokens" in extra and "max_completion_tokens" in text:
                extra["max_tokens"] = extra.pop("max_completion_tokens")
            else:
                raise LLMError(f"Model request failed {clients.describe_error(e)}") from e
        except openai.OpenAIError as e:
            raise LLMError(f"Model request failed {clients.describe_error(e)}") from e
    raise LLMError("Model request failed: the API kept rejecting the request parameters.")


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
