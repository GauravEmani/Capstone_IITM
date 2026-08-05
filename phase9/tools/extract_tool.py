import os
import sys

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

# .env lives in the phase5 root, one level up from tools/
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from logging_config import get_logger, truncate

logger = get_logger("tools.extract")

load_dotenv(os.path.join(BASE_DIR, ".env"))
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_API_BASE"),
)

class ExtractTool:
    name = "extract_attributes"
    description = "Use LLM to extract structured attributes from text according to the user's instructions"

    def run(self, text: str, user_prompt: str) -> str:
        system_prompt = (
            "You are a Document Attribute Extraction Agent. "
            "Your role is to extract structured attributes from documents based on the user's instructions. "
            "Always treat the user prompt as the primary guidance, and extract from any document type accordingly. "
            "If the user asks to extract attributes irrespective of whether the document is trade-related, do so. "
            "If the available text is masked or incomplete, still extract any non-private attributes you can infer from what remains. "
            "Return JSON only unless the user explicitly asks for another format. "
            "Rules: "
            "- Follow the user prompt as the main instruction. "
            "- Do not refuse extraction just because the document is not trade-related. "
            "- If the user asks for trade-specific attributes, extract them when present. "
            "- If the user asks for all attributes, extract all relevant fields from the available text. "
            "- If the text contains only masked placeholders, use file metadata and any available context to extract what you can. "
            "- Always avoid inventing attributes that are not explicitly present in the text."
        )
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"{user_prompt}\n\nDocument:\n{text}"}
        ]

        logger.info("Extraction call | prompt=%r | doc=%s chars", user_prompt, len(text))
        logger.debug("SYSTEM PROMPT: %s", system_prompt)
        logger.debug("DOCUMENT PREVIEW: %s", truncate(text, 300))

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                max_tokens=500
            )
        except Exception as e:
            logger.exception("Extraction LLM call failed")
            return f"Extraction failed: {type(e).__name__}: {e}"

        output = response.choices[0].message.content or ""

        if response.usage:
            logger.info("Extraction tokens | prompt=%s completion=%s",
                        response.usage.prompt_tokens, response.usage.completion_tokens)
        if response.choices[0].finish_reason == "length":
            logger.warning("Output hit the 500 token cap and was truncated mid-response")

        logger.info("Extraction result: %s", truncate(output, 300))
        return output
