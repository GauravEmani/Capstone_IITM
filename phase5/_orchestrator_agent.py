import os

from dotenv import load_dotenv
from langchain.agents import initialize_agent, AgentType, Tool
from langchain_openai import ChatOpenAI

from agent_config import AGENT_PREFIX, MAX_ITERATIONS, TOOL_DESCRIPTIONS
from logging_config import get_logger, truncate
from reasoning_callback import ReasoningLogger
from tools.textract_tool import TextractTool
from tools.translate_tool import TranslateTool
from tools.comprehend_tool import ComprehendTool
from tools.extract_tool import ExtractTool

# Anchor paths to this file so the module works from any working directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

logger = get_logger("orchestrator.direct")


def log_tool_call(tool_name, status="success", details=""):
    """Kept for backwards compatibility; now routed through the shared logger."""
    if status == "success":
        logger.info("TOOL %s | %s", tool_name, details)
    else:
        logger.error("TOOL %s | %s | %s", tool_name, status, details)


# Wrap tools for LangChain with logging
textract_tool = Tool(
    name="textract",
    func=lambda file_path: _textract(file_path),
    description=TOOL_DESCRIPTIONS["textract"]
)

def _textract(file_path):
    result = TextractTool().run(file_path)
    log_tool_call("textract", "success", f"Extracted from {file_path}")
    return result

translate_tool = Tool(
    name="translate",
    func=lambda text, lang="en": _translate(text, lang),
    description=TOOL_DESCRIPTIONS["translate"]
)

def _translate(text, lang="en"):
    result = TranslateTool().run(text, lang)
    log_tool_call("translate", "success", f"Language={lang}")
    return result

comprehend_tool = Tool(
    name="comprehend",
    func=lambda text: _comprehend(text),
    description=TOOL_DESCRIPTIONS["comprehend"]
)

def _comprehend(text):
    result = ComprehendTool().run(text)
    log_tool_call("comprehend", "success", "PII masked")
    return result

extract_tool = Tool(
    name="extract_attributes",
    func=lambda text, user_prompt="Extract attributes": _extract(text, user_prompt),
    description=TOOL_DESCRIPTIONS["extract_attributes"]
)

def _extract(text, user_prompt="Extract attributes"):
    try:
        result = ExtractTool().run(text, user_prompt)
        log_tool_call("extract_attributes", "success", "LLM extraction complete")
        return result
    except Exception as e:
        log_tool_call("extract_attributes", "error", str(e))
        return f"Extraction failed: {e}"

tools = [textract_tool, translate_tool, comprehend_tool, extract_tool]

# ChatOpenAI declares these as pydantic aliases (model_name/openai_api_key/
# openai_api_base), which type checkers resolve inconsistently. Passing the
# settings as a dict uses the documented runtime names without tripping them.
llm_config = {
    "model": "gpt-4o-mini",
    "temperature": 0,
    # the voc- key only authenticates against the Vocareum proxy, so the base
    # URL has to be passed explicitly here too
    "api_key": os.getenv("OPENAI_API_KEY"),
    "base_url": os.getenv("OPENAI_API_BASE"),
}

llm = ChatOpenAI(**llm_config)

agent = initialize_agent(
    tools,
    llm,
    # the parameter is `agent`, not `agent_type`; passing the latter silently
    # falls through to **kwargs and never selects the ReAct agent
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    agent_kwargs={"prefix": AGENT_PREFIX},
    verbose=True,
    max_iterations=MAX_ITERATIONS # safeguard against loops
)


def run_orchestrator_with_trace(user_prompt: str, file_path: str, lang="en") -> dict:
    """Run the agent and return both the answer and its tool-choice reasoning."""
    question = f"{user_prompt}. File: {file_path}, Language: {lang}"

    logger.info("=" * 70)
    logger.info("ORCHESTRATOR RUN (direct tools)")
    logger.info("Prompt: %s | file=%s | lang=%s", truncate(user_prompt, 200), file_path, lang)
    logger.info("Tools offered to the LLM: %s", [t.name for t in tools])

    handler = ReasoningLogger()
    try:
        result = agent.invoke({"input": question}, config={"callbacks": [handler]})
        output = result["output"]
        logger.info("Run finished after %s reasoning step(s)", handler.step_number)
    except Exception as e:
        logger.exception("Orchestrator run failed")
        output = f"Orchestrator failed: {type(e).__name__}: {e}"

    return {
        "output": output,
        "trace": handler.format_trace(),
        "steps": handler.steps,
    }


def run_orchestrator(user_prompt: str, file_path: str, lang="en") -> str:
    """String-only entry point, kept for existing callers."""
    return run_orchestrator_with_trace(user_prompt, file_path, lang)["output"]
