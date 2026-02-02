#!/usr/bin/env python3
"""
Test MCP Client discover_documents method specifically
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from desktop_app.mcp_client import MCPClient

async def test_discover_documents():
    """Test the discover_documents method specifically."""
    print("🔧 Testing MCP Client discover_documents...")
    print("=" * 50)
    
    client = MCPClient()
    
    try:
        # Connect first
        print("🔍 Connecting...")
        connection_result = await client.test_connection()
        print(f"Connection result: {connection_result}")
        
        if not connection_result.get('connected'):
            print("❌ Connection failed!")
            return
        
        # Test discover_documents with the same parameters the GUI uses
        print("\n🔍 Testing discover_documents...")
        
        directory = r"C:\Users\goswamee\AppData\Local\Temp\search_test_docs"
        file_types = ['docx', 'pdf', 'pptx', 'txt']  # lowercase as GUI converts them
        
        print(f"Directory: {directory}")
        print(f"File types: {file_types}")
        
        discover_result = await client.discover_documents(directory, file_types)
        print(f"Discover result: {discover_result}")
        
        if discover_result.get('success'):
            documents = discover_result.get('documents', [])
            print(f"✅ Discovery successful! Found {len(documents)} documents")
            for doc in documents[:3]:  # Show first 3
                print(f"  - {doc}")
        else:
            print(f"❌ Discovery failed: {discover_result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        try:
            await client.disconnect_from_server()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(test_discover_documents())