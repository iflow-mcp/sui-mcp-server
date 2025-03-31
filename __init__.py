"""
MCP Server package for Retrieval-Augmented Generation using FAISS vector database.
This package enables AI agents to query a vector database of Move files for context.
"""

__version__ = "0.1.0"

# Import main components for easier access
from mcp_server.models.vector_store import FAISSVectorStore
from mcp_server.utils.document_processor import DocumentProcessor
from mcp_server.utils.github_extractor import GitHubExtractor, extract_and_index_move_files
from mcp_server.rag_integration import RagLlmIntegration 