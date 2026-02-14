#!/usr/bin/env python3
"""
MCP Client Integration for Phase 4 Desktop GUI
==============================================

Official MCP Python SDK client to connect the Phase 4 GUI
to the Phase 3 MCP server with proper error handling and
response processing.

MANDATORY MCP ARCHITECTURE - connects to existing Phase 3 server.
"""

import asyncio
import logging
import json
import sys
from typing import Dict, List, Any, Optional, Union
from pathlib import Path
from datetime import datetime

# MCP SDK imports
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource

# PyQt6 for signals
from PyQt6.QtCore import QObject, pyqtSignal, QThread, QMutex, QMutexLocker

# Query Enhancement
sys.path.insert(0, str(Path(__file__).parent.parent))
from llm_integration.query_enhancer import QueryEnhancer
from llm_integration.query_enhancer import QueryEnhancer, QueryExpansion


class MCPConnectionError(Exception):
    """Exception raised for MCP connection issues."""
    pass


class MCPToolError(Exception):
    """Exception raised for MCP tool invocation issues."""
    pass


class MCPClient(QObject):
    """
    MCP Client for Phase 4 Desktop GUI integration.
    
    Connects to the Phase 3 MCP server and provides wrapper methods
    for document search tools with proper error handling.
    """
    
    # PyQt signals for GUI updates
    connection_status_changed = pyqtSignal(bool)  # Connected/disconnected
    search_started = pyqtSignal(str, str)  # Query, directory
    search_progress = pyqtSignal(str, int)  # Message, progress percentage
    search_completed = pyqtSignal(dict)  # Search results
    search_failed = pyqtSignal(str)  # Error message
    
    def __init__(self):
        """Initialize the MCP client."""
        super().__init__()
        
        self.logger = logging.getLogger(__name__)
        self.session: Optional[ClientSession] = None
        self.server_params: Optional[StdioServerParameters] = None
        self.query_enhancer = QueryEnhancer()  # Initialize query enhancement
        
        self.logger.info("MCP Client initialized with QueryEnhancer")
        self.connected = False
        self.available_tools: Dict[str, Tool] = {}
        
        # Context managers for persistent connection
        self._stdio_context = None
        self._session_context = None
        self._connection_task = None  # Track the task that created the connection
        
        # Thread safety
        self.mutex = QMutex()
        
        # Connection settings (configurable)
        self.server_script_path = str(Path(__file__).parent.parent / "mcp_server" / "server.py")
        # Use virtual environment Python executable
        venv_python = Path(__file__).parent.parent / ".venv" / "Scripts" / "python.exe"
        if venv_python.exists():
            self.python_executable = str(venv_python)
        else:
            self.python_executable = str(Path(sys.executable))
        self.connection_timeout = 30  # seconds
        
        self.logger.info("MCP Client initialized")
    
    async def _establish_session(self):
        """Establish the MCP session with proper lifecycle management."""
        try:
            # Configure server parameters for stdio connection
            self.server_params = StdioServerParameters(
                command=self.python_executable,
                args=[self.server_script_path],
                env=None
            )
            
            # Establish stdio connection
            self.logger.info(f"Starting MCP server: {self.python_executable} {self.server_script_path}")
            
            # Create context managers in order
            self._stdio_context = stdio_client(self.server_params)
            read, write = await self._stdio_context.__aenter__()
            
            self._session_context = ClientSession(read, write)
            self.session = await self._session_context.__aenter__()
            
            # Store current event loop for proper cleanup
            self._connection_loop = asyncio.get_running_loop()
            self._connection_task = asyncio.current_task()
            
            self.logger.info("MCP session established successfully")
            
            # Initialize the session
            init_result = await self.session.initialize()
            self.logger.info(f"MCP session initialized: {init_result}")
            
            # List available tools
            tools_result = await self.session.list_tools()
            self.available_tools = {tool.name: tool for tool in tools_result.tools}
            
            self.logger.info(f"Available tools: {list(self.available_tools.keys())}")
            
            # Verify expected tools are available
            expected_tools = ["discover_documents", "extract_text_content", "search_documents"]
            missing_tools = [tool for tool in expected_tools if tool not in self.available_tools]
            
            if missing_tools:
                raise MCPConnectionError(f"Missing expected tools: {missing_tools}")
            
        except Exception as e:
            # Clean up on failure
            await self._cleanup_failed_connection()
            raise e
    async def _cleanup_failed_connection(self):
        """Clean up after a failed connection attempt."""
        if hasattr(self, '_session_context') and self._session_context:
            try:
                await self._session_context.__aexit__(None, None, None)
            except Exception:
                pass
            self._session_context = None
            
        if hasattr(self, '_stdio_context') and self._stdio_context:
            try:
                await self._stdio_context.__aexit__(None, None, None)
            except Exception:
                pass
            self._stdio_context = None
            
        self.session = None
    
    async def _safe_context_cleanup(self):
        """Safely clean up context managers in the same async context."""
        # Close session first
        if self._session_context and self.session:
            try:
                await self._session_context.__aexit__(None, None, None)
                self.logger.info("Session closed cleanly")
            except Exception as e:
                self.logger.warning(f"Session close warning: {e}")
            finally:
                self.session = None
                self._session_context = None
        
        # Then close stdio connection
        if self._stdio_context:
            try:
                await self._stdio_context.__aexit__(None, None, None)
                self.logger.info("Stdio connection closed cleanly")
            except Exception as e:
                self.logger.warning(f"Stdio close warning: {e}")
            finally:
                self._stdio_context = None

    async def connect_to_server(self) -> bool:
        """
        Connect to the Phase 3 MCP server.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        with QMutexLocker(self.mutex):
            try:
                self.logger.info("Connecting to Phase 3 MCP server...")
                
                await self._establish_session()
                        
                self.connected = True
                self.connection_status_changed.emit(True)
                
                self.logger.info("✅ Successfully connected to Phase 3 MCP server")
                return True
                        
            except Exception as e:
                self.logger.error(f"Failed to connect to MCP server: {e}")
                self.connected = False
                self.connection_status_changed.emit(False)
                raise MCPConnectionError(f"Connection failed: {str(e)}")
    
    async def disconnect_from_server(self):
        """Disconnect from the MCP server with proper async cleanup."""
        with QMutexLocker(self.mutex):
            try:
                self.connected = False
                self.connection_status_changed.emit(False)
                
                # Properly await cleanup in correct order to avoid RuntimeWarnings
                if self._session_context and self.session:
                    try:
                        # Close session first
                        await self._session_context.__aexit__(None, None, None)
                        self.logger.info("Session closed cleanly")
                    except Exception as e:
                        self.logger.warning(f"Session close warning: {e}")
                    finally:
                        self.session = None
                        self._session_context = None
                
                if self._stdio_context:
                    try:
                        # Close stdio connection
                        await self._stdio_context.__aexit__(None, None, None)
                        self.logger.info("Stdio connection closed cleanly")
                    except Exception as e:
                        self.logger.warning(f"Stdio close warning: {e}")
                    finally:
                        self._stdio_context = None
                
                self._connection_task = None
                self.logger.info("Disconnected from MCP server")
                
            except Exception as e:
                self.logger.warning(f"Disconnect error: {e}")
                # Always reset state
                self.connected = False
                self.session = None
                self._session_context = None
                self._stdio_context = None
                self._connection_task = None
                self.connection_status_changed.emit(False)
    
    def is_connected(self) -> bool:
        """Check if connected to MCP server."""
        return self.connected and self.session is not None
    
    async def discover_documents(self, directory_path: str, file_types: List[str], include_subdirs: bool = True) -> Dict[str, Any]:
        """
        Discover documents using MCP server.
        
        Args:
            directory_path: Directory to search in
            file_types: List of file extensions to include
            include_subdirs: Whether to include subdirectories
            
        Returns:
            Dict containing discovered documents
        """
        if not self.is_connected():
            raise MCPConnectionError("Not connected to MCP server")
        
        try:
            self.logger.info(f"Discovering documents in {directory_path}")
            self.search_progress.emit("Discovering documents...", 10)
            
            # Prepare tool arguments
            arguments = {
                "directory_path": directory_path,
                "file_types": file_types,
                "include_subdirs": include_subdirs
            }
            
            # Call the MCP tool
            result = await self.session.call_tool("discover_documents", arguments)
            
            # Process the result
            if result.content:
                if isinstance(result.content[0], TextContent):
                    response_data = json.loads(result.content[0].text)
                    self.logger.info(f"Discovered {len(response_data.get('documents', []))} documents")
                    # Return in expected GUI format
                    return {
                        'success': True,
                        'documents': response_data.get('documents', []),
                        'count': len(response_data.get('documents', [])),
                        'error': None
                    }
                else:
                    raise MCPToolError("Unexpected response format from discover_documents")
            else:
                raise MCPToolError("No content in discover_documents response")
                
        except Exception as e:
            self.logger.error(f"Document discovery failed: {e}")
            return {
                'success': False,
                'documents': [],
                'count': 0,
                'error': str(e)
            }
    
    async def extract_text_content(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text content from a document using MCP server.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Dict containing extracted text and metadata
        """
        if not self.is_connected():
            raise MCPConnectionError("Not connected to MCP server")
        
        try:
            self.logger.info(f"Extracting text from {file_path}")
            
            # Prepare tool arguments
            arguments = {
                "file_path": file_path,
                "include_metadata": True
            }
            
            # Call the MCP tool
            result = await self.session.call_tool("extract_text_content", arguments)
            
            # Process the result
            if result.content:
                if isinstance(result.content[0], TextContent):
                    response_data = json.loads(result.content[0].text)
                    self.logger.info(f"Extracted {len(response_data.get('text_content', ''))} characters")
                    return response_data
                else:
                    raise MCPToolError("Unexpected response format from extract_text_content")
            else:
                raise MCPToolError("No content in extract_text_content response")
                
        except Exception as e:
            self.logger.error(f"Text extraction failed: {e}")
            raise MCPToolError(f"Text extraction failed: {str(e)}")
    
    async def search_documents(self, query: str, directory_path: str, 
                            file_types: List[str], max_results: int = 50, 
                            use_ai_ranking: bool = True, include_subdirs: bool = True,
                            use_enhanced_search: bool = True, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Search documents using MCP server with optional query enhancement.
        
        Args:
            query: Search query string
            directory_path: Directory to search in
            file_types: List of file extensions to include
            max_results: Maximum number of results to return
            use_ai_ranking: Whether to use AI-powered relevance ranking
            include_subdirs: Whether to include subdirectories
            use_enhanced_search: Whether to use query enhancement
            context: Optional conversation context for enhancement
            
        Returns:
            Dict containing search results
        """
        if not self.is_connected():
            raise MCPConnectionError("Not connected to MCP server")
        
        # Enhanced search with query expansion
        if use_enhanced_search:
            return await self._enhanced_search_documents(
                query, directory_path, file_types, max_results, 
                use_ai_ranking, include_subdirs, context
            )
        
        # Original search method (for backward compatibility)
        try:
            self.logger.info(f"Searching documents: '{query}' in {directory_path}")
            self.search_progress.emit("Searching documents...", 30)
            
            # Prepare tool arguments
            arguments = {
                "query": query,
                "directory_path": directory_path,
                "file_types": [f".{ft.lower()}" for ft in file_types],  # Ensure proper format
                "max_results": max_results,
                "use_ai_ranking": use_ai_ranking,
                "include_subdirs": include_subdirs
            }
            
            self.logger.info(f"Search arguments: {arguments}")
            
            # Call the MCP tool
            self.search_progress.emit("Analyzing documents with AI...", 60)
            result = await self.session.call_tool("search_documents", arguments)
            
            # Process the result
            if result.content:
                if isinstance(result.content[0], TextContent):
                    response_data = json.loads(result.content[0].text)
                    
                    # Log search results
                    results_count = len(response_data.get('results', []))
                    processing_time = response_data.get('processing_time', 0)
                    self.logger.info(f"Search completed: {results_count} results in {processing_time:.2f}s")
                    
                    self.search_progress.emit("Processing results...", 90)
                    
                    # Convert to GUI format  
                    gui_results = {
                        'success': True,
                        'results': response_data.get('results', []),
                        'count': len(response_data.get('results', [])),
                        'processing_time': response_data.get('processing_time', 0),
                        'error': None
                    }
                    
                    self.search_progress.emit("Search completed!", 100)
                    self.search_completed.emit(gui_results)
                    
                    return gui_results
                else:
                    raise MCPToolError("Unexpected response format from search_documents")
            else:
                raise MCPToolError("No content in search_documents response")
                
        except Exception as e:
            self.logger.error(f"Document search failed: {e}")
            error_msg = f"Document search failed: {str(e)}"
            self.search_failed.emit(error_msg)
            return {
                'success': False,
                'results': [],
                'count': 0,
                'error': error_msg
            }
    
    async def _enhanced_search_documents(self, query: str, directory_path: str,
                                       file_types: List[str], max_results: int = 50,
                                       use_ai_ranking: bool = True, include_subdirs: bool = True,
                                       context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Enhanced document search with query expansion and reformulation.
        
        Args:
            query: Original search query
            directory_path: Directory to search in
            file_types: List of file extensions to include
            max_results: Maximum number of results to return
            use_ai_ranking: Whether to use AI-powered relevance ranking
            include_subdirs: Whether to include subdirectories
            context: Optional conversation context for enhancement
            
        Returns:
            Dict containing enhanced search results
        """
        try:
            self.logger.info(f"Enhanced search: '{query}' in {directory_path}")
            self.search_progress.emit("Enhancing query...", 10)
            
            # Use QueryEnhancer to expand the query
            enhanced_result_obj = self.query_enhancer.expand_query(query, context)
            enhanced_result = enhanced_result_obj.to_dict()  # Convert to dictionary
            
            self.logger.info(f"Query enhancement: {len(enhanced_result['variants'])} variants generated")
            self.logger.debug(f"Enhanced queries: {enhanced_result['variants']}")
            
            self.search_progress.emit("Searching with enhanced queries...", 30)
            
            # Collect results from all query variants
            all_results = []
            seen_files = set()  # Prevent duplicate results
            
            # Search with original query first
            original_results = await self._perform_single_search(
                query, directory_path, file_types, max_results, 
                use_ai_ranking, include_subdirs
            )
            
            if original_results.get('success'):
                for result in original_results.get('results', []):
                    file_path = result.get('file_path', '')
                    if file_path not in seen_files:
                        result['query_variant'] = 'original'
                        result['enhancement_score'] = enhanced_result.get('confidence', 1.0)
                        all_results.append(result)
                        seen_files.add(file_path)
            
            # Search with enhanced variants (limit to top 3 to avoid overwhelming)
            variant_progress = 60 / min(3, len(enhanced_result['variants']))
            current_progress = 30
            
            for i, variant_query in enumerate(enhanced_result['variants'][:3]):
                if variant_query != query:  # Skip if same as original
                    current_progress += variant_progress
                    self.search_progress.emit(f"Searching variant {i+1}...", int(current_progress))
                    
                    variant_results = await self._perform_single_search(
                        variant_query, directory_path, file_types, 
                        max_results // 2, use_ai_ranking, include_subdirs
                    )
                    
                    if variant_results.get('success'):
                        for result in variant_results.get('results', []):
                            file_path = result.get('file_path', '')
                            if file_path not in seen_files:
                                result['query_variant'] = f'variant_{i+1}'
                                result['enhancement_score'] = enhanced_result.get('confidence', 0.8)
                                all_results.append(result)
                                seen_files.add(file_path)
            
            self.search_progress.emit("Ranking enhanced results...", 90)
            
            # Sort by relevance score and enhancement score
            all_results.sort(key=lambda x: (
                x.get('relevance_score', 0) * x.get('enhancement_score', 1.0)
            ), reverse=True)
            
            # Limit to max_results
            final_results = all_results[:max_results]
            
            # Calculate total processing time
            total_time = sum(r.get('processing_time', 0) for r in [original_results] + 
                           [r for r in [] if r.get('success')])
            
            enhanced_response = {
                'success': True,
                'results': final_results,
                'count': len(final_results),
                'processing_time': total_time,
                'enhancement_info': {
                    'original_query': query,
                    'variants_used': enhanced_result['variants'][:3],
                    'confidence': enhanced_result.get('confidence', 1.0),
                    'synonyms_added': len(enhanced_result.get('synonyms', [])),
                    'temporal_processed': bool(enhanced_result.get('temporal_info'))
                },
                'error': None
            }
            
            self.search_progress.emit("Enhanced search completed!", 100)
            self.search_completed.emit(enhanced_response)
            
            return enhanced_response
            
        except Exception as e:
            self.logger.error(f"Enhanced search failed: {e}")
            # Fallback to original search
            self.logger.info("Falling back to original search method")
            return await self._perform_single_search(
                query, directory_path, file_types, max_results, 
                use_ai_ranking, include_subdirs
            )
    
    async def _perform_single_search(self, query: str, directory_path: str,
                                   file_types: List[str], max_results: int,
                                   use_ai_ranking: bool, include_subdirs: bool) -> Dict[str, Any]:
        """
        Perform a single search without enhancement (used by both original and enhanced search).
        """
        try:
            # Prepare tool arguments
            arguments = {
                "query": query,
                "directory_path": directory_path,
                "file_types": [f".{ft.lower()}" for ft in file_types],
                "max_results": max_results,
                "use_ai_ranking": use_ai_ranking,
                "include_subdirs": include_subdirs
            }
            
            # Call the MCP tool
            result = await self.session.call_tool("search_documents", arguments)
            
            # Process the result
            if result.content:
                if isinstance(result.content[0], TextContent):
                    response_data = json.loads(result.content[0].text)
                    
                    return {
                        'success': True,
                        'results': response_data.get('results', []),
                        'count': len(response_data.get('results', [])),
                        'processing_time': response_data.get('processing_time', 0),
                        'error': None
                    }
                else:
                    raise MCPToolError("Unexpected response format from search_documents")
            else:
                raise MCPToolError("No content in search_documents response")
                
        except Exception as e:
            self.logger.error(f"Single search failed: {e}")
            return {
                'success': False,
                'results': [],
                'count': 0,
                'error': str(e)
            }
    
    async def semantic_search_documents(self, query: str, directory_path: str, 
                                      top_k: int = 10, search_type: str = "hybrid") -> Dict[str, Any]:
        """
        Perform semantic search on documents using vector similarity.
        
        Args:
            query: Search query string
            directory_path: Directory to search in
            top_k: Number of top results to return
            search_type: Type of search ("semantic" or "hybrid")
            
        Returns:
            Dict containing semantic search results
        """
        if not self.session:
            raise MCPConnectionError("Not connected to MCP server")
            
        try:
            self.logger.info(f"Performing {search_type} semantic search: '{query}' in {directory_path}")
            self.search_started.emit(query, directory_path)
            self.search_progress.emit("Performing semantic search...", 20)
            
            arguments = {
                "query": query,
                "directory_path": directory_path,
                "top_k": top_k,
                "search_type": search_type
            }
            
            result = await self.session.call_tool("semantic_search_documents", arguments)
            
            if result and result.content:
                content = result.content[0]
                if hasattr(content, 'text'):
                    response_data = json.loads(content.text)
                    
                    self.search_progress.emit("Processing semantic results...", 80)
                    
                    if response_data.get('success'):
                        # Convert to GUI format
                        gui_formatted = self._convert_semantic_results_to_gui_format(response_data)
                        
                        self.search_progress.emit("Semantic search completed", 100)
                        self.search_completed.emit(gui_formatted)
                        
                        return gui_formatted
                    else:
                        error_msg = response_data.get('error', 'Semantic search failed')
                        self.logger.error(f"Semantic search failed: {error_msg}")
                        self.search_failed.emit(error_msg)
                        return {
                            'success': False,
                            'results': [],
                            'error': error_msg
                        }
                else:
                    raise MCPToolError("Unexpected response format from semantic_search_documents")
            else:
                raise MCPToolError("No content in semantic search response")
                
        except Exception as e:
            error_msg = f"Semantic search error: {str(e)}"
            self.logger.error(error_msg)
            self.search_failed.emit(error_msg)
            return {
                'success': False,
                'results': [],
                'error': error_msg
            }
    
    async def index_documents_for_semantic_search(self, directory_path: str, 
                                                file_types: Optional[List[str]] = None,
                                                force_reindex: bool = False) -> Dict[str, Any]:
        """
        Index documents for semantic search.
        
        Args:
            directory_path: Directory containing documents to index
            file_types: List of file extensions to include
            force_reindex: Force reindexing of all documents
            
        Returns:
            Dict containing indexing results
        """
        if not self.session:
            raise MCPConnectionError("Not connected to MCP server")
            
        try:
            self.logger.info(f"Indexing documents for semantic search in {directory_path}")
            
            arguments = {
                "directory_path": directory_path,
                "force_reindex": force_reindex
            }
            
            if file_types:
                arguments["file_types"] = file_types
            
            result = await self.session.call_tool("index_documents_semantic", arguments)
            
            if result and result.content:
                content = result.content[0]
                if hasattr(content, 'text'):
                    response_data = json.loads(content.text)
                    
                    if response_data.get('success'):
                        self.logger.info(f"Successfully indexed {response_data.get('indexed_count', 0)} documents")
                        return response_data
                    else:
                        error_msg = response_data.get('error', 'Indexing failed')
                        self.logger.error(f"Semantic indexing failed: {error_msg}")
                        return {
                            'success': False,
                            'error': error_msg
                        }
                else:
                    raise MCPToolError("Unexpected response format from index_documents_semantic")
            else:
                raise MCPToolError("No content in semantic indexing response")
                
        except Exception as e:
            error_msg = f"Semantic indexing error: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg
            }
    
    async def get_semantic_search_stats(self) -> Dict[str, Any]:
        """
        Get semantic search engine statistics.
        
        Returns:
            Dict containing semantic search statistics
        """
        if not self.session:
            raise MCPConnectionError("Not connected to MCP server")
            
        try:
            result = await self.session.call_tool("get_semantic_search_stats", {})
            
            if result and result.content:
                content = result.content[0]
                if hasattr(content, 'text'):
                    response_data = json.loads(content.text)
                    
                    if response_data.get('success'):
                        return response_data.get('stats', {})
                    else:
                        error_msg = response_data.get('error', 'Failed to get stats')
                        self.logger.error(f"Failed to get semantic search stats: {error_msg}")
                        return {'error': error_msg}
                else:
                    raise MCPToolError("Unexpected response format from get_semantic_search_stats")
            else:
                raise MCPToolError("No content in semantic stats response")
                
        except Exception as e:
            error_msg = f"Semantic stats error: {str(e)}"
            self.logger.error(error_msg)
            return {'error': error_msg}
    
    def _convert_semantic_results_to_gui_format(self, semantic_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert semantic search response to GUI-friendly format.
        
        Args:
            semantic_response: Raw response from semantic search
            
        Returns:
            Dict formatted for GUI display
        """
        try:
            results = semantic_response.get('results', [])
            
            # Convert each result to GUI format
            gui_results = []
            for result in results:
                gui_result = {
                    'file_path': result.get('document_path', ''),
                    'file_name': Path(result.get('document_path', '')).name,
                    'relevance_score': float(result.get('hybrid_score', result.get('semantic_score', 0))),
                    'semantic_score': float(result.get('semantic_score', 0)),
                    'keyword_score': float(result.get('keyword_score', 0)),
                    'hybrid_score': float(result.get('hybrid_score', 0)),
                    'content': result.get('content', ''),
                    'metadata': result.get('metadata', {}),
                    'file_type': Path(result.get('document_path', '')).suffix.lower(),
                    'search_type': 'semantic'
                }
                gui_results.append(gui_result)
            
            # Already sorted by relevance in semantic search
            
            return {
                'query': semantic_response.get('query', ''),
                'search_type': semantic_response.get('search_type', 'hybrid'),
                'total_indexed': semantic_response.get('total_indexed', 0),
                'results': gui_results,
                'semantic_engine_stats': semantic_response.get('semantic_engine_stats', {}),
                'success': True
            }
            
        except Exception as e:
            self.logger.error(f"Error converting semantic results: {e}")
            return {
                'query': '',
                'results': [],
                'error': f"Result conversion error: {str(e)}",
                'success': False
            }
    
    def convert_search_results_to_gui_format(self, mcp_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert MCP server response to GUI-friendly format.
        
        Args:
            mcp_response: Raw response from MCP server
            
        Returns:
            Dict formatted for GUI display
        """
        try:
            results = mcp_response.get('results', [])
            
            # Convert each result to GUI format
            gui_results = []
            for result in results:
                gui_result = {
                    'file_path': result.get('file_path', ''),
                    'file_name': Path(result.get('file_path', '')).name,
                    'relevance_score': float(result.get('relevance_score', 0)),
                    'file_size': result.get('file_size', 0),
                    'modified_date': result.get('modified_date', ''),
                    'key_matches': result.get('key_matches', []),
                    'summary': result.get('summary', ''),
                    'reasoning': result.get('reasoning', ''),
                    'confidence': result.get('confidence', 0.0),
                    'file_type': Path(result.get('file_path', '')).suffix.lower()
                }
                gui_results.append(gui_result)
            
            # Sort by relevance score (highest first)
            gui_results.sort(key=lambda x: x['relevance_score'], reverse=True)
            
            return {
                'query': mcp_response.get('query', ''),
                'directory_path': mcp_response.get('directory_path', ''),
                'total_documents_found': mcp_response.get('total_documents_found', 0),
                'total_documents_analyzed': mcp_response.get('total_documents_analyzed', 0),
                'processing_time': mcp_response.get('processing_time', 0),
                'results': gui_results,
                'llm_available': mcp_response.get('llm_available', False),
                'errors': mcp_response.get('errors', [])
            }
            
        except Exception as e:
            self.logger.error(f"Error converting search results: {e}")
            return {
                'query': '',
                'results': [],
                'errors': [f"Result conversion error: {str(e)}"]
            }
    
    async def test_connection(self) -> Dict[str, Any]:
        """
        Test the MCP connection and tool availability.
        
        Returns:
            Dict with connection test results
        """
        test_results = {
            'connected': False,
            'tools_available': [],
            'tools_missing': [],
            'server_info': {},
            'errors': []
        }
        
        try:
            # Test connection
            if await self.connect_to_server():
                test_results['connected'] = True
                test_results['tools_available'] = list(self.available_tools.keys())
                
                # Test a simple tool call (discover_documents with current directory)
                try:
                    current_dir = str(Path.cwd())
                    discover_result = await self.discover_documents(current_dir, ['txt'])
                    test_results['server_info']['test_discovery'] = f"Found {len(discover_result.get('documents', []))} documents"
                except Exception as e:
                    test_results['errors'].append(f"Tool test failed: {str(e)}")
                
            else:
                test_results['errors'].append("Failed to establish connection")
                
        except Exception as e:
            test_results['errors'].append(f"Connection test failed: {str(e)}")
        
        return test_results


class MCPWorkerThread(QThread):
    """
    Worker thread for MCP operations to keep GUI responsive.
    """
    
    # Signals
    connection_result = pyqtSignal(dict)
    search_result = pyqtSignal(dict) 
    error_occurred = pyqtSignal(str)
    
    def __init__(self, mcp_client: MCPClient):
        super().__init__()
        self.mcp_client = mcp_client
        self.operation = None
        self.args = None
    
    def set_operation(self, operation: str, **kwargs):
        """Set the operation to perform."""
        self.operation = operation
        self.args = kwargs
    
    def run(self):
        """Run the MCP operation in the thread."""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            if self.operation == "test_connection":
                result = loop.run_until_complete(self.mcp_client.test_connection())
                self.connection_result.emit(result)
                
            elif self.operation == "search":
                result = loop.run_until_complete(
                    self.mcp_client.search_documents(**self.args)
                )
                self.search_result.emit(result)
                
            elif self.operation == "connect":
                result = loop.run_until_complete(self.mcp_client.connect_to_server())
                self.connection_result.emit({"connected": result})
                
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            loop.close()