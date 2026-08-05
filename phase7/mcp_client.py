from logging_config import get_logger, truncate
from mcp_server import MCPServer

logger = get_logger("mcp.client")


class MCPClient:
    def __init__(self):
        self.server = MCPServer()
        logger.info("MCPClient connected to MCPServer")

    def call(self, tool_name, *args, **kwargs):
        logger.info("Request -> %r | args=%s | kwargs=%s",
                    tool_name, truncate(args, 200), kwargs)
        try:
            result = self.server.call_tool(tool_name, *args, **kwargs)
            logger.info("Response <- %r | ok", tool_name)
            return result
        except Exception as e:
            # returned rather than raised so the agent sees the failure as an
            # observation and can recover instead of crashing the run
            logger.exception("Response <- %r | failed", tool_name)
            return f"Error calling {tool_name}: {e}"
