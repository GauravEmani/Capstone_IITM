import datetime
import os
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam
from pypdf import PdfReader

load_dotenv()
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_API_BASE"),
)

# Cap document text sent to the LLM (~5k tokens) to stay well inside context limits.
MAX_DOC_CHARS = 20000


def extract_pdf_text(uploaded_file) -> str:
    """Extract plain text from an uploaded PDF, page by page."""
    uploaded_file.seek(0)  # Streamlit may have already consumed the stream
    reader = PdfReader(uploaded_file)

    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(f"--- Page {i} ---\n{text}")

    document = "\n\n".join(pages)
    if len(document) > MAX_DOC_CHARS:
        document = document[:MAX_DOC_CHARS] + "\n\n[Document truncated for length.]"
    return document

class SmartAgent:
    def __init__(self, log_file="logs/interactions.log"):
        self.log_file = log_file

    def generate_response(self, user_input: str, uploaded_file=None, strategy="default") -> str:
        """LLM-powered response generator with prompt strategies."""

        # Different prompt strategies
        if strategy == "default":
            system_prompt = "You are a helpful assistant for trade operations. Provide concise, structured responses."
        elif strategy == "detailed":
            system_prompt = "You are an expert trade operations analyst. Explain step-by-step reasoning clearly."
        elif strategy == "strict":
            system_prompt = "You must only respond with structured JSON containing extracted attributes."
        else:
            system_prompt = "You are a helpful assistant."

        # Ground the model in the document rather than its own knowledge
        if uploaded_file:
            system_prompt += (
                " Answer only from the trade document provided below. "
                "If an attribute is not present in the document, say so explicitly "
                "instead of guessing."
            )

        # Pull text out of the uploaded PDF, if there is one
        doc_name = ""
        document = ""
        if uploaded_file:
            doc_name = uploaded_file.name
            try:
                document = extract_pdf_text(uploaded_file)
            except Exception as e:
                return f"Error reading {doc_name}: {e}"

            if not document:
                return (
                    f"No selectable text found in {doc_name}. It is likely a scanned "
                    "image PDF, which needs OCR before it can be analysed."
                )

        # Build the user turn: document first, then the question
        if document:
            question = user_input.strip() or "Summarise this trade document and extract its key attributes."
            user_content = (
                f"Trade document: {doc_name}\n"
                f"<document>\n{document}\n</document>\n\n"
                f"Question: {question}"
            )
        else:
            user_content = user_input

        # Build messages
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]

        # Call LLM
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                max_tokens=300
            )
            output = response.choices[0].message.content or ""
        except Exception as e:
            output = f"Error calling LLM: {e}"

        self.log_interaction(user_input, output, strategy, doc_name, len(document))
        return output

    def log_interaction(self, user_input: str, response: str, strategy: str,
                        doc_name: str = "", doc_chars: int = 0):
        """Log user interactions for review."""
        timestamp = datetime.datetime.now().isoformat()
        # Log a reference to the document, not its contents, to keep the log readable
        doc_info = f"{doc_name} ({doc_chars} chars)" if doc_name else "none"
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(f"{timestamp} | STRATEGY: {strategy} | DOC: {doc_info} | INPUT: {user_input} | RESPONSE: {response}\n")
