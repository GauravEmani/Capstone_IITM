import datetime
import os
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam
from rag_store import search_sops

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BASE_DIR, ".env"))
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_API_BASE"),
)

DEFAULT_LOG_FILE = os.path.join(BASE_DIR, "logs", "interactions.log")

class RAGAgent:
    def __init__(self, log_file=DEFAULT_LOG_FILE):
        self.log_file = log_file

    def generate_response(self, user_input: str, strategy="rag") -> str:
        """LLM response with optional RAG retrieval."""

        sop_context = ""
        if strategy == "rag":
            sop_results = search_sops(user_input)
            if sop_results and sop_results.get("documents"):
                sop_context = "\n\n".join(sop_results["documents"])
            else:
                sop_context = "No relevant SOP found. Recommend human review."

        # Prompt strategies
        if strategy == "rag":
            system_prompt = (
                "You are a Trade Document Copilot. Use the following SOP context "
                "to answer the user's query. If no SOP is found, explain uncertainty "
                "and recommend human escalation.\n\nSOP Context:\n" + sop_context
            )
        else:
            system_prompt = "You are a helpful assistant for trade operations. Provide a generic response."

        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                max_tokens=400
            )
            output = response.choices[0].message.content or ""
        except Exception as e:
            output = f"Error calling LLM: {e}"

        self.log_interaction(user_input, output, strategy)
        return output

    def log_interaction(self, user_input: str, response: str, strategy: str):
        timestamp = datetime.datetime.now().isoformat()
        os.makedirs(os.path.dirname(self.log_file) or ".", exist_ok=True)
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(f"{timestamp} | STRATEGY: {strategy} | INPUT: {user_input} | RESPONSE: {response}\n")
