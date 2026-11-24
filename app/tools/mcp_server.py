import logging
from fastmcp import FastMCP
from fastmcp.server.providers.openapi import OpenAPIProvider
from core.config import settings

logger = logging.getLogger(__name__)

mcp = FastMCP("CRM Voice Agent")


async def register_crm_tools(app):
    openapi_schema = app.openapi()

    # FastMCP needs the server base URL to route tool executions back to FastAPI
    openapi_schema["servers"] = [{"url": settings.base_url}]

    provider = OpenAPIProvider(openapi_schema)
    mcp.add_provider(provider)

    tools = await mcp.list_tools()
    logger.info("Registered %d MCP tools from OpenAPI schema", len(tools))
    for tool in tools:
        logger.debug("MCP tool available: %s", tool.name)

    return provider
