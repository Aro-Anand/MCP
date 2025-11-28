# MCP server implementation
"""
MCP Server Implementation
Exposes currency conversion tools via Model Context Protocol
"""

import asyncio
import logging
from typing import Any, Dict
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uvicorn

from .tools import (
    get_exchange_rate,
    convert_currency,
    get_currency_info,
    TOOLS_METADATA
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Currency MCP Server", version="1.0.0")


class MCPServer:
    """MCP Server for currency conversion tools"""
    
    def __init__(self):
        self.tools = {
            "get_exchange_rate": get_exchange_rate,
            "convert_currency": convert_currency,
            "get_currency_info": get_currency_info
        }
    
    async def handle_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle MCP JSON-RPC requests
        
        Args:
            request_data: JSON-RPC request
        
        Returns:
            JSON-RPC response
        """
        jsonrpc_version = request_data.get("jsonrpc", "2.0")
        request_id = request_data.get("id")
        method = request_data.get("method")
        params = request_data.get("params", {})
        
        logger.info(f"Received MCP request: {method}")
        
        try:
            if method == "tools/list":
                # Return available tools
                result = {
                    "tools": TOOLS_METADATA
                }
            
            elif method == "tools/call":
                # Execute a tool
                tool_name = params.get("name")
                arguments = params.get("arguments", {})
                
                if tool_name not in self.tools:
                    raise ValueError(f"Tool '{tool_name}' not found")
                
                tool_func = self.tools[tool_name]
                result = tool_func(**arguments)
            
            else:
                raise ValueError(f"Unknown method: {method}")
            
            return {
                "jsonrpc": jsonrpc_version,
                "id": request_id,
                "result": result
            }
        
        except Exception as e:
            logger.error(f"Error handling request: {e}")
            return {
                "jsonrpc": jsonrpc_version,
                "id": request_id,
                "error": {
                    "code": -32603,
                    "message": str(e)
                }
            }


# Create MCP server instance
mcp_server = MCPServer()


@app.post("/")
async def handle_mcp_request(request: Request):
    """
    MCP endpoint - handles JSON-RPC 2.0 requests
    """
    try:
        request_data = await request.json()
        response = await mcp_server.handle_request(request_data)
        return JSONResponse(content=response)
    
    except Exception as e:
        logger.error(f"Error processing request: {e}")
        return JSONResponse(
            content={
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32700,
                    "message": "Parse error"
                }
            },
            status_code=400
        )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "MCP Currency Server"}


@app.get("/")
async def root():
    """Root endpoint with server information"""
    return {
        "service": "MCP Currency Server",
        "version": "1.0.0",
        "protocol": "MCP (Model Context Protocol)",
        "available_tools": list(mcp_server.tools.keys())
    }


def start_server(host: str = "localhost", port: int = 8001):
    """
    Start the MCP server
    
    Args:
        host: Host to bind to
        port: Port to listen on
    """
    logger.info(f"Starting MCP Server on {host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    start_server()