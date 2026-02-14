"""MCP Server for Document Search Agent."""

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from mcp.server import Server
from mcp.server.stdio import stdio_server
import mcp.types as types

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import settings
from mcp_server.document_processors.docx_processor import DocxProcessor
from mcp_server.document_processors.pdf_processor import PdfProcessor
from mcp_server.document_processors.pptx_processor import PptxProcessor
from mcp_server.document_processors.txt_processor import TxtProcessor
from mcp_server.tools.document_discovery import DocumentDiscoveryTool
from mcp_server.tools.text_extraction import TextExtractionTool
from mcp_server.tools.search_tools import SearchTool
from mcp_server.tools.query_intent_tool import QueryIntentTool
from llm_integration.semantic_search import get_semantic_search_engine
from llm_integration.semantic_search import get_semantic_search_engine


class DocumentSearchMCPServer:
    """MCP Server for document search and text extraction."""
    
    def __init__(self, config_path: str = None):
        """Initialize the MCP server.
        
        Args:
            config_path: Optional path to configuration file
        """
        # Initialize logging
        self._setup_logging()
        
        # Create MCP server instance
        self.server = Server("document-search-agent")
        
        # Load configuration
        if config_path:
            # TODO: Load custom config if needed
            pass
            
        # Initialize document processors
        self.processors = self._initialize_processors()
        
        # Initialize tools
        self.discovery_tool = DocumentDiscoveryTool()
        self.extraction_tool = TextExtractionTool(self.processors)
        self.search_tool = SearchTool(self.discovery_tool, self.extraction_tool)
        self.query_intent_tool = QueryIntentTool()
        
        # Initialize semantic search engine
        self.semantic_engine = get_semantic_search_engine()
        
        # Register tools with MCP
        self._register_tools()
        
        self.logger.info("DocumentSearchMCPServer initialized")
        self.logger.info("Registered all MCP tools")
    
    def _setup_logging(self):
        """Setup logging configuration."""
        self.logger = logging.getLogger(__name__)
        
        # Create logs directory if it doesn't exist
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        # Configure logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / 'mcp_server.log'),
                logging.StreamHandler()
            ]
        )
    
    def _initialize_processors(self) -> Dict[str, Any]:
        """Initialize document processors for different file types.
        
        Returns:
            Dictionary mapping file extensions to processors
        """
        processors = {
            '.docx': DocxProcessor(),
            '.pdf': PdfProcessor(),
            '.pptx': PptxProcessor(),
            '.txt': TxtProcessor(),
            '.md': TxtProcessor(),  # Markdown files as text
            '.py': TxtProcessor(),  # Python files as text
            '.js': TxtProcessor(),  # JavaScript files as text
            '.html': TxtProcessor(),  # HTML files as text
            '.xml': TxtProcessor(),  # XML files as text
        }
        
        self.logger.info(f"Initialized processors for extensions: {list(processors.keys())}")
        return processors
    
    def _register_tools(self):
        """Register all MCP tools with the server."""
        
        self.logger.info("Starting MCP tool registration...")
        
        # Register discover_documents tool
        @self.server.list_tools()
        async def list_tools() -> List[types.Tool]:
            """List available tools."""
            tools = [
                types.Tool(
                    name="discover_documents",
                    description="Discover documents in directory recursively",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "directory_path": {
                                "type": "string",
                                "description": "Root directory to search"
                            },
                            "file_types": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of file extensions to include"
                            },
                            "include_subdirs": {
                                "type": "boolean",
                                "description": "Whether to search subdirectories recursively",
                                "default": True
                            },
                            "max_depth": {
                                "type": "integer",
                                "description": "Maximum recursion depth",
                                "default": 10
                            }
                        },
                        "required": ["directory_path"]
                    }
                ),
                types.Tool(
                    name="extract_text_content",
                    description="Extract text content from document",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "Path to document file"
                            },
                            "include_metadata": {
                                "type": "boolean",
                                "description": "Include extraction metadata",
                                "default": False
                            }
                        },
                        "required": ["file_path"]
                    }
                ),
                types.Tool(
                    name="search_documents",
                    description="Search documents for relevant content",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query string"
                            },
                            "directory_path": {
                                "type": "string",
                                "description": "Directory to search"
                            },
                            "file_types": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "File extensions to include"
                            },
                            "include_subdirs": {
                                "type": "boolean",
                                "description": "Whether to search subdirectories recursively",
                                "default": True
                            },
                            "max_results": {
                                "type": "integer",
                                "description": "Maximum results to return",
                                "default": 50
                            },
                            "use_ai_ranking": {
                                "type": "boolean",
                                "description": "Use LLM for relevance scoring",
                                "default": True
                            }
                        },
                        "required": ["query", "directory_path"]
                    }
                ),
                types.Tool(
                    name="analyze_document_relevance",
                    description="Analyze single document relevance to query using LLM",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query string"
                            },
                            "file_path": {
                                "type": "string",
                                "description": "Path to document file"
                            }
                        },
                        "required": ["query", "file_path"]
                    }
                ),
                types.Tool(
                    name="generate_document_summary",
                    description="Generate AI summary of document",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "Path to document file"
                            },
                            "max_words": {
                                "type": "integer",
                                "description": "Maximum words in summary",
                                "default": 100
                            }
                        },
                        "required": ["file_path"]
                    }
                ),
                types.Tool(
                    name="extract_document_keywords",
                    description="Extract keywords from document using LLM",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "Path to document file"
                            }
                        },
                        "required": ["file_path"]
                    }
                ),
                types.Tool(
                    name="parse_query_intent",
                    description="Parse natural language query and extract structured intent with entities and constraints",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Natural language query to parse"
                            },
                            "include_detailed_analysis": {
                                "type": "boolean",
                                "description": "Include detailed LLM analysis",
                                "default": True
                            }
                        },
                        "required": ["query"]
                    }
                ),
                types.Tool(
                    name="analyze_search_intent",
                    description="Focused analysis for search intent extraction and search optimization",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Natural language query to analyze for search"
                            }
                        },
                        "required": ["query"]
                    }
                ),
                types.Tool(
                    name="expand_query_terms",
                    description="Generate expanded search terms and semantic concepts for better search recall",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Original search query to expand"
                            }
                        },
                        "required": ["query"]
                    }
                ),
                types.Tool(
                    name="semantic_search_documents",
                    description="Search documents using semantic similarity",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query string"
                            },
                            "directory_path": {
                                "type": "string",
                                "description": "Directory to search"
                            },
                            "top_k": {
                                "type": "integer",
                                "description": "Number of top results to return",
                                "default": 10
                            },
                            "search_type": {
                                "type": "string",
                                "enum": ["semantic", "hybrid"],
                                "description": "Type of semantic search to perform",
                                "default": "hybrid"
                            }
                        },
                        "required": ["query", "directory_path"]
                    }
                ),
                types.Tool(
                    name="index_documents_semantic",
                    description="Index documents for semantic search",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "directory_path": {
                                "type": "string",
                                "description": "Directory containing documents to index"
                            },
                            "file_types": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "File extensions to include in indexing"
                            },
                            "force_reindex": {
                                "type": "boolean",
                                "description": "Force reindexing of all documents",
                                "default": False
                            }
                        },
                        "required": ["directory_path"]
                    }
                ),
                types.Tool(
                    name="get_semantic_search_stats",
                    description="Get semantic search engine statistics",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                )
            ]
            self.logger.info(f"Returning {len(tools)} tools from list_tools handler")
            return tools
        
        # Register tool execution handlers
        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict) -> List[types.TextContent]:
            """Handle tool calls."""
            self.logger.info(f"Executing tool: {name} with args: {list(arguments.keys())}")
            try:
                if name == "discover_documents":
                    result = await self.discovery_tool.discover_documents(
                        directory_path=arguments["directory_path"],
                        file_types=arguments.get("file_types"),
                        include_subdirs=arguments.get("include_subdirs", True),
                        max_depth=arguments.get("max_depth", 10)
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps({"documents": result})
                    )]
                
                elif name == "extract_text_content":
                    result = await self.extraction_tool.extract_text_content(
                        file_path=arguments["file_path"],
                        include_metadata=arguments.get("include_metadata", False)
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                elif name == "search_documents":
                    result = await self.search_tool.search_documents(
                        query=arguments["query"],
                        directory_path=arguments["directory_path"],
                        file_types=arguments.get("file_types"),
                        include_subdirs=arguments.get("include_subdirs", True),
                        max_results=arguments.get("max_results", 50),
                        use_ai_ranking=arguments.get("use_ai_ranking", True)
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                elif name == "analyze_document_relevance":
                    result = await self.search_tool.analyze_document_relevance(
                        query=arguments["query"],
                        file_path=arguments["file_path"]
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                elif name == "generate_document_summary":
                    result = await self.search_tool.generate_document_summary(
                        file_path=arguments["file_path"],
                        max_words=arguments.get("max_words", 100)
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                elif name == "extract_document_keywords":
                    result = await self.search_tool.extract_document_keywords(
                        file_path=arguments["file_path"]
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                elif name == "parse_query_intent":
                    result = await self.query_intent_tool.parse_query_intent(
                        query=arguments["query"],
                        include_detailed_analysis=arguments.get("include_detailed_analysis", True)
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                elif name == "analyze_search_intent":
                    result = await self.query_intent_tool.analyze_search_intent(
                        query=arguments["query"]
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                elif name == "expand_query_terms":
                    result = await self.query_intent_tool.expand_query_terms(
                        query=arguments["query"]
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                elif name == "semantic_search_documents":
                    result = await self._semantic_search_documents(
                        query=arguments["query"],
                        directory_path=arguments["directory_path"],
                        top_k=arguments.get("top_k", 10),
                        search_type=arguments.get("search_type", "hybrid")
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                elif name == "index_documents_semantic":
                    result = await self._index_documents_semantic(
                        directory_path=arguments["directory_path"],
                        file_types=arguments.get("file_types"),
                        force_reindex=arguments.get("force_reindex", False)
                    )
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                elif name == "get_semantic_search_stats":
                    result = self._get_semantic_search_stats()
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(result)
                    )]
                
                else:
                    raise ValueError(f"Unknown tool: {name}")
                    
            except Exception as e:
                self.logger.error(f"Error in tool {name}: {e}")
                return [types.TextContent(
                    type="text",
                    text=json.dumps({"error": str(e), "success": False})
                )]
        
        self.logger.info("Registered all MCP tools")
    
    async def _semantic_search_documents(self, query: str, directory_path: str, 
                                       top_k: int = 10, search_type: str = "hybrid") -> Dict[str, Any]:
        """Perform semantic search on documents."""
        try:
            # First discover documents in directory
            documents = await self.discovery_tool.discover_documents(
                directory_path=directory_path,
                file_types=None,  # Use default file types
                include_subdirs=True,
                max_depth=10
            )
            
            if not documents:
                return {
                    "success": False,
                    "error": "No documents found in directory",
                    "results": []
                }
            
            # Extract text content for semantic indexing if not already done
            document_contents = []
            for doc_path in documents:
                try:
                    content_result = await self.extraction_tool.extract_text_content(
                        file_path=doc_path,
                        include_metadata=True
                    )
                    if content_result.get("success", False):
                        document_contents.append({
                            'path': doc_path,
                            'content': content_result.get('content', ''),
                            'metadata': content_result.get('metadata', {})
                        })
                except Exception as e:
                    self.logger.warning(f"Failed to extract content from {doc_path}: {e}")
                    continue
            
            if not document_contents:
                return {
                    "success": False,
                    "error": "No valid documents with extractable content",
                    "results": []
                }
            
            # Index documents if needed
            index_success = self.semantic_engine.index_documents(document_contents)
            if not index_success:
                return {
                    "success": False,
                    "error": "Failed to index documents for semantic search",
                    "results": []
                }
            
            # Perform search based on type
            if search_type == "semantic":
                search_results = self.semantic_engine.semantic_search(query, top_k)
            else:  # hybrid
                search_results = self.semantic_engine.hybrid_search(query, top_k)
            
            # Convert results to serializable format
            serialized_results = [result.to_dict() for result in search_results]
            
            return {
                "success": True,
                "query": query,
                "search_type": search_type,
                "total_indexed": len(document_contents),
                "results": serialized_results,
                "semantic_engine_stats": self.semantic_engine.get_stats()
            }
            
        except Exception as e:
            self.logger.error(f"Semantic search failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "results": []
            }
    
    async def _index_documents_semantic(self, directory_path: str, 
                                      file_types: Optional[List[str]] = None,
                                      force_reindex: bool = False) -> Dict[str, Any]:
        """Index documents for semantic search."""
        try:
            # Discover documents
            documents = await self.discovery_tool.discover_documents(
                directory_path=directory_path,
                file_types=file_types,
                include_subdirs=True,
                max_depth=10
            )
            
            if not documents:
                return {
                    "success": False,
                    "error": "No documents found to index",
                    "indexed_count": 0
                }
            
            # Extract content for indexing
            document_contents = []
            failed_extractions = []
            
            for doc_path in documents:
                try:
                    content_result = await self.extraction_tool.extract_text_content(
                        file_path=doc_path,
                        include_metadata=True
                    )
                    if content_result.get("success", False):
                        document_contents.append({
                            'path': doc_path,
                            'content': content_result.get('content', ''),
                            'metadata': content_result.get('metadata', {})
                        })
                    else:
                        failed_extractions.append(doc_path)
                except Exception as e:
                    self.logger.warning(f"Failed to extract content from {doc_path}: {e}")
                    failed_extractions.append(doc_path)
                    continue
            
            # Index documents
            index_success = self.semantic_engine.index_documents(
                document_contents, 
                force_reindex=force_reindex
            )
            
            if index_success:
                return {
                    "success": True,
                    "indexed_count": len(document_contents),
                    "failed_extractions": failed_extractions,
                    "total_discovered": len(documents),
                    "semantic_engine_stats": self.semantic_engine.get_stats()
                }
            else:
                return {
                    "success": False,
                    "error": "Failed to index documents",
                    "indexed_count": 0
                }
                
        except Exception as e:
            self.logger.error(f"Document indexing failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "indexed_count": 0
            }
    
    def _get_semantic_search_stats(self) -> Dict[str, Any]:
        """Get semantic search engine statistics."""
        try:
            return {
                "success": True,
                "stats": self.semantic_engine.get_stats()
            }
        except Exception as e:
            self.logger.error(f"Failed to get semantic search stats: {e}")
            return {
                "success": False,
                "error": str(e),
                "stats": {}
            }
    
    async def run(self):
        """Start the MCP server using stdio transport."""
        self.logger.info("Starting MCP server with stdio transport")
        try:
            async with stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    self.server.create_initialization_options()
                )
        except Exception as e:
            self.logger.error(f"Error running MCP server: {e}")
            raise
    
    async def shutdown(self):
        """Gracefully shutdown the server."""
        self.logger.info("Shutting down MCP server")
        # TODO: Cleanup resources if needed


# Server entry point functions
async def main():
    """Main entry point for the MCP server."""
    server = DocumentSearchMCPServer()
    await server.run()


def run_server():
    """Run the server synchronously."""
    asyncio.run(main())


if __name__ == "__main__":
    """Entry point when run directly."""
    run_server()
