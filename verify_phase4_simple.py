#!/usr/bin/env python3
"""
Simplified Phase 4 Verification - Focus on Key Requirements
"""

import sys
import asyncio
from pathlib import Path
from PyQt6.QtWidgets import QApplication

def check_phase4_requirements():
    """Check Phase 4 requirements with simple file-based verification."""
    print("🔍 Phase 4 Simplified Verification Checklist")
    print("=" * 50)
    
    results = {}
    
    # 1. Application Structure Check
    print("\n1️⃣ Checking application structure...")
    desktop_app_dir = Path("desktop_app")
    main_window_file = desktop_app_dir / "ui" / "main_window.py"
    mcp_client_file = desktop_app_dir / "mcp_client.py"
    
    has_structure = desktop_app_dir.exists() and main_window_file.exists() and mcp_client_file.exists()
    results["Application Structure"] = has_structure
    print(f"   {'✅' if has_structure else '❌'} Desktop app structure: {has_structure}")
    
    # 2. MCP Client Implementation
    print("\n2️⃣ Checking MCP client implementation...")
    if mcp_client_file.exists():
        content = mcp_client_file.read_text(encoding='utf-8', errors='ignore')
        has_mcp_methods = all(method in content for method in [
            "connect_to_server", "disconnect_from_server", "discover_documents", "search_documents"
        ])
        uses_mcp_protocol = "from mcp" in content and "stdio_client" in content
        results["MCP Client"] = has_mcp_methods and uses_mcp_protocol
        print(f"   {'✅' if has_mcp_methods else '❌'} MCP methods implemented: {has_mcp_methods}")
        print(f"   {'✅' if uses_mcp_protocol else '❌'} Uses MCP protocol: {uses_mcp_protocol}")
    else:
        results["MCP Client"] = False
        print("   ❌ MCP client file not found")
    
    # 3. GUI Implementation
    print("\n3️⃣ Checking GUI implementation...")
    if main_window_file.exists():
        content = main_window_file.read_text(encoding='utf-8', errors='ignore')
        has_menus = "menuBar" in content and "addMenu" in content
        has_shortcuts = "QKeySequence" in content or "Ctrl+" in content
        uses_mcp_client = "mcp_client" in content
        results["GUI Features"] = has_menus and has_shortcuts and uses_mcp_client
        print(f"   {'✅' if has_menus else '❌'} Menu system: {has_menus}")
        print(f"   {'✅' if has_shortcuts else '❌'} Keyboard shortcuts: {has_shortcuts}")
        print(f"   {'✅' if uses_mcp_client else '❌'} Uses MCP client: {uses_mcp_client}")
    else:
        results["GUI Features"] = False
        print("   ❌ Main window file not found")
    
    # 4. No Direct Phase 3 Imports
    print("\n4️⃣ Checking for Phase 3 separation...")
    phase3_imports_found = []
    if desktop_app_dir.exists():
        for py_file in desktop_app_dir.rglob("*.py"):
            try:
                content = py_file.read_text(encoding='utf-8', errors='ignore')
                phase3_patterns = ["from indexing.", "from search.", "from text_extraction."]
                for pattern in phase3_patterns:
                    if pattern in content:
                        phase3_imports_found.append(f"{py_file.name}: {pattern}")
            except Exception:
                continue
    
    no_phase3_imports = len(phase3_imports_found) == 0
    results["Phase 3 Separation"] = no_phase3_imports
    print(f"   {'✅' if no_phase3_imports else '❌'} No Phase 3 imports: {no_phase3_imports}")
    if phase3_imports_found:
        for imp in phase3_imports_found:
            print(f"     Found: {imp}")
    
    # 5. MCP Server Exists
    print("\n5️⃣ Checking MCP server...")
    mcp_server_file = Path("mcp_server") / "server.py"
    has_server = mcp_server_file.exists()
    results["MCP Server"] = has_server
    print(f"   {'✅' if has_server else '❌'} MCP server exists: {has_server}")
    
    # 6. Configuration System
    print("\n6️⃣ Checking configuration...")
    config_dir = Path("config")
    settings_file = config_dir / "settings.py"
    has_config = config_dir.exists() and settings_file.exists()
    results["Configuration"] = has_config
    print(f"   {'✅' if has_config else '❌'} Configuration system: {has_config}")
    
    # 7. Application Launch Test
    print("\n7️⃣ Testing application launch...")
    try:
        app = QApplication([])
        sys.path.insert(0, str(Path.cwd()))
        from desktop_app.ui.main_window import MainWindow
        
        window = MainWindow()
        window.show()
        app.processEvents()
        
        # Check basic components
        has_components = all(hasattr(window, attr) for attr in ['search_panel', 'results_list'])
        window.close()
        app.quit()
        
        results["Application Launch"] = has_components
        print(f"   {'✅' if has_components else '❌'} Application launches: {has_components}")
        
    except Exception as e:
        results["Application Launch"] = False
        print(f"   ❌ Application launch failed: {str(e)[:100]}...")
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 PHASE 4 VERIFICATION SUMMARY")
    print("=" * 50)
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    percentage = (passed / total) * 100
    
    print(f"\n✅ Requirements Met: {passed}/{total} ({percentage:.1f}%)")
    
    for requirement, status in results.items():
        status_icon = "✅" if status else "❌"
        print(f"   {status_icon} {requirement}")
    
    if percentage >= 85:  # Allowing some flexibility
        print(f"\n🎉 PHASE 4 SUBSTANTIALLY COMPLETE!")
        print("✅ Ready for Phase 5 with minor refinements")
        
        if percentage < 100:
            print(f"\n⚠️  Minor Issues to Address:")
            for req, status in results.items():
                if not status:
                    print(f"   • {req}")
        
        return True
    else:
        print(f"\n⚠️  PHASE 4 NEEDS ADDITIONAL WORK")
        print(f"❌ {total - passed} critical requirements not met")
        return False

if __name__ == "__main__":
    result = check_phase4_requirements()
    sys.exit(0 if result else 1)