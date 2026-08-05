import os
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BASE_DIR, ".env"))
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_API_BASE"),
)

class ExtractAttributesTool:
    name = "extract_attributes"
    description = "Use LLM to extract trade attributes from text"
    def run(self, text: str, user_prompt: str) -> str:
        system_prompt = (
            "You are a Trade Document Extraction Agent. "
            "Extract attributes such as trade_id, counterparty, amount, currency, trade_date, settlement_date. "
            "Return JSON only."
        )
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"{user_prompt}\n\nDocument:\n{text}"}
        ]
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=500
        )
        return response.choices[0].message.content or ""
