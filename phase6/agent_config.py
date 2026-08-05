"""Shared agent configuration.

Both orchestrators (direct tools and MCP) import from here so the prompt and
the tool descriptions cannot drift apart. Editing the pipeline in one place
changes it for every entry point.
"""

# Tool descriptions ARE the agent's instructions for tool selection, so the
# obligation and the ordering have to be stated in them explicitly.
TOOL_DESCRIPTIONS = {
    "textract": "Extract text from PDF. Always the first step.",
    "translate": "Translate text to English. Only needed if the document is not in English.",
    "comprehend": (
        "MANDATORY compliance step. Mask PII in extracted text. "
        "Must be called after textract and BEFORE extract_attributes. "
        "Never pass unmasked document text to extract_attributes."
    ),
    "extract_attributes": (
        "Extract trade attributes using LLM. "
        "Only call this on text that comprehend has already masked."
    ),
}

# This REPLACES the default ReAct preamble. LangChain joins it straight onto the
# rendered tool list, so it must end with the "following tools" lead-in.
AGENT_PREFIX = """You are a Trade Document Copilot.

You MUST follow this pipeline, in this order:
  1. textract           - read the text out of the PDF
  2. translate          - only if the document is not already in English
  3. comprehend         - MANDATORY: mask PII in the text
  4. extract_attributes - extract the trade attributes

Never skip comprehend, and never pass unmasked document text to
extract_attributes. If you are about to call extract_attributes without having
called comprehend on that text first, call comprehend instead.

If the user asks about prior runs, history, or any generic question not requesting document processing, do NOT call any tools. 
Answer from memory or reply 'No document processing requested.'
You have access to the following tools:"""

# The mandated pipeline is 4 tool calls plus a final answer, so 5 leaves no room
# for a retry; 8 keeps the loop safeguard without truncating a valid run.
MAX_ITERATIONS = 8
