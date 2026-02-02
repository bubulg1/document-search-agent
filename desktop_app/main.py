#!/usr/bin/env python3
"""
Document Search Agent - Desktop GUI Application
==============================================

Main entry point for the PyQt6 desktop application.
Phase 4: Desktop GUI Implementation with MCP Client Architecture

This application serves as an MCP CLIENT that communicates with 
the MCP SERVER from Phase 3 for all document operations.
"""

import sys
import os
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from desktop_app.ui.main_window import MainWindow


def setup_application():
    """Configure the QApplication with proper settings."""
    app = QApplication(sys.argv)
    
    # Application properties
    app.setApplicationName("Document Search Agent")
    app.setApplicationVersion("4.0 (Phase 4: Desktop GUI)")
    app.setOrganizationName("Document Search Agent Team")
    
    # Enable high DPI scaling (PyQt6 handles this automatically)
    # Note: PyQt6 enables high DPI scaling by default
    
    # Set application icon (if available)
    # Future: Add app.setWindowIcon(QIcon("resources/app_icon.ico"))
    
    # Set default font
    font = QFont()
    font.setPointSize(9)
    app.setFont(font)
    
    return app


def check_requirements():
    """Check if all required dependencies are available."""
    try:
        # Verify PyQt6 is working
        from PyQt6.QtWidgets import QApplication
        
        # Verify project structure
        project_root = Path(__file__).parent.parent
        required_paths = [
            project_root / "config",
            project_root / "mcp_server", 
            project_root / "llm_integration"
        ]
        
        for path in required_paths:
            if not path.exists():
                raise FileNotFoundError(f"Required directory not found: {path}")
        
        return True
        
    except ImportError as e:
        QMessageBox.critical(
            None, 
            "Missing Dependencies",
            f"Required dependencies not found: {e}\n\n"
            "Please ensure PyQt6 is installed:\n"
            "pip install PyQt6"
        )
        return False
    except FileNotFoundError as e:
        QMessageBox.critical(
            None,
            "Project Structure Error", 
            f"Project structure incomplete: {e}\n\n"
            "Please ensure you're running from the correct directory."
        )
        return False


def main():
    """Main application entry point."""
    
    # Check requirements before starting
    if not check_requirements():
        return 1
    
    # Create and configure application
    app = setup_application()
    
    try:
        # Create and show main window
        window = MainWindow()
        
        # Show welcome message in status
        window.status_label.setText("Document Search Agent started - MCP Client ready for connection")
        
        # For testing: Add some placeholder results to visualize layout
        window.add_result_placeholder("example_document.docx", 85)
        window.add_result_placeholder("project_notes.txt", 72)
        window.add_result_placeholder("presentation.pptx", 91)
        
        print("🚀 Document Search Agent GUI Started")
        print("=" * 50)
        print("Phase 4: Desktop GUI Implementation")
        print("Status: UI Foundation Complete")
        print("Architecture: MCP Client → MCP Server")
        print()
        print("✅ Main window displayed")
        print("✅ Menu bar structure created") 
        print("✅ Search panel layout ready")
        print("✅ Results panel with splitter")
        print("✅ Status bar with indicators")
        print()
        print("📋 Next Steps:")
        print("   • Implement MCP client integration")
        print("   • Add result item widgets") 
        print("   • Connect search functionality")
        print("   • Add settings dialog")
        print()
        print("🖥️ GUI is now running...")
        
        # Start the event loop
        return app.exec()
        
    except Exception as e:
        # Handle any startup errors
        QMessageBox.critical(
            None,
            "Application Error",
            f"Failed to start application:\n{e}"
        )
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)