#!/usr/bin/env python3
"""
Test LLM Availability
======================
"""

import sys
sys.path.insert(0, '.')

import asyncio
from llm_integration.ollama_client import OllamaClient


async def test_llm_availability():
    """Test if the LLM client is working properly."""
    
    print("🔍 Testing LLM Availability...")
    
    # Initialize client
    client = OllamaClient(
        base_url="http://localhost:11434",
        model="llama3.2",
        timeout=30
    )
    
    print(f"   Base URL: {client.base_url}")
    print(f"   Model: {client.model}")
    print(f"   Client initialized: {client.client is not None}")
    print(f"   Executor initialized: {client.executor is not None}")
    
    # Test availability
    try:
        is_available = await client.is_available()
        print(f"   LLM Available: {is_available}")
        
        if not is_available:
            print("   Checking available models...")
            models = await client._get_available_models()
            print(f"   Available models: {models}")
    except Exception as e:
        print(f"   ❌ Error checking availability: {e}")
        import traceback
        traceback.print_exc()
    
    # Test a simple analysis if available
    if is_available:
        try:
            print("\n🧪 Testing LLM Analysis...")
            test_query = "Technologies used include Python, PyQt6, and MCP protocol"
            test_document = "This document outlines the technical requirements for our document search system. Technologies used include Python, PyQt6, and MCP protocol for efficient document processing."
            
            result = await client.analyze_relevance(
                query=test_query,
                document_text=test_document,
                document_path="test_doc.txt"
            )
            
            print(f"   Success: {result.get('success', False)}")
            print(f"   Relevance Score: {result.get('relevance_score', 0)}")
            print(f"   Confidence: {result.get('confidence', 0)}")
            print(f"   Method: {result.get('method', 'unknown')}")
            print(f"   Processing Time: {result.get('processing_time', 0):.3f}s")
            print(f"   Key Matches: {result.get('key_matches', [])}")
            print(f"   Reasoning: {result.get('reasoning', 'N/A')}")
        
        except Exception as e:
            print(f"   ❌ Error during analysis: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_llm_availability())