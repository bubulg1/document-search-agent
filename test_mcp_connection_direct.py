#!/usr/bin/env python3
"""
Direct MCP Connection Test
=========================

Test the MCP client connection directly to identify the issue.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from desktop_app.mcp_client import MCPClient

async def test_mcp_connection():
    """Test MCP connection directly."""
    print("🔧 Testing MCP Connection...")
    print("=" * 50)
    
    client = MCPClient()
    
    # Print client configuration
    print(f"Python executable: {client.python_executable}")
    print(f"Server script path: {client.server_script_path}")
    print(f"Connection timeout: {client.connection_timeout}")
    
    try:
        # Test connection
        print("\n🔍 Testing connection...")
        result = await client.test_connection()
        print(f"Connection result: {result}")
        
        if result.get('connected'):
            print("✅ MCP connection successful!")
            
            # Test tool listing
            print("\n🛠️ Listing available tools...")
            tools_result = await client.list_tools()
            print(f"Tools: {tools_result}")
            
        else:
            print("❌ MCP connection failed!")
            
    except Exception as e:
        print(f"❌ Connection error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        try:
            await client.disconnect_from_server()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(test_mcp_connection())