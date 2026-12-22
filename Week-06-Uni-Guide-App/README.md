# UniGuide – Academic Advisor Agent

Streamlit app where **Emma**, an academic advisor at Northstar University, answers questions from an
uploaded university document (RAG) and calculates GPA (tool). The agent loop, chunking, embeddings
storage and retrieval are all implemented by hand – no LangChain/LlamaIndex/etc. The official `openai` Python SDK is used only as the client
for the model and embedding endpoints.

## Setup
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then fill in your values
streamlit run app.py
```

### Choosing a model provider
The app uses the OpenAI SDK. `LLM_BASE_URL` is optional: leave it empty for OpenAI, or point it at any
OpenAI-compatible server (e.g. Ollama) that supports **tool calling** and **embeddings**.

**Hosted (OpenAI, gpt-6-luna)**
```
LLM_API_KEY=sk-...
LLM_MODEL=gpt-6-luna
LLM_REASONING_EFFORT=none          # needed for tool calling on Chat Completions
LLM_MAX_TOKENS_PARAM=max_completion_tokens
EMBEDDING_MODEL=text-embedding-3-small   # gpt-6-luna itself has no embeddings
```

**Free/local (Ollama)** – install Ollama, then `ollama pull llama3.1` and `ollama pull nomic-embed-text`
```
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=llama3.1
LLM_REASONING_EFFORT=
LLM_MAX_TOKENS_PARAM=max_tokens
EMBEDDING_MODEL=nomic-embed-text
```

## Using it
1. Upload `sample_docs/Computer_Science_Student_Guide.docx` in the sidebar (replace with the official sample from your course if you have it).
2. Ask: *"What is the minimum attendance requirement?"* – see the answer plus **Sources retrieved**.
3. Ask: *"Calculate my GPA: 3.7 for 3 credits and 3.0 for 3 credits."* → 3.35.
4. **New Conversation** clears history; the sidebar edits the system prompt, temperature and max tokens.

## Architecture
| File | Role |
|---|---|
| `app.py` | Streamlit UI, session state, sidebar controls |
| `agent.py` | Message list + tool-calling loop (`run_turn`) |
| `tools.py` | Tool JSON schemas, `calculate_gpa`, `search_university_docs`, safe dispatcher |
| `rag/document_loader.py` | DOCX/TXT/PDF → text blocks with section headings (tables kept) |
| `rag/chunking.py` | Section-aware chunking (~900 chars, line overlap) + metadata |
| `clients.py` | Builds the OpenAI SDK clients, readable error messages |
| `rag/embeddings.py` | SDK embeddings call, L2-normalised vectors |
| `rag/retrieval.py` | NumPy vector store (saved to `data/index.*`), cosine-similarity search |

### How the agent picks and runs tools
1. The system prompt (Emma's persona and grounding rules) + recent history + both tool schemas are sent to the model.
2. The model decides: reply directly (greetings), or return `tool_calls`.
3. `Toolbox.run` parses the JSON arguments (never `eval`), validates them, runs the Python function and returns JSON.
4. The tool result is appended as a `tool` message and the model is called again; this repeats (max 5 steps) until it writes the final answer.

### How RAG retrieves
Upload → extract text (headings/tables) → chunk by section → embed each chunk → store vectors + metadata →
at question time embed the query → dot-product with all (normalised) vectors = cosine similarity → top-k chunks
go back to the model as the tool result, with source + section so it can cite them.

## Tests
`python -m tests.test_sdk` – the real SDK against a mocked HTTP layer (errors, parameter fallbacks).
`python -m tests.test_offline` – runs GPA, chunking, retrieval and the agent loop with fake embeddings/LLM (no API key needed).

## Security
Secrets live only in `.env` (git-ignored); `.env.example` has names only. Tool arguments are parsed with `json.loads` and validated.
