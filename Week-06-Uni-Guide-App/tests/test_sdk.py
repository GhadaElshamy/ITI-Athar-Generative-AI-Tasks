"""SDK-path tests: the real openai client talks to a mocked HTTP transport (no network/key)."""
import json
import httpx
from openai import OpenAI

import agent, clients, config
from rag import embeddings

seen = []
def handler(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content)
    seen.append((request.url.path, body))
    if request.url.path.endswith("/embeddings"):
        if body["model"] == "no-credit":
            return httpx.Response(429, json={"error": {"message": "You have no credits remaining.", "type": "insufficient_quota", "code": "credit_balance_exhausted"}})
        return httpx.Response(200, json={"object": "list", "model": body["model"], "usage": {"prompt_tokens": 1, "total_tokens": 1},
            "data": [{"object": "embedding", "index": i, "embedding": [3.0, 4.0]} for i, _ in enumerate(body["input"])]})
    # chat
    if "max_tokens" in body:
        return httpx.Response(400, json={"error": {"message": "Unsupported parameter: 'max_tokens' is not supported with this model. Use 'max_completion_tokens' instead.", "type": "invalid_request_error", "param": "max_tokens", "code": "unsupported_parameter"}})
    msg = {"role": "assistant", "content": None, "tool_calls": [{"id": "call_1", "type": "function",
           "function": {"name": "calculate_gpa", "arguments": "{}"}}]} if body.get("tools") and "tool" in body["messages"][-1]["content"] else {"role": "assistant", "content": "hello"}
    return httpx.Response(200, json={"id": "x", "object": "chat.completion", "created": 0, "model": body["model"],
        "choices": [{"index": 0, "finish_reason": "stop", "message": msg}]})

mock = OpenAI(api_key="k", base_url="http://mock/v1", http_client=httpx.Client(transport=httpx.MockTransport(handler)), max_retries=0)
clients.llm_client = lambda: mock
clients.embedding_client = lambda: mock

# 1. chat works, and a 'max_tokens' rejection is auto-corrected to max_completion_tokens
config.LLM_MAX_TOKENS_PARAM = "max_tokens"
out = agent.call_llm([{"role": "user", "content": "hi"}], 0.2, 100, None)
assert out["content"] == "hello", out
assert "max_completion_tokens" in seen[-1][1] and "max_tokens" not in seen[-1][1]
# 2. tool calls come back as plain dicts the agent loop understands
out = agent.call_llm([{"role": "user", "content": "use a tool"}], 0.2, 100, agent.TOOL_DEFINITIONS)
assert out["tool_calls"][0]["function"]["name"] == "calculate_gpa"
# 3. embeddings: normalised vectors; quota error is readable
config.EMBEDDING_MODEL = "text-embedding-3-small"
v = embeddings.embed_texts(["a", "b"])
assert v.shape == (2, 2) and abs(float((v[0] ** 2).sum()) - 1) < 1e-6
config.EMBEDDING_MODEL = "no-credit"
try:
    embeddings.embed_texts(["a"]); raise SystemExit("should fail")
except embeddings.EmbeddingError as e:
    assert "no available credit" in str(e); print("quota msg:", e)
# 4. missing key gives a clear config error
import importlib; importlib.reload(clients)
config.LLM_API_KEY, config.LLM_BASE_URL = "", ""
try: clients.llm_client(); raise SystemExit("should fail")
except clients.ConfigError as e: print("config msg:", e)
print("SDK TESTS PASSED")
