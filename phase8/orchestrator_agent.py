import os
import time
import traceback

from dotenv import load_dotenv
from langchain.agents import initialize_agent, AgentType, Tool
from langchain_openai import ChatOpenAI

from agent_config import AGENT_PREFIX, MAX_ITERATIONS, TOOL_DESCRIPTIONS
from logging_config import get_logger, truncate
from mcp_client import MCPClient
from memory_manager import MemoryManager
from reasoning_callback import ReasoningLogger
from tools.extract_tool import ExtractTool
from feedback_manager import FeedbackManager

# Anchor paths to this file so the module works from any working directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))
ERROR_FILE = "logs/errors.log"
logger = get_logger("orchestrator.mcp")

mcp_client = MCPClient()

memory = MemoryManager()

feedback = FeedbackManager()


def log_tool_call(tool_name, status="success", details=""):
    """Kept for backwards compatibility; now routed through the shared logger."""
    if status == "success":
        logger.info("TOOL %s | %s", tool_name, details)
    else:
        logger.error("TOOL %s | %s | %s", tool_name, status, details)

def log_error(error_msg, stacktrace=""):
    with open(ERROR_FILE, "a", encoding="utf-8") as f:
        f.write(f"ERROR: {error_msg}\nSTACKTRACE:\n{stacktrace}\n")

def timed_call(func, *args, tool_name="unknown", input_preview="", **kwargs):
    """Execute a function with timing, error details, and tool context.
    
    Args:
        func: Callable to execute
        *args: Arguments for func
        tool_name: Name of the tool for error reporting
        input_preview: Brief description of input for debugging
        **kwargs: Keyword arguments for func
    
    Returns:
        Result of func() on success, or detailed error message on failure
    """
    start = time.time()
    try:
        result = func(*args, **kwargs)
        latency = round(time.time() - start, 3)
        log_tool_call(tool_name, "success", f"Latency={latency}s")
        return result
    except Exception as e:
        latency = round(time.time() - start, 3)
        exc_type = type(e).__name__
        exc_msg = str(e)
        
        # Build detailed error message with context
        error_details = {
            "tool": tool_name,
            "error_type": exc_type,
            "error_message": exc_msg,
            "input": input_preview,
            "latency_seconds": latency,
        }
        
        error_summary = (
            f"Tool '{tool_name}' failed with {exc_type}: {exc_msg}. "
            f"Input: {input_preview}. Latency: {latency}s"
        )
        
        logger.error(
            "TOOL FAILURE | tool=%s | type=%s | msg=%s | input=%s | latency=%s",
            tool_name, exc_type, exc_msg, input_preview, latency
        )
        log_error(error_summary, traceback.format_exc())
        
        return f"Graceful failure: {error_summary}"
    
def _is_history_query(user_prompt: str) -> bool:
    """Return True for user prompts that are meta/history queries and
    should not trigger tool execution. Be conservative: if the prompt looks
    like a question about prior runs/results and does NOT mention extraction
    or trade-document keywords, treat it as a history query.
    """
    s = (user_prompt or "").lower().strip()
    if not s:
        return False

    # Explicit history phrases (common short forms)
    explicit = [
        "what did i run",
        "did it return",
        "did it return any",
        "previous run",
        "run previously",
        "run before",
        "conversation history",
        "what happened",
        "any results",
    ]
    for phrase in explicit:
        if phrase in s:
            # make sure it's not a compound prompt that also asks to extract
            if any(k in s for k in ("extract", "trade", "reconcil", "textract", "extract attributes")):
                return False
            return True

    # If the prompt starts with an interrogative and does NOT reference
    # extraction/trade keywords, assume history/meta question.
    interrogatives = ("what", "did", "when", "where", "who", "how", "any", "do you")
    extraction_keywords = (
        "extract",
        "trade",
        "reconcil",
        "textract",
        "extract attributes",
        "trade confirmation",
        "trade id",
        "settlement",
        "counterparty",
    )
    if s.split()[0] in interrogatives and not any(k in s for k in extraction_keywords):
        return True

    return False


# Wrap MCP tools
textract_tool = Tool(
    name="textract",
    func=lambda file_path: _textract(file_path),
    description=TOOL_DESCRIPTIONS["textract"]
)

def _textract(file_path):
    result = timed_call(
        lambda: mcp_client.call("textract", file_path),
        tool_name="textract",
        input_preview=f"file={file_path}"
    )
    if not result.startswith("Graceful failure"):
        log_tool_call("textract", "success", f"Extracted from {file_path}")
    return result

translate_tool = Tool(
    name="translate",
    func=lambda text, lang="en": _translate(text, lang),
    description=TOOL_DESCRIPTIONS["translate"]
)

def _translate(text, lang="en"):
    text_preview = text[:100] + "..." if len(text) > 100 else text
    result = timed_call(
        lambda: mcp_client.call("translate", text, lang=lang),
        tool_name="translate",
        input_preview=f"lang={lang}, text_len={len(text)}"
    )
    if not result.startswith("Graceful failure"):
        log_tool_call("translate", "success", f"Language={lang}")
    return result

comprehend_tool = Tool(
    name="comprehend",
    func=lambda text: _comprehend(text),
    description=TOOL_DESCRIPTIONS["comprehend"]
)

def _comprehend(text):
    result = timed_call(
        lambda: mcp_client.call("comprehend", text),
        tool_name="comprehend",
        input_preview=f"text_len={len(text)}"
    )
    if not result.startswith("Graceful failure"):
        log_tool_call("comprehend", "success", "PII masked")
    return result

# LLM extraction tool
extract_tool = Tool(
    name="extract_attributes",
    func=lambda text, user_prompt="Extract attributes": _extract(text, user_prompt),
    description=TOOL_DESCRIPTIONS["extract_attributes"]
)

def _extract(text, user_prompt="Extract attributes"):
    try:
        result = timed_call(
            lambda: ExtractTool().run(text, user_prompt),
            tool_name="extract_attributes",
            input_preview=f"text_len={len(text)}, prompt={user_prompt[:50]}"
        )
        if not result.startswith("Graceful failure"):
            log_tool_call("extract_attributes", "success", "LLM extraction complete")
        return result
    except Exception as e:
        exc_type = type(e).__name__
        exc_msg = str(e)
        error_detail = f"extract_attributes failed with {exc_type}: {exc_msg}"
        logger.error("TOOL FAILURE | tool=extract_attributes | type=%s | msg=%s", exc_type, exc_msg)
        log_error(error_detail, traceback.format_exc())
        return f"Graceful failure: {error_detail}"

tools = [textract_tool, translate_tool, comprehend_tool, extract_tool]

# ChatOpenAI declares these as pydantic aliases (model_name/openai_api_key/
# openai_api_base), which type checkers resolve inconsistently. Passing the
# settings as a dict uses the documented runtime names without tripping them.
base_llm_config = {
    "model": "gpt-4o-mini",
    # the voc- key only authenticates against the Vocareum proxy, so the base
    # URL has to be passed explicitly here too
    "api_key": os.getenv("OPENAI_API_KEY"),
    "base_url": os.getenv("OPENAI_API_BASE"),
}


def get_temperature_for_mode(mode: str) -> float:
    return 0.0 if mode == "cautious" else 0.5


def build_agent(mode: str):
    llm = ChatOpenAI(
        **base_llm_config,
        temperature=get_temperature_for_mode(mode),
    )
    return initialize_agent(
        tools,
        llm,
        # the parameter is `agent`, not `agent_type`; passing the latter silently
        # falls through to **kwargs and never selects the ReAct agent
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        agent_kwargs={"prefix": AGENT_PREFIX},
        verbose=True,
        max_iterations=MAX_ITERATIONS,  # safeguard against loops
    )


def run_orchestrator_with_trace(user_prompt: str, file_path: str, lang="en", context=None, mode: str = "confident") -> dict:
    """Run the agent and return both the answer and its tool-choice reasoning."""

    """String-only entry point, kept for existing callers."""
    memory.add_short_term({"prompt": user_prompt, "file": file_path, "lang": lang})
    context = memory.get_context()
    mode = feedback.adjust_behavior()
    context = context or memory.get_context()


    if _is_history_query(user_prompt):
        last_entry = context["short_term"][-1] if context["short_term"] else None
        if last_entry:
            output = (
                f"You previously ran: {last_entry.get('prompt')}.")
            if last_entry.get("output"):
                output += f" The last result was: {last_entry['output']}"
            else:
                output += " The last run did not record a result."
        else:
            output = "I do not have any previous run history yet."

        return {
            "output": output,
            "trace": "No tools invoked; this was a history query.",
            "steps": [],
        }

    question = f"{user_prompt}. File: {file_path}, Language: {lang}, Context: {context}"

    logger.info("=" * 70)
    logger.info("ORCHESTRATOR RUN (via MCP)")
    logger.info("Prompt: %s | file=%s | lang=%s", truncate(user_prompt, 200), file_path, lang)
    logger.info("Tools offered to the LLM: %s", [t.name for t in tools])

    agent = build_agent(mode)
    handler = ReasoningLogger()
    try:
        result = agent.invoke({"input": question}, config={"callbacks": [handler]})
        output = result["output"]
        logger.info("Run finished after %s reasoning step(s)", handler.step_number)
    except Exception as e:
        exc_type = type(e).__name__
        exc_msg = str(e)
        full_trace = traceback.format_exc()
        
        logger.exception("Orchestrator run failed | type=%s | msg=%s", exc_type, exc_msg)
        output = (
            f"Orchestrator failed:\n"
            f"  Error Type: {exc_type}\n"
            f"  Error Message: {exc_msg}\n"
            f"  File: {file_path}\n"
            f"  Mode: {mode}\n"
            f"Graceful failure: Check logs/errors.log for full traceback"
        )
        log_error(f"Orchestrator run failed - {exc_type}: {exc_msg}", full_trace)

    return {
        "output": output,
        "trace": handler.format_trace(),
        "steps": handler.steps,
    }


def run_orchestrator(user_prompt: str, file_path: str, lang="en") -> str:
    """String-only entry point, kept for existing callers."""
    memory.add_short_term({"prompt": user_prompt, "file": file_path, "lang": lang})
    context = memory.get_context()
    mode = feedback.adjust_behavior()
    return run_orchestrator_with_trace(user_prompt, file_path, lang, context, mode)["output"]
    
