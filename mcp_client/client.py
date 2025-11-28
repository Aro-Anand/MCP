# MCP client wrapper
"""
MCP Client - Model Context Protocol Client
Communicates with MCP servers to access tools
"""

import requests
import logging
from typing import Dict, Any, List, Optional
import uuid

logger = logging.getLogger(__name__)


class MCPClient:
    """
    Client for communicating with MCP servers
    """
    
    def __init__(self, server_url: str):
        """
        Initialize MCP client
        
        Args:
            server_url: Base URL of the MCP server
        """
        self.server_url = server_url.rstrip('/')
        self.available_tools = []
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """
        List available tools from the MCP server
        
        Returns:
            List of available tools
        """
        try:
            request_payload = {
                "jsonrpc": "2.0",
                "id": str(uuid.uuid4()),
                "method": "tools/list",
                "params": {}
            }
            
            response = requests.post(
                self.server_url,
                json=request_payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            
            response_data = response.json()
            result = response_data.get("result", {})
            self.available_tools = result.get("tools", [])
            
            logger.info(f"Fetched {len(self.available_tools)} tools from MCP server")
            return self.available_tools
        
        except requests.RequestException as e:
            logger.error(f"Failed to list MCP tools: {e}")
            return []
    
    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call a tool on the MCP server
        
        Args:
            tool_name: Name of the tool to call
            arguments: Arguments to pass to the tool
        
        Returns:
            Tool execution result
        """
        try:
            request_payload = {
                "jsonrpc": "2.0",
                "id": str(uuid.uuid4()),
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            }
            
            logger.info(f"Calling MCP tool: {tool_name} with args: {arguments}")
            
            response = requests.post(
                self.server_url,
                json=request_payload,
                headers={"Content-Type": "application/json"},
                timeout=15
            )
            response.raise_for_status()
            
            response_data = response.json()
            
            if "error" in response_data:
                return {
                    "success": False,
                    "error": response_data["error"].get("message", "Unknown error")
                }
            
            result = response_data.get("result", {})
            logger.info(f"Tool {tool_name} executed successfully")
            
            return {
                "success": True,
                "result": result
            }
        
        except requests.RequestException as e:
            logger.error(f"MCP tool call failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_tool_by_name(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get tool metadata by name
        
        Args:
            tool_name: Name of the tool
        
        Returns:
            Tool metadata or None
        """
        if not self.available_tools:
            self.list_tools()
        
        for tool in self.available_tools:
            if tool.get("name") == tool_name:
                return tool
        
        return None
    
    def get_exchange_rate(self, from_currency: str = "USD", to_currency: str = "INR") -> Dict[str, Any]:
        """
        Convenience method to get exchange rate
        """
        return self.call_tool("get_exchange_rate", {
            "from_currency": from_currency,
            "to_currency": to_currency
        })
    
    def convert_currency(self, amount: float, from_currency: str = "USD", to_currency: str = "INR") -> Dict[str, Any]:
        """
        Convenience method to convert currency
        """
        return self.call_tool("convert_currency", {
            "amount": amount,
            "from_currency": from_currency,
            "to_currency": to_currency
        })


# Convert MCP tools to LangChain-compatible format
def mcp_tool_to_langchain_tool(mcp_client: MCPClient, tool_metadata: Dict[str, Any]):
    """
    Convert MCP tool to LangChain tool format
    
    Args:
        mcp_client: MCP client instance
        tool_metadata: Tool metadata from MCP server
    
    Returns:
        LangChain-compatible tool function
    """
    from langchain_core.tools import StructuredTool
    
    tool_name = tool_metadata["name"]
    tool_description = tool_metadata["description"]
    
    def tool_function(**kwargs):
        """Wrapper function for MCP tool"""
        result = mcp_client.call_tool(tool_name, kwargs)
        if result.get("success"):
            return result.get("result", {})
        else:
            return {"error": result.get("error")}
    
    # Create structured tool
    return StructuredTool.from_function(
        func=tool_function,
        name=tool_name,
        description=tool_description
    )


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    client = MCPClient("http://localhost:8001")
    
    # List available tools
    tools = client.list_tools()
    print("Available tools:", [t["name"] for t in tools])
    
    # Test get_exchange_rate
    rate_result = client.get_exchange_rate()
    print("Exchange rate:", rate_result)
    
    # Test convert_currency
    conversion_result = client.convert_currency(100.0)
    print("Conversion result:", conversion_result)