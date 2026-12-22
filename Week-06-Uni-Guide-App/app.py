"""UniGuide - Streamlit interface."""
import hashlib
import os

import streamlit as st

import config
from agent import LLMError, new_conversation, run_turn
from rag.chunking import chunk_blocks
from rag.document_loader import load_document
from rag.embeddings import EmbeddingError
from rag.retrieval import VectorStore
from tools import Toolbox

st.set_page_config(page_title="UniGuide - Academic Advisor", page_icon="🎓", layout="centered")

# ------------------------------------------------------------------ session state
if "system_prompt" not in st.session_state:
    st.session_state.system_prompt = config.DEFAULT_SYSTEM_PROMPT
if "messages" not in st.session_state:  # model-facing history: system/user/assistant
    st.session_state.messages = new_conversation(st.session_state.system_prompt)
if "display" not in st.session_state:  # UI-facing history incl. sources and tool events
    st.session_state.display = []
if "store" not in st.session_state:
    st.session_state.store = VectorStore.load(config.INDEX_PATH)  # reuse a previous index if present
    st.session_state.indexed_name = (
        st.session_state.store.chunks[0]["source"] if st.session_state.store and st.session_state.store.chunks else None
    )

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("🎓 UniGuide")

    if st.button("🗑️ New Conversation", use_container_width=True):
        st.session_state.messages = new_conversation(st.session_state.system_prompt)
        st.session_state.display = []
        st.rerun()

    st.subheader("Knowledge base")
    uploaded = st.file_uploader("Upload a university document", type=["docx", "txt", "pdf"])
    if uploaded is not None:
        data = uploaded.getvalue()
        digest = hashlib.sha256(data).hexdigest()
        if st.session_state.get("failed_digest") == digest:
            # Already tried and failed: don't re-send on every Streamlit rerun.
            st.error(st.session_state.get("failed_msg", "Indexing failed."))
            st.caption("Fix the problem, then re-upload the file (remove it with the x and add it again).")
        elif st.session_state.get("indexed_digest") != digest:
            with st.spinner("Extracting, chunking and embedding..."):
                try:
                    blocks = load_document(uploaded.name, data)
                    chunks = chunk_blocks(blocks, source=uploaded.name)
                    if not chunks:
                        raise ValueError("No readable text found in the document.")
                    store = VectorStore.build(chunks)
                    store.save(config.INDEX_PATH)
                    st.session_state.store = store
                    st.session_state.indexed_name = uploaded.name
                    st.session_state.indexed_digest = digest
                    st.success(f"Indexed {len(chunks)} chunks from {uploaded.name}")
                except (ValueError, RuntimeError, EmbeddingError) as e:
                    st.session_state.failed_digest = digest
                    st.session_state.failed_msg = str(e)
                    st.error(str(e))
    if st.session_state.store and len(st.session_state.store):
        st.caption(f"📄 Active: **{st.session_state.indexed_name}** ({len(st.session_state.store)} chunks)")
    else:
        st.caption("No document indexed yet.")

    st.subheader("Model settings")
    st.session_state.system_prompt = st.text_area("System prompt", st.session_state.system_prompt, height=220)
    temperature = st.slider("Temperature", 0.0, 1.5, 0.2, 0.05)
    max_tokens = st.number_input("Max output tokens", min_value=64, max_value=4096, value=800, step=64)
    st.caption(f"Model: `{config.LLM_MODEL}` · Embeddings: `{config.EMBEDDING_MODEL}`")

# ------------------------------------------------------------------ main chat
st.title("UniGuide · Academic Advisor")
st.caption("Hi, I'm Emma from Northstar University. Ask me about courses, policies, or your GPA.")

for m in st.session_state.display:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("sources"):
            with st.expander("📚 Sources retrieved"):
                for s in m["sources"]:
                    page = f", page {s['page']}" if s.get("page") else ""
                    st.markdown(f"- **{s['source']}** — {s['section']}{page}")
        if m.get("tool_events"):
            with st.expander("🔧 Tools used"):
                for ev in m["tool_events"]:
                    st.markdown(f"**{ev['tool']}**")
                    st.code(ev["arguments"], language="json")

if prompt := st.chat_input("Ask Emma a question..."):
    st.session_state.display.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    toolbox = Toolbox(st.session_state.store)
    with st.chat_message("assistant"):
        with st.spinner("Emma is thinking..."):
            try:
                out = run_turn(
                    st.session_state.messages,
                    prompt,
                    toolbox,
                    st.session_state.system_prompt,
                    temperature,
                    int(max_tokens),
                )
                entry = {"role": "assistant", "content": out["answer"], "sources": out["sources"], "tool_events": out["tool_events"]}
            except (LLMError, EmbeddingError) as e:
                # roll back the unanswered user message so history stays consistent
                if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
                    st.session_state.messages.pop()
                entry = {"role": "assistant", "content": f"⚠️ {e}"}
    st.session_state.display.append(entry)
    st.rerun()
