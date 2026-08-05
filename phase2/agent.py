import datetime

class BaselineAgent:
    def __init__(self, log_file="logs/interactions.log"):
        self.log_file = log_file

    def generate_response(self, user_input: str, uploaded_file=None) -> str:
        """Simple rule-based response generator with file awareness."""
        user_input_lower = user_input.lower()

        if uploaded_file:
            response = f"You uploaded {uploaded_file.name}. In this baseline version, I cannot process files yet — only acknowledge them."
        elif "trade" in user_input_lower:
            response = "This looks like a trade-related query. Please upload the document for analysis."
        elif "extract" in user_input_lower:
            response = "Extraction is not yet implemented. I can only simulate responses."
        else:
            response = "I'm a baseline agent. I can respond to simple keywords but not perform real analysis."

        self.log_interaction(user_input, response)
        return response

    def log_interaction(self, user_input: str, response: str):
        """Log user interactions for review."""
        timestamp = datetime.datetime.now().isoformat()
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(f"{timestamp} | INPUT: {user_input} | RESPONSE: {response}\n")
