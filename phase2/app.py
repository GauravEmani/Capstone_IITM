import streamlit as st
from agent import BaselineAgent

st.set_page_config(page_title="Trade Document Copilot - Baseline Agent", layout="centered")

st.title("📄 Trade Document Copilot (Baseline Agent)")
st.write("Phase 1: Basic agent that accepts user input and generates simple responses.")

agent = BaselineAgent()

user_input = st.text_input("Enter your query or message:")
uploaded_file = st.file_uploader("Upload a trade document (PDF)", type=["pdf"])

if st.button("Submit"):
    if user_input.strip() or uploaded_file:
        response = agent.generate_response(user_input, uploaded_file)
        st.success(response)
    else:
        st.warning("Please enter a message or upload a file before submitting.")

st.divider()
st.subheader("🔍 Demonstrated Limitations")
st.markdown("""
1. **No real document processing** — uploaded PDFs are acknowledged but not parsed.  
2. **No contextual understanding** — responds only to keywords, not intent or semantics.  
3. **No memory or learning** — each interaction is independent.  
4. **No safety or masking logic** — sensitive data is not handled securely.
""")

st.divider()
st.caption("Logs are saved in `logs/interactions.log` for review.")
