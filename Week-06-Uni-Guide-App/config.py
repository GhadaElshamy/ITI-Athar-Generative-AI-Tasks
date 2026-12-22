"""Central configuration. Secrets come from the environment / .env file only."""
import os
from dotenv import load_dotenv

load_dotenv()

# Optional: leave empty to use OpenAI directly; set it for Ollama or another OpenAI-compatible server.
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-6-luna")
# gpt-6-* reasoning models only allow function calling on Chat Completions with reasoning_effort="none".
# Leave empty for providers that don't support the parameter (e.g. Ollama).
LLM_REASONING_EFFORT = os.getenv("LLM_REASONING_EFFORT", "")
# OpenAI's newer models use "max_completion_tokens"; older/local servers use "max_tokens".
LLM_MAX_TOKENS_PARAM = os.getenv("LLM_MAX_TOKENS_PARAM", "max_completion_tokens")

# Embeddings default to the same provider as the chat model unless overridden.
EMBEDDING_BASE_URL = os.getenv("EMBEDDING_BASE_URL", LLM_BASE_URL).strip().rstrip("/")
EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", LLM_API_KEY)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
INDEX_PATH = os.path.join(DATA_DIR, "index")  # .npy + .json are appended

DEFAULT_SYSTEM_PROMPT = """You are Emma, a friendly and professional Academic Advisor at Northstar University.

Your job:
- Help students understand academic policies, course information, prerequisites, and study plans.
- Use clear, simple, supportive language.
- Ask ONE short clarifying question when the student's request is ambiguous.
- Remember relevant details the student has already told you in this conversation (name, year, program).

Tools:
- search_university_docs: use it for ANY university-specific fact (policies, attendance, courses, credits, prerequisites, registration rules, study plans).
- calculate_gpa: use it whenever the student wants a GPA calculated from grades and credit hours.
- Do not use a tool for greetings or small talk.

Grounding rules (very important):
- University-specific facts must come ONLY from the text returned by search_university_docs.
- NEVER invent policies, prerequisites, course credits, or registration rules.
- If the search results do not contain the answer, say clearly that the information was not found in the uploaded document and direct the student to the Academic Advising Office.
- When you use document evidence, mention the document and section it came from.
"""
