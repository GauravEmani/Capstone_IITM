from logging_config import get_logger, truncate
from tools.textract_tool import TextractTool
from tools.translate_tool import TranslateTool
from tools.comprehend_tool import ComprehendTool

logger = get_logger("mcp.server")


class MCPServer:
    def __init__(self):
        self.tools = {
            "textract": TextractTool(),
            "translate": TranslateTool(),
            "comprehend": ComprehendTool()
        }
        logger.info("MCPServer ready | tools registered: %s", list(self.tools))

    def call_tool(self, tool_name, *args, **kwargs):
        if tool_name not in self.tools:
            logger.error("Unknown tool %r requested | available: %s", tool_name, list(self.tools))
            raise ValueError(f"Tool {tool_name} not found on MCPServer")

        logger.info("Dispatching %r | args=%s | kwargs=%s",
                    tool_name, truncate(args, 200), kwargs)
        result = self.tools[tool_name].run(*args, **kwargs)
        logger.info("Completed %r | result=%s", tool_name, truncate(result, 200))
        return result
