"""Offline checks: no network or API key needed (fake embeddings + scripted fake LLM)."""
import hashlib, json, re
import numpy as np

import rag.retrieval as retrieval
from rag.chunking import chunk_blocks
from rag.document_loader import load_document
from agent import new_conversation, run_turn
from tools import Toolbox, calculate_gpa

DIM = 512
def fake_embed(texts):
    out = np.zeros((len(texts), DIM), dtype="float32")
    for i, t in enumerate(texts):
        for w in re.findall(r"[a-z0-9]+", t.lower()):
            out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % DIM] += 1
    n = np.linalg.norm(out, axis=1, keepdims=True); n[n == 0] = 1
    return out / n
retrieval.embed_texts = fake_embed  # swap the network call for a local one

# --- GPA
assert calculate_gpa([{"grade_points": 3.7, "credits": 3}, {"grade_points": 3.0, "credits": 3}])["gpa"] == 3.35
assert "error" in calculate_gpa([{"grade_points": 9, "credits": 3}])
assert "error" in calculate_gpa([{"grade_points": 3, "credits": 0}])
assert "error" in calculate_gpa("__import__('os')")
print("GPA ok")

# --- extraction + chunking + retrieval
path = "sample_docs/Computer_Science_Student_Guide.docx"
blocks = load_document(path, open(path, "rb").read())
chunks = chunk_blocks(blocks, source="Computer_Science_Student_Guide.docx")
print(f"{len(blocks)} blocks -> {len(chunks)} chunks; sections:", [c["section"] for c in chunks])
store = retrieval.VectorStore.build(chunks)
top = store.search("minimum attendance requirement", top_k=1)[0]
assert top["section"].startswith("1. Attendance") and "75%" in top["text"], top
top = store.search("prerequisites for Machine Learning", top_k=2)
assert any("CS102" in h["text"] and "STAT201" in h["text"] for h in top)
top = store.search("How many credits is Database Systems", top_k=2)
assert any("Database Systems" in h["text"] and "Credits: 3" in h["text"] for h in top)
store.save("/tmp/idx"); assert len(retrieval.VectorStore.load("/tmp/idx")) == len(store)
print("RAG ok")

# --- agent loop with a scripted LLM
def fake_llm(messages, temperature, max_tokens, tools):
    last = messages[-1]
    if last["role"] == "tool":
        return {"role": "assistant", "content": "Based on the tool result: " + last["content"][:60]}
    text = last["content"].lower()
    if "attendance" in text:
        return {"role": "assistant", "content": None, "tool_calls": [{"id": "c1", "type": "function",
                "function": {"name": "search_university_docs", "arguments": json.dumps({"query": "attendance requirement"})}}]}
    if "gpa" in text:
        return {"role": "assistant", "content": None, "tool_calls": [{"id": "c2", "type": "function",
                "function": {"name": "calculate_gpa", "arguments": json.dumps({"courses": [{"grade_points": 3.7, "credits": 3}, {"grade_points": 3.0, "credits": 3}]})}}]}
    return {"role": "assistant", "content": "Nice to meet you!"}

tb = Toolbox(store)
hist = new_conversation("sys")
r = run_turn(hist, "Hello, my name is Sara. I am a second-year student.", tb, "sys", 0.2, 500, llm=fake_llm)
assert r["tool_events"] == [] and r["answer"] == "Nice to meet you!"
r = run_turn(hist, "What is the minimum attendance?", tb, "sys", 0.2, 500, llm=fake_llm)
assert r["tool_events"][0]["tool"] == "search_university_docs" and r["sources"][0]["section"].startswith("1.")
r = run_turn(hist, "Calculate my GPA", tb, "sys", 0.2, 500, llm=fake_llm)
assert r["tool_events"][0]["result"]["gpa"] == 3.35
assert [m["role"] for m in hist] == ["system", "user", "assistant"] * 1 + ["user", "assistant", "user", "assistant"]
assert "Sara" in hist[1]["content"]          # earlier details stay in history
print("Agent loop ok\nALL PASSED")
