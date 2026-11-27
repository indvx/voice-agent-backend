import logging
from fastmcp import FastMCP
from fastmcp.server.providers.openapi import OpenAPIProvider
from app.core.config import settings
from copy import deepcopy

logger = logging.getLogger(__name__)

mcp = FastMCP("CRM Voice Agent")

ALLOWED_TOOLS = {
    "get_customer_by_phone_number_api_v1_customers_phone",
    "get_customer_by_id_api_v1_customers",
    "update_customer_details_api_v1_customers",
    "update_call_purpose_api_v1_calls",
}

async def register_crm_tools(app):
    openapi_schema = deepcopy(app.openapi())

    # FastMCP needs the server base URL to route tool executions back to FastAPI
    openapi_schema["servers"] = [{"url": settings.base_url}]

    provider = OpenAPIProvider(openapi_schema)
    mcp.add_provider(provider)

    tools = await mcp.list_tools()

    logger.info("Registered %d MCP tools from OpenAPI schema", len(tools))
    for tool in tools:
        if tool.name not in ALLOWED_TOOLS:
            mcp.disable(names={tool.name})
            logger.debug("Skipping tool: %s", tool.name)
        else:
            logger.debug("MCP tool available: %s", tool.name)
        	# logger.debug("MCP tool full: %s", tool.description)
        	# logger.debug("MCP tool full: %s", tool.parameters)

    return provider
