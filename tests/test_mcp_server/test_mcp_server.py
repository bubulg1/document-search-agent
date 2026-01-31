"""Tests for MCP server functionality."""

import pytest
import asyncio
import tempfile
import os
from pathlib import Path

from mcp_server.server import DocumentSearchMCPServer
from mcp_server.document_processors.txt_processor import TxtProcessor


class TestMCPServer:
    """Test MCP server functionality."""
    
    def test_server_initialization(self):
        """Test that server initializes correctly."""
        server = DocumentSearchMCPServer()
        assert server.server is not None
        assert len(server.processors) > 0
        assert server.discovery_tool is not None
        assert server.extraction_tool is not None
        assert server.search_tool is not None
    
    def test_processors_available(self):
        """Test that all expected processors are available."""
        server = DocumentSearchMCPServer()
        expected_extensions = ['.docx', '.pdf', '.pptx', '.txt']
        
        for ext in expected_extensions:
            assert ext in server.processors, f"Processor for {ext} not found"


class TestTxtProcessor:
    """Test text processor functionality."""
    
    def test_txt_processor_basic(self):
        """Test basic text processing."""
        processor = TxtProcessor()
        
        # Test with temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            test_content = "This is a test document.\nWith multiple lines."
            f.write(test_content)
            temp_path = f.name
        
        try:
            # Test extraction
            extracted_text = processor.extract_text(temp_path)
            assert extracted_text == test_content
            
            # Test metadata
            metadata = processor.get_metadata(temp_path)
            assert metadata['file_path'] == temp_path
            assert metadata['character_count'] == len(test_content)
            assert metadata['word_count'] == 8
            assert metadata['line_count'] == 2
            
            # Test support
            assert processor.is_supported(temp_path) == True
            assert processor.is_supported('test.pdf') == False
            
        finally:
            os.unlink(temp_path)


@pytest.mark.asyncio
class TestDocumentDiscovery:
    """Test document discovery functionality."""
    
    async def test_discovery_basic(self):
        """Test basic document discovery."""
        server = DocumentSearchMCPServer()
        
        # Create temporary directory with test files
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test files
            test_files = [
                ('test1.txt', 'Content of test file 1'),
                ('test2.py', 'print("Hello World")'),
                ('subdir/test3.txt', 'Content in subdirectory')
            ]
            
            for file_path, content in test_files:
                full_path = Path(temp_dir) / file_path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                full_path.write_text(content)
            
            # Test discovery
            documents = await server.discovery_tool.discover_documents(
                temp_dir, file_types=['.txt', '.py'], max_depth=5
            )
            
            assert len(documents) == 3
            
            # Check document properties
            for doc in documents:
                assert 'file_path' in doc
                assert 'file_name' in doc
                assert 'file_extension' in doc
                assert 'file_size' in doc
                assert doc['is_file'] == True


@pytest.mark.asyncio
class TestTextExtraction:
    """Test text extraction functionality."""
    
    async def test_extraction_basic(self):
        """Test basic text extraction."""
        server = DocumentSearchMCPServer()
        
        # Create test file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            test_content = "This is test content for extraction."
            f.write(test_content)
            temp_path = f.name
        
        try:
            # Test extraction
            result = await server.extraction_tool.extract_text_content(
                temp_path, include_metadata=True
            )
            
            assert result['extraction_successful'] == True
            assert result['text_content'] == test_content
            assert 'processing_time' in result
            assert 'processor_used' in result
            assert 'text_stats' in result
            assert result['text_stats']['character_count'] == len(test_content)
            
        finally:
            os.unlink(temp_path)


@pytest.mark.asyncio
class TestSearchTool:
    """Test search functionality."""
    
    async def test_search_basic(self):
        """Test basic search functionality."""
        server = DocumentSearchMCPServer()
        
        # Create temporary directory with test files
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test files with searchable content
            test_files = [
                ('doc1.txt', 'This document contains Python programming examples.'),
                ('doc2.txt', 'JavaScript is also a programming language.'),
                ('doc3.txt', 'This file has no relevant content.')
            ]
            
            for file_name, content in test_files:
                (Path(temp_dir) / file_name).write_text(content)
            
            # Test search
            result = await server.search_tool.search_documents(
                query="programming",
                directory_path=temp_dir,
                file_types=['.txt'],
                max_results=10
            )
            
            assert result['query'] == "programming"
            assert result['total_files_found'] == 3
            assert len(result['results']) >= 1  # Should find matches
            
            # Check that results are sorted by relevance
            if len(result['results']) > 1:
                scores = [r.get('relevance_score', 0) for r in result['results']]
                assert scores == sorted(scores, reverse=True)


if __name__ == "__main__":
    # Run basic tests
    import sys
    
    print("Running MCP Server Tests...")
    
    # Test server initialization
    try:
        server = DocumentSearchMCPServer()
        print("✓ Server initialization: PASSED")
    except Exception as e:
        print(f"✗ Server initialization: FAILED - {e}")
        sys.exit(1)
    
    # Test processor
    try:
        processor = TxtProcessor()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("Test content")
            temp_path = f.name
        
        text = processor.extract_text(temp_path)
        os.unlink(temp_path)
        assert text == "Test content"
        print("✓ Text processor: PASSED")
    except Exception as e:
        print(f"✗ Text processor: FAILED - {e}")
    
    print("Basic tests completed successfully!")