#!/usr/bin/env python3
"""
Simplified MCP Server implementation for testing
Supports stdio transport protocol without heavy dependencies
"""

import asyncio
import json
import sys
import os

class SimpleMCPServer:
    def __init__(self):
        pass
        
    async def send_response(self, response: dict):
        """Send response via stdio"""
        print(json.dumps(response), flush=True)
    
    async def send_error(self, message: str, code: int = -1):
        """Send error response"""
        await self.send_response({
            "jsonrpc": "2.0",
            "error": {
                "code": code,
                "message": message
            }
        })
    
    async def handle_initialize(self, params: dict) -> dict:
        """Handle MCP initialize request"""
        return {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {},
                "resources": {},
                "prompts": {}
            },
            "serverInfo": {
                "name": "sui-mcp-server",
                "version": "0.1.0"
            }
        }
    
    async def handle_list_tools(self, params: dict) -> dict:
        """Handle list_tools request"""
        return {
            "tools": [
                {
                    "name": "query_sui_docs",
                    "description": "Query Sui Move documentation and code examples using vector search",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The search query for Sui Move documentation"
                            },
                            "top_k": {
                                "type": "integer",
                                "description": "Number of results to return (default: 5)",
                                "default": 5
                            }
                        },
                        "required": ["query"]
                    }
                },
                {
                    "name": "index_documents",
                    "description": "Index documents from a directory into the vector database",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "directory": {
                                "type": "string",
                                "description": "Directory path containing documents to index",
                                "default": "docs"
                            }
                        }
                    }
                }
            ]
        }
    
    async def handle_call_tool(self, params: dict) -> dict:
        """Handle tool call request"""
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        if tool_name == "query_sui_docs":
            return await self.query_sui_docs(arguments)
        elif tool_name == "index_documents":
            return await self.index_documents(arguments)
        else:
            raise ValueError(f"Unknown tool: {tool_name}")
    
    async def query_sui_docs(self, arguments: dict) -> dict:
        """Query Sui Move documentation (simplified implementation)"""
        query = arguments.get("query")
        top_k = arguments.get("top_k", 5)
        
        if not query:
            raise ValueError("Query is required")
        
        # Simplified mock response
        content = [{
            "type": "text",
            "text": f"Mock response for query: '{query}'\n\nThis is a simplified implementation for testing purposes. In the full version, this would search through Sui Move documentation and return relevant code examples and documentation."
        }]
        
        return {"content": content}
    
    async def index_documents(self, arguments: dict) -> dict:
        """Index documents (simplified implementation)"""
        directory = arguments.get("directory", "docs")
        
        return {
            "content": [{
                "type": "text",
                "text": f"Mock indexing completed for directory: {directory}\n\nThis is a simplified implementation for testing purposes."
            }]
        }
    
    async def handle_request(self, request: dict):
        """Handle incoming MCP request"""
        try:
            method = request.get("method")
            params = request.get("params", {})
            request_id = request.get("id")
            
            if method == "initialize":
                result = await self.handle_initialize(params)
            elif method == "tools/list":
                result = await self.handle_list_tools(params)
            elif method == "tools/call":
                result = await self.handle_call_tool(params)
            else:
                raise ValueError(f"Unknown method: {method}")
            
            # Send successful response
            response = {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": result
            }
            await self.send_response(response)
            
        except Exception as e:
            # Send error response
            response = {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {
                    "code": -1,
                    "message": str(e)
                }
            }
            await self.send_response(response)
    
    async def run(self):
        """Main server loop"""
        # Read from stdin and process requests
        try:
            while True:
                line = await asyncio.get_event_loop().run_in_executor(None, sys.stdin.readline)
                if not line:
                    break
                
                line = line.strip()
                if not line:
                    continue
                
                try:
                    request = json.loads(line)
                    await self.handle_request(request)
                except json.JSONDecodeError:
                    await self.send_error("Invalid JSON request")
                except Exception as e:
                    await self.send_error(f"Request processing error: {str(e)}")
        
        except KeyboardInterrupt:
            pass
        except Exception as e:
            await self.send_error(f"Server error: {str(e)}")

async def main():
    """Main entry point"""
    server = SimpleMCPServer()
    await server.run()

if __name__ == "__main__":
    asyncio.run(main())