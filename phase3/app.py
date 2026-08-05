import streamlit as st
from agent import SmartAgent

st.set_page_config(page_title="Trade Document Copilot - Smart Agent", layout="centered")

st.title("📄 Trade Document Copilot (Smart Agent)")
st.write("Phase 2: LLM-enabled agent with prompt strategies.")

agent = SmartAgent()

user_input = st.text_input("Enter your query or message:")
uploaded_file = st.file_uploader("Upload a trade document (PDF)", type=["pdf"])
strategy = st.selectbox("Choose prompt strategy:", ["default", "detailed", "strict"])

if st.button("Submit"):
    if user_input.strip() or uploaded_file:
        response = agent.generate_response(user_input, uploaded_file, strategy=strategy)
        st.success(response)
    else:
        st.warning("Please enter a message or upload a file before submitting.")

st.divider()
st.subheader("🔍 Improvements vs Limitations")
st.markdown("""
**Improvements:**
- Contextual understanding via LLM.
- Multiple prompt strategies (default, detailed, strict).
- Structured and explainable responses.

**New Failure Modes:**
- May hallucinate attributes not in the document.
- Strict JSON mode may fail if input is ambiguous.
- Sensitive data masking not yet enforced.
""")

st.divider()
st.caption("Logs are saved in `logs/interactions.log` for review.")
