#!/usr/bin/env python3
"""
Standard MCP Server implementation for Sui Move RAG system
Supports stdio transport protocol
"""

import asyncio
import json
import sys
import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Direct imports for the current project structure
from models.vector_store import FAISSVectorStore
from utils.document_processor import DocumentProcessor

class MCPServer:
    def __init__(self):
        self.vector_store = None
        self.doc_processor = None
        self.index_file = os.getenv("INDEX_FILE", "./data/faiss_index.bin")
        self.embedding_model = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        
    async def initialize(self):
        """Initialize the MCP server components"""
        try:
            # Initialize document processor
            self.doc_processor = DocumentProcessor(model_name=self.embedding_model)
            
            # Initialize vector store
            self.vector_store = FAISSVectorStore()
            
            # Load existing index if available
            if os.path.exists(self.index_file):
                self.vector_store.load(self.index_file)
                
        except Exception as e:
            await self.send_error(f"Failed to initialize server: {str(e)}")
            return False
        return True
    
    async def send_response(self, response: Dict[str, Any]):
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
    
    async def handle_initialize(self, params: Dict[str, Any]) -> Dict[str, Any]:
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
    
    async def handle_list_tools(self, params: Dict[str, Any]) -> Dict[str, Any]:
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
    
    async def handle_call_tool(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tool call request"""
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        if tool_name == "query_sui_docs":
            return await self.query_sui_docs(arguments)
        elif tool_name == "index_documents":
            return await self.index_documents(arguments)
        else:
            raise ValueError(f"Unknown tool: {tool_name}")
    
    async def query_sui_docs(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Query Sui Move documentation"""
        query = arguments.get("query")
        top_k = arguments.get("top_k", 5)
        
        if not query:
            raise ValueError("Query is required")
        
        if not self.vector_store or not self.doc_processor:
            raise ValueError("Server not properly initialized")
        
        # Get query embedding
        query_embedding = self.doc_processor.get_embedding(query)
        
        # Search vector store
        results = self.vector_store.search(query_embedding, top_k)
        
        # Format results for MCP response
        content = []
        if results:
            content.append({
                "type": "text",
                "text": f"Found {len(results)} relevant documents for query: '{query}'\n\n"
            })
            
            for i, result in enumerate(results, 1):
                content.append({
                    "type": "text", 
                    "text": f"**Result {i}:**\n{result.get('content', 'No content')}\n\n"
                })
        else:
            content.append({
                "type": "text",
                "text": f"No relevant documents found for query: '{query}'"
            })
        
        return {"content": content}
    
    async def index_documents(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Index documents from a directory"""
        directory = arguments.get("directory", "docs")
        
        if not self.vector_store or not self.doc_processor:
            raise ValueError("Server not properly initialized")
        
        # Process documents
        documents = self.doc_processor.process_documents(directory)
        
        if not documents:
            return {
                "content": [{
                    "type": "text",
                    "text": f"No documents found in directory: {directory}"
                }]
            }
        
        # Index documents
        self.vector_store.index_documents(documents)
        
        # Save index
        os.makedirs(os.path.dirname(self.index_file), exist_ok=True)
        self.vector_store.save(self.index_file)
        
        return {
            "content": [{
                "type": "text",
                "text": f"Successfully indexed {len(documents)} documents from {directory}"
            }]
        }
    
    async def handle_request(self, request: Dict[str, Any]):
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
        if not await self.initialize():
            return
        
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
    server = MCPServer()
    await server.run()

if __name__ == "__main__":
    asyncio.run(main())