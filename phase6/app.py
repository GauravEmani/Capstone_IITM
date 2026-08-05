import os

import streamlit as st

from logging_config import LOG_FILE, REASONING_LOG_FILE, get_logger
# plain module import: streamlit runs this file directly, so phase5 is not a package
from orchestrator_agent import run_orchestrator_with_trace, memory, log_tool_call

logger = get_logger("app")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_PDF = os.path.join(BASE_DIR, "temp.pdf")

st.title("📄 Trade Document Copilot (Phase: LangChain Orchestrator + MCP)")
st.write("LLM decides which tools to call. Demonstrates correct vs incorrect tool usage with safeguards.")

uploaded_file = st.file_uploader("Upload a trade document (PDF)", type=["pdf"])
user_prompt = st.text_input("Enter your extraction prompt:", "Extract attributes from this trade confirmation")
lang = st.selectbox("Document language:", ["en", "es", "fr"])
mode = st.selectbox("Mode:", ["Correct", "Incorrect", "Reset Memory"])

if st.button("Run Orchestrator"):
    if mode == "Reset Memory":
        memory.reset_short_term()
        st.warning("Short-term memory reset.")
    elif uploaded_file:
        logger.info("Run requested | file=%s | mode=%s | lang=%s",
                    uploaded_file.name, mode, lang)

        with open(TEMP_PDF, "wb") as f:
            f.write(uploaded_file.read())
        logger.info("Saved upload to %s", TEMP_PDF)

        if mode == "Correct":
            with st.spinner("Agent is deciding which tools to use..."):
                result = run_orchestrator_with_trace(user_prompt, TEMP_PDF, lang)

            memory.add_short_term({
                "prompt": user_prompt,
                "file": uploaded_file.name,
                "lang": lang,
                "output": result["output"],
            })

            st.success("Correct Tool Selection Result:")
            st.text(result["output"])

            st.subheader("🧠 How the agent decided")
            st.caption(
                "Each step is one deliberation: what it was thinking, the tool it "
                "picked, and what came back."
            )
            st.code(result["trace"], language="text")

            with st.expander("Structured decision steps"):
                st.json(result["steps"])
        else:
            # Simulate incorrect tool call (e.g., Comprehend before Textract)
            log_tool_call("comprehend", "error", "Called before Textract")
            logger.warning("Incorrect-usage demo: calling comprehend before textract")
            from tools.comprehend_tool import ComprehendTool
            text = ComprehendTool().run("No text yet")
            st.error("Incorrect Tool Call Result:")
            st.text(text)
            st.caption(
                "Comprehend ran before any text existed, so it masked nothing. "
                "The failure is silent, which is exactly why the reasoning log matters."
            )
    else:
        logger.warning("Run requested with no file uploaded")
        st.warning("Please upload a PDF file.")

st.divider()
st.subheader("🔍 Memory State")
st.json(memory.get_context())

st.divider()
st.subheader("🔍 Demonstration")
st.markdown("""
**Multi-step reasoning:**  
- Agent decomposes: Textract → Translate → Comprehend → Extract.

**Memory:**  
- Short-term: last 10 interactions.  
- Long-term: durable facts (e.g., preferred language).  
- Reset: user can clear short-term memory.

**Correct Tool Usage:**  
- Textract → Translate (if needed) → Comprehend → Extract Attributes.

**Incorrect Tool Usage Example:**  
- Comprehend called before Textract (no text yet).
- Agent flags misuse.

**Safeguards:**  
- Max 5 tool calls to prevent loops.  
- Escalation when misuse or loops detected.  
- Logs stored in `logs/interactions.log`.
""")

st.divider()
st.subheader("📝 Logs")
st.caption(f"Full run log: `{os.path.relpath(LOG_FILE, BASE_DIR)}` · "
           f"Reasoning only: `{os.path.relpath(REASONING_LOG_FILE, BASE_DIR)}`")

if st.checkbox("Show recent reasoning log"):
    if os.path.exists(REASONING_LOG_FILE):
        with open(REASONING_LOG_FILE, "r", encoding="utf-8") as f:
            st.code("".join(f.readlines()[-100:]), language="text")
    else:
        st.info("No reasoning logged yet - run the orchestrator first.")
