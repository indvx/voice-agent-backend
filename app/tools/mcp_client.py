import asyncio
import logging
from mcp.client.session_group import StreamableHttpParameters
from pipecat.services.mcp_service import MCPClient
from app.core.config import settings

logger = logging.getLogger(__name__)


def create_mcp_client() -> MCPClient:
    """Create a configured MCP client pointing to the local MCP endpoint."""
    mcp_url = settings.base_url.rstrip("/") + "/mcp/"
    return MCPClient(server_params=StreamableHttpParameters(url=mcp_url))


async def main():
    mcp = create_mcp_client()
    try:
        await mcp.start()
        tools = await mcp.tools()
        logger.info("Connected to MCP server at %s", mcp.server_params.url)
        logger.info("Discovered %d tools:", len(tools.standard_tools))
        for index, tool in enumerate(tools.standard_tools, start=1):
            logger.info("  %d. %s - %s", index, tool.name, tool.description)
    except Exception as e:
        logger.error("Failed to connect to MCP server: %s", e)
    finally:
        await mcp.close()


if __name__ == "__main__":
    asyncio.run(main())
