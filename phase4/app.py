import os
import streamlit as st
from agent import RAGAgent
from rag_store import upload_document_to_store

st.set_page_config(page_title="Trade Document Copilot - Phase 3", layout="wide")

st.title("📄 Trade Document Copilot (Phase 3: RAG)")
st.write("Compare Baseline vs RAG outputs for trade document queries.")

agent = RAGAgent()

with st.sidebar:
    st.header("📤 Upload Document")
    st.caption("Add a new SOP or trade document to the vector store before asking questions.")
    uploaded_sop = st.file_uploader(
        "Choose a PDF/TXT/MD document",
        type=["pdf", "txt", "md"],
    )
    if st.button("Upload to Vector Store"):
        if uploaded_sop is not None:
            temp_path = os.path.join(os.path.dirname(__file__), "data", "temp_upload")
            os.makedirs(os.path.dirname(temp_path), exist_ok=True)
            with open(temp_path, "wb") as f:
                f.write(uploaded_sop.read())

            try:
                result = upload_document_to_store(temp_path, uploaded_sop.name)
                st.success(f"Uploaded and indexed {result['filename']} ({result['indexed_chunks']} chunks)")
            except Exception as exc:
                st.error(f"Upload failed: {exc}")
        else:
            st.warning("Please choose a document first.")

user_input = st.text_input("Enter your query or message:")

col1, col2 = st.columns(2)

if st.button("Run Vector Search"):
    if user_input.strip():
        baseline_response = agent.generate_response(user_input, strategy="baseline")
        rag_response = agent.generate_response(user_input, strategy="rag")

        with col1:
            st.subheader("Baseline Response")
            st.info(baseline_response)

        with col2:
            st.subheader("RAG Response")
            st.success(rag_response)
    else:
        st.warning("Please enter a query before running comparison.")

st.divider()
st.subheader("🔍 Improvements vs Limitations")
st.markdown("""
**Improvements with RAG:**
- Embeddings + semantic search enable SOP/data reference.
- Responses grounded in actual documents.
- Clear fallback when no SOP is found.

**New Failure Modes:**
- Retrieval may return irrelevant SOPs if embeddings overlap.
- Large SOPs may exceed context window.
- Missing SOPs → fallback to escalation, no automation.
""")

st.divider()
st.caption("Logs are saved in `logs/interactions.log` for review.")
