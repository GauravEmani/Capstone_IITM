"""Captures the agent's reasoning about which tool to call.

A ReAct agent thinks in a loop of:

    Thought:      why a tool is or is not needed
    Action:       the tool it picked
    Action Input: the argument it passed
    Observation:  what the tool returned

Those lines are produced by the LLM as plain text and parsed by LangChain.
This callback hooks into that loop and records each part, so the decision is
visible in the log and in the UI rather than only in the terminal.
"""

from typing import Any

from langchain_core.agents import AgentAction, AgentFinish
from langchain_core.callbacks.base import BaseCallbackHandler
from langchain_core.outputs import LLMResult

from logging_config import get_reasoning_logger, truncate

logger = get_reasoning_logger()


class ReasoningLogger(BaseCallbackHandler):
    """Logs every deliberation step and keeps a structured trace for the UI."""

    def __init__(self, log_prompts: bool = False):
        # log_prompts is verbose: it records the entire ReAct prompt, including
        # the scratchpad, on every iteration. Useful when debugging why the
        # agent chose badly, noisy otherwise.
        self.log_prompts = log_prompts
        self.steps: list[dict[str, Any]] = []
        self.step_number = 0

    # --- LLM level -------------------------------------------------------

    def on_llm_start(self, serialized, prompts, **kwargs):
        """Fires before each deliberation. The prompt holds the tool menu."""
        self.step_number += 1
        logger.info("=" * 70)
        logger.info("STEP %s | asking the LLM what to do next", self.step_number)
        if self.log_prompts:
            for prompt in prompts:
                logger.debug("PROMPT SENT:\n%s", prompt)

    def on_llm_end(self, response: LLMResult, **kwargs):
        """The raw completion, containing the Thought/Action/Action Input block."""
        for generations in response.generations:
            for generation in generations:
                text = (generation.text or "").strip()
                if text:
                    logger.info("RAW LLM REASONING:\n%s", text)

        usage = (response.llm_output or {}).get("token_usage")
        if usage:
            logger.info("TOKENS: %s", usage)

    def on_llm_error(self, error, **kwargs):
        logger.error("LLM ERROR: %s: %s", type(error).__name__, error)

    # --- Agent decisions -------------------------------------------------

    def on_agent_action(self, action: AgentAction, **kwargs):
        """The parsed decision: which tool, with what input, and why."""
        # action.log is the full "Thought: ... Action: ..." text; the part
        # before "Action:" is the justification for this tool choice.
        thought = action.log.split("Action:")[0].replace("Thought:", "").strip()

        logger.info("DECISION  -> tool=%s", action.tool)
        logger.info("REASONING -> %s", thought or "(no explicit thought given)")
        logger.info("TOOL INPUT-> %s", truncate(action.tool_input))

        self.steps.append({
            "step": self.step_number,
            "type": "action",
            "tool": action.tool,
            "reasoning": thought,
            "tool_input": truncate(action.tool_input, 200),
        })

    def on_agent_finish(self, finish: AgentFinish, **kwargs):
        """The agent decided no further tool is needed."""
        reasoning = finish.log.split("Final Answer:")[0].replace("Thought:", "").strip()
        logger.info("AGENT FINISHED")
        logger.info("FINAL REASONING -> %s", reasoning or "(none)")
        logger.info("FINAL ANSWER    -> %s", truncate(finish.return_values.get("output", "")))

        self.steps.append({
            "step": self.step_number,
            "type": "finish",
            "reasoning": reasoning,
            "output": finish.return_values.get("output", ""),
        })

    # --- Tool execution --------------------------------------------------

    def on_tool_start(self, serialized, input_str, **kwargs):
        name = (serialized or {}).get("name", "unknown")
        logger.info("TOOL START  | %s | input=%s", name, truncate(input_str, 200))

    def on_tool_end(self, output, **kwargs):
        logger.info("TOOL END    | output=%s", truncate(output, 300))
        if self.steps and self.steps[-1]["type"] == "action":
            self.steps[-1]["observation"] = truncate(output, 300)

    def on_tool_error(self, error, **kwargs):
        logger.error("TOOL ERROR  | %s: %s", type(error).__name__, error)
        if self.steps and self.steps[-1]["type"] == "action":
            self.steps[-1]["error"] = f"{type(error).__name__}: {error}"

    # --- Helpers ---------------------------------------------------------

    def format_trace(self) -> str:
        """Render the captured decisions as readable text for the UI."""
        if not self.steps:
            return "No reasoning steps were captured."

        lines = []
        for entry in self.steps:
            if entry["type"] == "action":
                lines.append(f"Step {entry['step']}: chose tool `{entry['tool']}`")
                lines.append(f"  Why : {entry['reasoning'] or '(none given)'}")
                lines.append(f"  Input: {entry['tool_input']}")
                if "observation" in entry:
                    lines.append(f"  Result: {entry['observation']}")
                if "error" in entry:
                    lines.append(f"  ERROR: {entry['error']}")
            else:
                lines.append(f"Step {entry['step']}: finished")
                lines.append(f"  Why : {entry['reasoning'] or '(none given)'}")
            lines.append("")
        return "\n".join(lines)
