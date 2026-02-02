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
        
        # Register tools with MCP
        self._register_tools()
        
        self.logger.info("DocumentSearchMCPServer initialized")
    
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
        
        # Register discover_documents tool
        @self.server.list_tools()
        async def list_tools() -> List[types.Tool]:
            """List available tools."""
            return [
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
                )
            ]
        
        # Register tool execution handlers
        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict) -> List[types.TextContent]:
            """Handle tool calls."""
            try:
                if name == "discover_documents":
                    result = await self.discovery_tool.discover_documents(
                        directory_path=arguments["directory_path"],
                        file_types=arguments.get("file_types"),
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
                
                else:
                    raise ValueError(f"Unknown tool: {name}")
                    
            except Exception as e:
                self.logger.error(f"Error in tool {name}: {e}")
                return [types.TextContent(
                    type="text",
                    text=json.dumps({"error": str(e), "success": False})
                )]
        
        self.logger.info("Registered all MCP tools")
    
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
