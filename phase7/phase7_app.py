import streamlit as st
from orchestrator_agent import run_orchestrator, memory, feedback

st.title("📄 Trade Document Copilot (Phase 7: Feedback + Adaptation)")
st.write("Demonstrates feedback signals, behavioural change, and side-by-side comparison.")

uploaded_file = st.file_uploader("Upload a trade document (PDF)", type=["pdf"])
user_prompt = st.text_input("Enter your prompt:", "Extract attributes from this trade confirmation")
lang = st.selectbox("Document language:", ["en", "es", "fr"])

# --- Feedback submission ---
st.subheader("🔍 Feedback")
rating = st.radio("Provide feedback:", ["positive", "negative"])
note = st.text_input("Optional note:")
if st.button("Submit Feedback"):
    feedback.add_feedback(rating, note)
    st.success("Feedback stored.")

st.divider()
st.subheader("🔍 Feedback Summary")
st.json(feedback.get_summary())

# --- Side-by-side comparison ---
st.divider()
st.subheader("🆚 Before vs After Behaviour")

if uploaded_file and st.button("Run Comparison"):
    with open("temp.pdf", "wb") as f:
        f.write(uploaded_file.read())

    # --- BEFORE FEEDBACK (force confident mode) ---
    # Temporarily override feedback summary
    feedback.feedback["positive"] = 1
    feedback.feedback["negative"] = 0
    before_result = run_orchestrator(user_prompt, "temp.pdf", lang)

    # --- AFTER FEEDBACK (use actual feedback summary) ---
    after_result = run_orchestrator(user_prompt, "temp.pdf", lang)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Before Feedback (Confident Mode)**")
        st.text(before_result)
    with col2:
        st.markdown("**After Feedback (Adapted Mode)**")
        st.text(after_result)


st.divider()
st.subheader("🔍 Explanation of Adaptation")
st.markdown("""
- If negative feedback dominates → agent becomes **cautious** (temperature=0).
- If positive feedback dominates → agent becomes **confident** (temperature=0.5).
- This comparison shows how the same query produces different outputs depending on feedback signals.
""")
