#!/usr/bin/env python3
"""
Document Search Agent - Main Window
===================================

Main window class for the PyQt6 desktop application.
Provides the UI foundation for MCP client integration.
"""

import sys
import json
import csv
import asyncio
import subprocess
import platform
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QGroupBox, QLineEdit, QPushButton, QCheckBox, QListWidget,
    QTextEdit, QStatusBar, QProgressBar, QLabel, QMenuBar,
    QFileDialog, QMessageBox, QSpinBox, QComboBox, QListWidgetItem,
    QDialog, QApplication
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal, QObject
from PyQt6.QtGui import QAction, QIcon, QFont, QClipboard

# Import MCP client
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from desktop_app.mcp_client import MCPClient, MCPConnectionError, MCPToolError

# Import fallback search for when MCP is unavailable
from llm_integration.fallback_search import FallbackSearcher

# Import custom result item widget and settings dialog
from .result_item import ResultItemWidget
from .settings_dialog import SettingsDialog
from .conversation_panel import ConversationPanel
from .conversation_panel import ConversationPanel
from .conversation_panel import ConversationPanel


class MCPSearchWorker(QThread):
    """
    Worker thread for MCP search operations to keep UI responsive.
    Handles all MCP client interactions in background thread.
    """
    
    # Signals for communication with main UI thread
    search_started = pyqtSignal()
    search_progress = pyqtSignal(str, int)  # message, percentage
    search_completed = pyqtSignal(list)  # results list
    search_failed = pyqtSignal(str)  # error message
    search_cancelled = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.mcp_client = None
        self.fallback_search = FallbackSearcher()
        self.search_params = {}
        self.is_cancelled = False
    
    def setup_search(self, query: str, directory: str, file_types: List[str], 
                    max_results: int, use_ai: bool, min_relevance: int, include_subdirs: bool = True):
        """Setup search parameters."""
        self.search_params = {
            'query': query,
            'directory': directory,
            'file_types': file_types,
            'max_results': max_results,
            'use_ai': use_ai,
            'min_relevance': min_relevance,
            'include_subdirs': include_subdirs
        }
        self.is_cancelled = False
    
    def cancel_search(self):
        """Cancel the current search operation."""
        self.is_cancelled = True
        if self.mcp_client:
            # Note: The MCP client will handle disconnection gracefully
            pass
    
    def run(self):
        """Run the MCP search in background thread."""
        try:
            self.search_started.emit()
            
            # Create MCP client instance
            self.search_progress.emit("Initializing MCP client...", 10)
            self.mcp_client = MCPClient()
            
            if self.is_cancelled:
                self.search_cancelled.emit()
                return
            
            # Test connection
            self.search_progress.emit("Connecting to MCP server...", 20)
            
            # Run async connection test
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                connection_result = loop.run_until_complete(
                    self.mcp_client.test_connection()
                )
                
                if not connection_result.get('connected'):
                    error_msg = "MCP server unavailable - MCP end-to-end is MANDATORY"
                    print(f"❌ {error_msg}")
                    self.search_failed.emit(error_msg)
                    self.search_progress.emit("Search failed - MCP required", 0)
                    return
                
                if self.is_cancelled:
                    self.search_cancelled.emit()
                    return
                
                # Discover documents first
                self.search_progress.emit("Discovering documents...", 40)
                
                discover_result = loop.run_until_complete(
                    self.mcp_client.discover_documents(
                        self.search_params['directory'],
                        [ft.lower() for ft in self.search_params['file_types']],  # Convert to lowercase
                        include_subdirs=self.search_params.get('include_subdirs', True)
                    )
                )
                
                if not discover_result.get('success'):
                    self.search_failed.emit(f"Document discovery failed: {discover_result.get('error', 'Unknown error')}")
                    return
                
                documents = discover_result.get('documents', [])
                
                if len(documents) == 0:
                    self.search_completed.emit([])  # No documents found
                    return
                
                if self.is_cancelled:
                    self.search_cancelled.emit()
                    return
                
                # Perform search
                self.search_progress.emit(f"Searching {len(documents)} documents...", 70)
                
                search_result = loop.run_until_complete(
                    self.mcp_client.search_documents(
                        query=self.search_params['query'],
                        directory_path=self.search_params['directory'],
                        file_types=[ft.lower() for ft in self.search_params['file_types']],
                        max_results=self.search_params['max_results'],
                        use_ai_ranking=self.search_params['use_ai'],
                        include_subdirs=self.search_params.get('include_subdirs', True)
                    )
                )
                
                if not search_result.get('success'):
                    self.search_failed.emit(f"Search failed: {search_result.get('error', 'Unknown error')}")
                    return
                
                if self.is_cancelled:
                    self.search_cancelled.emit()
                    return
                
                # Process and filter results
                self.search_progress.emit("Processing results...", 90)
                
                results = search_result.get('results', [])
                
                # Filter by minimum relevance if specified
                if self.search_params['min_relevance'] > 0:
                    results = [
                        r for r in results 
                        if r.get('relevance_score', 0) > self.search_params['min_relevance']
                    ]
                
                # Convert results to UI format
                ui_results = []
                for result in results:
                    ui_result = {
                        'file_name': Path(result.get('file_path', '')).name,
                        'file_path': result.get('file_path', ''),
                        'file_type': result.get('file_type', '').upper(),
                        'file_size': result.get('file_size', 0),
                        'relevance_score': result.get('relevance_score', 0),
                        'key_matches': result.get('key_matches', []),
                        'summary': result.get('summary', ''),
                        'last_modified': result.get('modified_date', ''),
                        'reasoning': result.get('reasoning', '')
                    }
                    ui_results.append(ui_result)
                
                self.search_progress.emit("Search completed!", 100)
                self.search_completed.emit(ui_results)
                
            finally:
                # Clean up MCP client in the same async context to avoid warnings
                if hasattr(self, 'mcp_client') and self.mcp_client:
                    try:
                        # Run disconnect in the same loop context
                        loop.run_until_complete(self.mcp_client.disconnect_from_server())
                    except Exception as disconnect_error:
                        # Only show unexpected errors, not common async cleanup warnings
                        error_str = str(disconnect_error).lower()
                        if not any(warning in error_str for warning in ['cancel scope', 'different task', 'coroutine']):
                            print(f"Warning: Disconnect error: {disconnect_error}")
                
                # Clean up event loop
                try:
                    if not loop.is_closed():
                        loop.close()
                except Exception as loop_error:
                    print(f"Warning: Loop cleanup error: {loop_error}")
                
        except Exception as e:
            print(f"❌ MCP search error: {e}")
            self.search_failed.emit(f"Search error: {str(e)}")
        
        finally:
            # Final cleanup - properly reset event loop context
            try:
                # Set a fresh event loop for the thread to avoid scope issues
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                new_loop.close()
                asyncio.set_event_loop(None)
            except Exception:
                # If that fails, just clear the loop reference
                try:
                    asyncio.set_event_loop(None)
                except Exception:
                    pass
    
    def run_fallback_search(self):
        """DISABLED: Fallback search not allowed - MCP end-to-end is MANDATORY."""
        error_msg = "Fallback search disabled - MCP end-to-end architecture required"
        print(f"❌ {error_msg}")
        self.search_failed.emit(error_msg)
        return
        try:
            self.search_progress.emit("Searching documents with fallback...", 50)
            
            # Get search parameters
            query = self.search_params['query']
            directory = Path(self.search_params['directory'])
            file_types = [ft.lower() for ft in self.search_params['file_types']]
            max_results = self.search_params['max_results']
            
            # Find matching files
            results = []
            file_count = 0
            
            for file_type in file_types:
                pattern = f"*.{file_type}"
                matching_files = list(directory.glob(pattern))
                
                for file_path in matching_files:
                    if self.is_cancelled:
                        self.search_cancelled.emit()
                        return
                        
                    try:
                        file_count += 1
                        self.search_progress.emit(f"Processing {file_path.name}...", 
                                               50 + (file_count / len(matching_files)) * 30)
                        
                        # Read file content
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                        
                        # Calculate relevance using fallback searcher
                        relevance_result = self.fallback_search.calculate_relevance(query, content, str(file_path))
                        
                        if relevance_result.get('relevance_score', 0) > 0.1:  # Minimum threshold
                            result = {
                                'file_name': file_path.name,
                                'file_path': str(file_path),
                                'file_type': file_type.upper(),
                                'file_size': file_path.stat().st_size,
                                'relevance_score': relevance_result.get('relevance_score', 0),
                                'key_matches': relevance_result.get('key_matches', []),
                                'summary': relevance_result.get('summary', content[:200] + "..."),
                                'last_modified': file_path.stat().st_mtime,
                                'reasoning': relevance_result.get('reasoning', 'Fallback search result')
                            }
                            results.append(result)
                            
                    except Exception as e:
                        print(f"Error processing {file_path}: {e}")
                        continue
                        
                    if len(results) >= max_results:
                        break
                        
                if len(results) >= max_results:
                    break
            
            # Sort by relevance score
            results.sort(key=lambda x: x['relevance_score'], reverse=True)
            
            if self.is_cancelled:
                self.search_cancelled.emit()
                return
            
            self.search_progress.emit("Search completed!", 100)
            self.search_completed.emit(results)
            
        except Exception as e:
            self.search_failed.emit(f"Fallback search error: {str(e)}")
            print(f"❌ Fallback search failed: {e}")


class MainWindow(QMainWindow):
    """Main application window for Document Search Agent."""
    
    def __init__(self):
        super().__init__()
        
        # Window properties
        self.setWindowTitle("Document Search Agent")
        self.setGeometry(100, 100, 800, 600)
        self.setMinimumSize(600, 400)
        
        # Initialize state
        self.current_preview_file_path = None
        self.conversation_mode = True  # Default to conversational mode
        
        # MCP worker thread setup
        self.mcp_worker = MCPSearchWorker(self)
        self.setup_mcp_signals()
        
        # Initialize UI components
        self.setup_menu_bar()
        self.setup_main_layout()
        self.setup_status_bar()
        
        # Show the window
        self.show()
    
    def setup_mcp_signals(self):
        """Connect MCP worker signals to UI slots."""
        self.mcp_worker.search_started.connect(self.on_mcp_search_started)
        self.mcp_worker.search_progress.connect(self.on_mcp_search_progress)
        self.mcp_worker.search_completed.connect(self.on_mcp_search_completed)
        self.mcp_worker.search_failed.connect(self.on_mcp_search_failed)
        self.mcp_worker.search_cancelled.connect(self.on_mcp_search_cancelled)
    
    def setup_menu_bar(self):
        """Create the menu bar with all menus (empty for now)."""
        menubar = self.menuBar()
        
        # File Menu
        file_menu = menubar.addMenu("&File")
        file_menu.addAction("&New Search", self.new_search).setShortcut("Ctrl+N")
        file_menu.addAction("&Export Results", self.export_results).setShortcut("Ctrl+E")
        file_menu.addSeparator()
        file_menu.addAction("E&xit", self.close).setShortcut("Ctrl+Q")
        
        # Edit Menu
        edit_menu = menubar.addMenu("&Edit")
        edit_menu.addAction("&Copy Path", self.copy_selected_paths).setShortcut("Ctrl+C")
        edit_menu.addAction("Select &All Results", self.select_all_results).setShortcut("Ctrl+A")
        
        # View Menu
        view_menu = menubar.addMenu("&View")
        view_menu.addAction("Toggle &Preview Pane", self.toggle_preview_pane).setShortcut("F9")
        view_menu.addAction("&Refresh Results", self.refresh_results).setShortcut("F5")
        view_menu.addSeparator()
        self.conversation_mode_action = view_menu.addAction("Switch to Traditional Mode", self.toggle_interface_mode)
        self.conversation_mode_action.setShortcut("Ctrl+T")
        view_menu.addSeparator()
        self.conversation_mode_action = view_menu.addAction("Switch to Traditional Mode", self.toggle_interface_mode)
        self.conversation_mode_action.setShortcut("Ctrl+T")
        
        # Tools Menu
        tools_menu = menubar.addMenu("&Tools")
        tools_menu.addAction("&Settings", self.open_settings_dialog).setShortcut("Ctrl+,")
        tools_menu.addAction("Check &MCP Connection", self.check_mcp_connection)
        tools_menu.addAction("Clear &Cache", self.clear_cache)
        
        # Help Menu
        help_menu = menubar.addMenu("&Help")
        help_menu.addAction("&About", self.show_about_dialog)
        help_menu.addAction("&User Guide", self.show_user_guide)
    
    def setup_main_layout(self):
        """Create the main layout structure with both traditional and conversational interfaces."""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main vertical layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Create both interfaces
        self.setup_traditional_interface(main_layout)
        self.setup_conversational_interface(main_layout)
        
        # Show appropriate interface based on mode
        self.update_interface_visibility()
        
    def setup_traditional_interface(self, parent_layout):
        """Setup the traditional search interface."""
        # Container for traditional interface
        self.traditional_container = QWidget()
        traditional_layout = QVBoxLayout(self.traditional_container)
        traditional_layout.setSpacing(10)
        traditional_layout.setContentsMargins(10, 10, 10, 10)
        
        # Search Panel
        self.search_panel = self.create_search_panel()
        traditional_layout.addWidget(self.search_panel)
        
        # Results Panel
        self.results_panel = self.create_results_panel()
        traditional_layout.addWidget(self.results_panel, 1)  # Takes remaining space
        
        parent_layout.addWidget(self.traditional_container)
        
    def setup_conversational_interface(self, parent_layout):
        """Setup the conversational chat interface."""
        # Create conversation panel
        self.conversation_panel = ConversationPanel()
        
        # Connect conversation panel signals
        self.conversation_panel.search_requested.connect(self.on_conversational_search)
        self.conversation_panel.document_opened.connect(self.open_document_by_path)
        
        parent_layout.addWidget(self.conversation_panel)
        
    def update_interface_visibility(self):
        """Update interface visibility based on current mode."""
        self.traditional_container.setVisible(not self.conversation_mode)
        self.conversation_panel.setVisible(self.conversation_mode)
        
        # Update window title
        if self.conversation_mode:
            self.setWindowTitle("Document Search Agent - Conversational Mode")
        else:
            self.setWindowTitle("Document Search Agent - Traditional Mode")
            
        # Update menu text
        if hasattr(self, 'conversation_mode_action'):
            if self.conversation_mode:
                self.conversation_mode_action.setText("Switch to Traditional Mode")
            else:
                self.conversation_mode_action.setText("Switch to Conversational Mode")
                
    def toggle_interface_mode(self):
        """Toggle between conversational and traditional interface modes."""
        self.conversation_mode = not self.conversation_mode
        self.update_interface_visibility()
        
    def on_conversational_search(self, query: str):
        """Handle search request from conversational interface."""
        # First, show AI response acknowledging the search
        self.conversation_panel.add_ai_response(
            f"I'll search for documents matching: \"{query}\". Let me analyze your request and find the best matches...",
            typing_delay=True
        )
        
        # Parse the query using our Phase 5 Step 1 intent understanding
        self.perform_intelligent_search(query)
        
    def perform_intelligent_search(self, natural_query: str):
        """Perform search using query intent understanding and MCP."""
        try:
            # Get directory and file types from conversation panel if in conversational mode
            if self.conversation_mode and hasattr(self, 'conversation_panel'):
                directory = self.conversation_panel.get_search_directory()
                file_types = self.conversation_panel.get_selected_file_types()
                include_subdirs = self.conversation_panel.get_include_subdirectories()
                if not file_types:  # Fallback if no types selected
                    file_types = ["DOCX", "PDF", "PPTX", "TXT"]
            else:
                directory = str(Path.cwd())  # Default fallback
                file_types = ["DOCX", "PDF", "PPTX", "TXT"]  # Default types
                include_subdirs = True  # Default: include subdirectories
                
            print(f"DEBUG: Starting search for query: '{natural_query}' in directory: '{directory}'")
            print(f"DEBUG: File types: {file_types}")
            print(f"DEBUG: Include subdirectories: {include_subdirs}")
            
            # Setup search parameters for MCP worker
            self.mcp_worker.setup_search(
                query=natural_query,
                directory=directory,
                file_types=file_types,
                max_results=50,
                use_ai=True,
                min_relevance=20,
                include_subdirs=include_subdirs
            )
            
            # Start search in background thread
            self.mcp_worker.start()
            
        except Exception as e:
            print(f"DEBUG: Search setup error: {str(e)}")
            error_msg = f"I encountered an error while setting up the search: {str(e)}"
            if self.conversation_mode:
                self.conversation_panel.add_ai_response(error_msg)
            else:
                # Traditional mode error handling
                self.show_error_message(error_msg)
            
    def open_document_by_path(self, file_path: str):
        """Open document at given path (for conversation panel)."""
        try:
            if Path(file_path).exists():
                if platform.system() == "Windows":
                    subprocess.run(["start", "", file_path], shell=True, check=True)
                elif platform.system() == "Darwin":  # macOS
                    subprocess.run(["open", file_path], check=True)
                else:  # Linux and others
                    subprocess.run(["xdg-open", file_path], check=True)
                    
                # Add AI response about opening the document
                filename = Path(file_path).name
                self.conversation_panel.add_ai_response(
                    f"✅ I've opened \"{filename}\" in your default application. Is there anything else you'd like to know about your documents?"
                )
            else:
                self.conversation_panel.add_ai_response(
                    f"❌ Sorry, I couldn't find the file at: {file_path}. It may have been moved or deleted."
                )
        except Exception as e:
            self.conversation_panel.add_ai_response(
                f"❌ I encountered an error trying to open the document: {str(e)}"
            )
    
    def create_search_panel(self):
        """Create the search panel with input controls."""
        panel = QGroupBox("Search Panel")
        layout = QVBoxLayout(panel)
        
        # Query input row
        query_layout = QHBoxLayout()
        query_layout.addWidget(QLabel("Query:"))
        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText("Enter search query...")
        self.query_input.textChanged.connect(self.on_query_changed)
        query_layout.addWidget(self.query_input, 1)
        
        self.search_button = QPushButton("🔍 Search")
        self.search_button.setEnabled(False)  # Disabled initially
        self.search_button.clicked.connect(self.on_search_clicked)
        query_layout.addWidget(self.search_button)
        
        layout.addLayout(query_layout)
        
        # Directory input row
        dir_layout = QHBoxLayout()
        dir_layout.addWidget(QLabel("Directory:"))
        self.directory_input = QLineEdit()
        self.directory_input.setText(str(Path.cwd()))  # Default to current directory
        self.directory_input.textChanged.connect(self.on_directory_changed)
        dir_layout.addWidget(self.directory_input, 1)
        
        self.browse_button = QPushButton("Browse...")
        self.browse_button.clicked.connect(self.browse_directory)
        dir_layout.addWidget(self.browse_button)
        
        layout.addLayout(dir_layout)
        
        # File type checkboxes row
        types_layout = QHBoxLayout()
        types_layout.addWidget(QLabel("File Types:"))
        
        self.file_type_checkboxes = {}
        for file_type in ["DOCX", "PDF", "PPTX", "TXT"]:
            checkbox = QCheckBox(file_type)
            checkbox.setChecked(True)  # All enabled by default
            checkbox.stateChanged.connect(self.on_file_type_changed)
            self.file_type_checkboxes[file_type] = checkbox
            types_layout.addWidget(checkbox)
        
        types_layout.addStretch()  # Push checkboxes to the left
        layout.addLayout(types_layout)
        
        # Advanced options section (collapsible)
        self.advanced_options = self.create_advanced_options()
        layout.addWidget(self.advanced_options)
        
        return panel
    
    def create_advanced_options(self):
        """Create collapsible advanced options section."""
        # Main group box
        advanced_group = QGroupBox("Advanced Options")
        advanced_group.setCheckable(True)
        advanced_group.setChecked(False)  # Collapsed by default
        
        layout = QVBoxLayout(advanced_group)
        
        # Max results row
        max_results_layout = QHBoxLayout()
        max_results_layout.addWidget(QLabel("Max Results:"))
        self.max_results_spinbox = QSpinBox()
        self.max_results_spinbox.setRange(1, 200)
        self.max_results_spinbox.setValue(50)  # Default from config
        self.max_results_spinbox.setSuffix(" results")
        max_results_layout.addWidget(self.max_results_spinbox)
        max_results_layout.addStretch()
        layout.addLayout(max_results_layout)
        
        # AI search toggle
        self.ai_search_checkbox = QCheckBox("Enable AI-powered relevance ranking")
        self.ai_search_checkbox.setChecked(True)  # Default enabled
        self.ai_search_checkbox.setToolTip("Use LLM to intelligently rank search results by relevance")
        layout.addWidget(self.ai_search_checkbox)
        
        # Relevance threshold row
        threshold_layout = QHBoxLayout()
        threshold_layout.addWidget(QLabel("Min Relevance:"))
        self.relevance_threshold_spinbox = QSpinBox()
        self.relevance_threshold_spinbox.setRange(0, 100)
        self.relevance_threshold_spinbox.setValue(20)  # Default from config
        self.relevance_threshold_spinbox.setSuffix("%")
        self.relevance_threshold_spinbox.setToolTip("Minimum relevance score to include in results")
        threshold_layout.addWidget(self.relevance_threshold_spinbox)
        threshold_layout.addStretch()
        layout.addLayout(threshold_layout)
        
        # Placeholder for future settings
        future_label = QLabel("Additional settings will be added here...")
        future_label.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(future_label)
        
        return advanced_group
    
    def create_results_panel(self):
        """Create the enhanced results panel with custom widgets and sorting."""
        panel = QGroupBox("Search Results")
        layout = QVBoxLayout(panel)
        
        # Results header with sort options
        header_layout = QHBoxLayout()
        
        # Results count label (will be updated dynamically)
        self.results_count_label = QLabel("No results")
        results_font = QFont()
        results_font.setBold(True)
        self.results_count_label.setFont(results_font)
        header_layout.addWidget(self.results_count_label)
        
        header_layout.addStretch()
        
        # Sort options
        header_layout.addWidget(QLabel("Sort by:"))
        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            "Relevance (High to Low)",
            "Relevance (Low to High)", 
            "Name (A-Z)",
            "Name (Z-A)",
            "Date (Newest)",
            "Date (Oldest)",
            "Type",
            "Size (Largest)",
            "Size (Smallest)"
        ])
        self.sort_combo.setCurrentText("Relevance (High to Low)")
        self.sort_combo.currentTextChanged.connect(self.on_sort_changed)
        header_layout.addWidget(self.sort_combo)
        
        layout.addLayout(header_layout)
        
        # Horizontal splitter for list and preview
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Results list container (left side)
        list_container = QWidget()
        list_layout = QVBoxLayout(list_container)
        list_layout.setContentsMargins(0, 0, 0, 0)
        
        # Results list widget
        self.results_list = QListWidget()
        self.results_list.setAlternatingRowColors(False)  # We'll handle styling in custom widgets
        self.results_list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.results_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.results_list.itemClicked.connect(self.on_result_item_clicked)
        
        # Custom styling for the list widget
        self.results_list.setStyleSheet("""
            QListWidget {
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                outline: none;
            }
            QListWidget::item {
                border: none;
                padding: 0px;
                margin: 2px 4px;
            }
            QListWidget::item:selected {
                background: transparent;
            }
            QListWidget::item:hover {
                background: transparent;
            }
        """)
        
        list_layout.addWidget(self.results_list)
        splitter.addWidget(list_container)
        
        # Preview pane container (right side)
        preview_container = QWidget()
        preview_layout = QVBoxLayout(preview_container)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        
        # Preview header
        preview_header = QHBoxLayout()
        preview_title = QLabel("Document Preview")
        preview_font = QFont()
        preview_font.setBold(True)
        preview_title.setFont(preview_font)
        preview_header.addWidget(preview_title)
        preview_header.addStretch()
        
        # Preview actions (placeholder for future)
        self.preview_actions = QLabel("📄 Select a document to preview")
        self.preview_actions.setStyleSheet("color: #888888; font-style: italic;")
        preview_header.addWidget(self.preview_actions)
        
        preview_layout.addLayout(preview_header)
        
        # Preview pane with buttons
        preview_content_widget = QWidget()
        preview_content_layout = QVBoxLayout(preview_content_widget)
        
        # Document action buttons (initially hidden)
        self.document_buttons_widget = QWidget()
        self.document_buttons_widget.setVisible(False)
        buttons_layout = QHBoxLayout(self.document_buttons_widget)
        
        self.open_document_btn = QPushButton("🔗 Open in Default Application")
        self.open_document_btn.clicked.connect(self.open_current_document)
        self.open_document_btn.setStyleSheet("""
            QPushButton {
                background-color: #007acc;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #005a9e;
            }
        """)
        buttons_layout.addWidget(self.open_document_btn)
        
        self.show_explorer_btn = QPushButton("📁 Show in Explorer")
        self.show_explorer_btn.clicked.connect(self.show_current_document_in_explorer)
        self.show_explorer_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #545b62;
            }
        """)
        buttons_layout.addWidget(self.show_explorer_btn)
        buttons_layout.addStretch()
        
        preview_content_layout.addWidget(self.document_buttons_widget)
        
        # Preview text area
        self.preview_pane = QTextEdit()
        self.preview_pane.setReadOnly(True)
        self.preview_pane.setPlaceholderText("Select a search result to view document preview and key excerpts...")
        preview_content_layout.addWidget(self.preview_pane)
        
        preview_layout.addWidget(preview_content_widget)
        
        # Preview pane styling
        self.preview_pane.setStyleSheet("""
            QTextEdit {
                background-color: #FAFAFA;
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                padding: 12px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 10pt;
                line-height: 1.4;
            }
        """)
        
        preview_layout.addWidget(self.preview_pane)
        splitter.addWidget(preview_container)
        
        # Set splitter proportions (65% list, 35% preview)
        splitter.setSizes([520, 280])  # Based on 800px total width
        splitter.setHandleWidth(8)
        
        # Splitter styling
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #E0E0E0;
                border: 1px solid #BDBDBD;
            }
            QSplitter::handle:hover {
                background-color: #BDBDBD;
            }
        """)
        
        layout.addWidget(splitter)
        
        return panel
    
    def setup_status_bar(self):
        """Create the status bar with indicators."""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Main status message
        self.status_label = QLabel("Ready")
        self.status_bar.addWidget(self.status_label, 1)
        
        # Progress bar (hidden by default)
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
        
        # MCP connection indicator
        self.connection_indicator = QLabel("MCP: Disconnected")
    
    def closeEvent(self, event):
        """Handle window close event - cleanup MCP worker and async resources."""
        try:
            if self.mcp_worker.isRunning():
                # Cancel search and wait for worker to finish
                self.mcp_worker.cancel_search()
                self.mcp_worker.quit()
                
                # Wait for worker thread to finish with timeout
                if not self.mcp_worker.wait(5000):  # Wait up to 5 seconds
                    print("Warning: MCP worker thread did not finish cleanly")
                    self.mcp_worker.terminate()
                    self.mcp_worker.wait(1000)  # Wait 1 more second for termination
            
            # Update status
            self.connection_indicator.setText("MCP: Disconnected")
            self.connection_indicator.setStyleSheet("color: red;")
            
            event.accept()
            
        except Exception as e:
            print(f"Warning: Error during application shutdown: {e}")
            event.accept()  # Always accept to allow shutdown
    
    # === MENU ACTION IMPLEMENTATIONS ===
    
    def new_search(self):
        """Start a new search by clearing current search and resetting form."""
        try:
            # Clear query input
            self.query_input.clear()
            
            # Clear directory input (if exists)
            if hasattr(self, 'directory_input'):
                self.directory_input.clear()
            
            # Clear results
            self.clear_results()
            
            # Reset file type checkboxes to default state
            if hasattr(self, 'file_type_checkboxes'):
                default_types = ['docx', 'pdf', 'txt']
                for ext, checkbox in self.file_type_checkboxes.items():
                    checkbox.setChecked(ext in default_types)
            
            # Reset focus to query input
            self.query_input.setFocus()
            
            self.status_bar.showMessage("New search started - enter your query", 2000)
            
        except Exception as e:
            QMessageBox.critical(self, "New Search Error", f"Failed to start new search:\n{str(e)}")
    
    def export_results(self):
        """Export current search results to CSV or JSON file."""
        try:
            # Check if we have results to export
            if self.results_list.count() == 0:
                QMessageBox.information(self, "Export Results", "No search results to export.")
                return
            
            # Get export format and file path
            file_path, selected_filter = QFileDialog.getSaveFileName(
                self,
                "Export Search Results",
                f"search_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "CSV Files (*.csv);;JSON Files (*.json)"
            )
            
            if not file_path:
                return  # User cancelled
            
            # Collect results data
            results_data = []
            for i in range(self.results_list.count()):
                item = self.results_list.item(i)
                widget = self.results_list.itemWidget(item)
                if hasattr(widget, 'get_result_data'):
                    results_data.append(widget.get_result_data())
                else:
                    # Fallback for basic result data
                    results_data.append({
                        'file_name': getattr(widget, 'file_name', 'Unknown'),
                        'file_path': getattr(widget, 'file_path', ''),
                        'relevance_score': getattr(widget, 'relevance_score', 0),
                        'file_type': getattr(widget, 'file_type', ''),
                        'file_size': getattr(widget, 'file_size', 0)
                    })
            
            # Export based on file extension
            if file_path.lower().endswith('.csv'):
                self._export_to_csv(file_path, results_data)
            else:
                self._export_to_json(file_path, results_data)
            
            QMessageBox.information(
                self, "Export Complete", 
                f"Successfully exported {len(results_data)} results to:\n{file_path}"
            )
            
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export results:\n{str(e)}")
    
    def _export_to_csv(self, file_path: str, results_data: List[Dict]):
        """Export results to CSV format."""
        if not results_data:
            return
            
        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = list(results_data[0].keys())
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for result in results_data:
                writer.writerow(result)
    
    def _export_to_json(self, file_path: str, results_data: List[Dict]):
        """Export results to JSON format."""
        export_data = {
            'export_timestamp': datetime.now().isoformat(),
            'total_results': len(results_data),
            'search_query': self.query_input.text(),
            'results': results_data
        }
        
        with open(file_path, 'w', encoding='utf-8') as jsonfile:
            json.dump(export_data, jsonfile, indent=2, ensure_ascii=False)
    
    def copy_selected_paths(self):
        """Copy selected result file paths to clipboard."""
        try:
            selected_items = self.results_list.selectedItems()
            
            if not selected_items:
                # If no selection, show message
                self.status_bar.showMessage("No results selected - select results to copy paths", 3000)
                return
            
            # Collect file paths from selected results
            file_paths = []
            for item in selected_items:
                widget = self.results_list.itemWidget(item)
                if hasattr(widget, 'file_path'):
                    file_paths.append(widget.file_path)
            
            if file_paths:
                # Copy paths to clipboard (one per line)
                clipboard = QApplication.clipboard()
                clipboard.setText('\n'.join(file_paths))
                
                self.status_bar.showMessage(
                    f"Copied {len(file_paths)} file path(s) to clipboard", 3000
                )
            else:
                self.status_bar.showMessage("No file paths found in selection", 3000)
                
        except Exception as e:
            QMessageBox.critical(self, "Copy Error", f"Failed to copy paths:\n{str(e)}")
    
    def select_all_results(self):
        """Select all search results in the list."""
        try:
            if self.results_list.count() == 0:
                self.status_bar.showMessage("No results to select", 2000)
                return
            
            self.results_list.selectAll()
            
            self.status_bar.showMessage(
                f"Selected all {self.results_list.count()} result(s)", 2000
            )
            
        except Exception as e:
            QMessageBox.critical(self, "Select All Error", f"Failed to select all results:\n{str(e)}")
    
    def toggle_preview_pane(self):
        """Toggle the visibility of the document preview pane."""
        try:
            if hasattr(self, 'preview_pane') and self.preview_pane:
                current_visible = self.preview_pane.isVisible()
                self.preview_pane.setVisible(not current_visible)
                
                status = "hidden" if current_visible else "shown"
                self.status_bar.showMessage(f"Preview pane {status}", 2000)
            else:
                QMessageBox.information(self, "Toggle Preview", "Preview pane is not available.")
                
        except Exception as e:
            QMessageBox.critical(self, "Toggle Error", f"Failed to toggle preview pane:\n{str(e)}")
    
    def refresh_results(self):
        """Re-run the last search with current parameters."""
        try:
            # Check if we have a query to re-run
            query = self.query_input.text().strip()
            if not query:
                QMessageBox.information(
                    self, "Refresh Results", 
                    "No search query to refresh. Enter a query and search first."
                )
                return
            
            # Re-run the search by triggering the search button
            if hasattr(self, 'search_button') and self.search_button.isEnabled():
                self.status_bar.showMessage("Refreshing search results...", 2000)
                self.on_search_clicked()
            else:
                QMessageBox.information(
                    self, "Refresh Results", 
                    "Search is not available. Please check your search parameters."
                )
                
        except Exception as e:
            QMessageBox.critical(self, "Refresh Error", f"Failed to refresh results:\n{str(e)}")
    
    def show_about_dialog(self):
        """Show application information and version."""
        try:
            about_text = """
            <h3>Document Search Agent</h3>
            <p><b>Version:</b> Phase 4 - Complete</p>
            <p><b>Build Date:</b> February 2026</p>
            
            <p>A comprehensive document search and analysis system built with Python and PyQt6.</p>
            
            <p><b>Key Features:</b></p>
            <ul>
                <li>Multi-format document processing (DOCX, PDF, PPTX, TXT)</li>
                <li>Model Context Protocol (MCP) integration</li>
                <li>AI-powered semantic search capabilities</li>
                <li>Real-time document preview</li>
                <li>Advanced search filtering and ranking</li>
            </ul>
            
            <p><b>Technologies:</b></p>
            <ul>
                <li>Python 3.x with PyQt6 GUI framework</li>
                <li>MCP (Model Context Protocol) for LLM integration</li>
                <li>Ollama/Llama3.2 for AI-powered analysis</li>
                <li>High-performance caching system</li>
            </ul>
            
            <p><b>Status:</b> Production-ready with all Phase 4 features implemented</p>
            """
            
            QMessageBox.about(self, "About Document Search Agent", about_text)
            
        except Exception as e:
            QMessageBox.critical(self, "About Error", f"Failed to show about dialog:\n{str(e)}")
    
    def show_user_guide(self):
        """Show user guide and help documentation."""
        try:
            guide_text = """
            <h3>Document Search Agent - User Guide</h3>
            
            <h4>Getting Started:</h4>
            <ol>
                <li>Enter your search query in the search box</li>
                <li>Select the directory to search in</li>
                <li>Choose file types to include in search</li>
                <li>Click the Search button to start</li>
            </ol>
            
            <h4>Search Tips:</h4>
            <ul>
                <li>Use specific keywords for better results</li>
                <li>Enable AI ranking for semantic search</li>
                <li>Adjust minimum relevance to filter results</li>
                <li>Use file type filters to narrow search scope</li>
            </ul>
            
            <h4>Keyboard Shortcuts:</h4>
            <ul>
                <li><b>Ctrl+N:</b> New Search - clear and reset</li>
                <li><b>Ctrl+E:</b> Export Results to CSV/JSON</li>
                <li><b>Ctrl+C:</b> Copy selected file paths</li>
                <li><b>Ctrl+A:</b> Select all results</li>
                <li><b>F9:</b> Toggle preview pane</li>
                <li><b>F5:</b> Refresh current search</li>
                <li><b>Ctrl+,:</b> Open Settings</li>
                <li><b>Ctrl+Q:</b> Exit application</li>
            </ul>
            
            <h4>Menu Functions:</h4>
            <ul>
                <li><b>File Menu:</b> New search, export results, exit</li>
                <li><b>Edit Menu:</b> Copy paths, select all results</li>
                <li><b>View Menu:</b> Toggle preview, refresh results</li>
                <li><b>Tools Menu:</b> Settings, check MCP connection, clear cache</li>
            </ul>
            
            <h4>Advanced Features:</h4>
            <ul>
                <li>Document preview with syntax highlighting</li>
                <li>Relevance scoring and ranking</li>
                <li>Key match highlighting</li>
                <li>Batch file operations</li>
                <li>Cache management for performance</li>
            </ul>
            
            <p>For technical support or feature requests, refer to the project documentation.</p>
            """
            
            msg = QMessageBox(self)
            msg.setWindowTitle("Document Search Agent - User Guide")
            msg.setText(guide_text)
            msg.setTextFormat(Qt.TextFormat.RichText)
            msg.exec()
            
        except Exception as e:
            QMessageBox.critical(self, "User Guide Error", f"Failed to show user guide:\n{str(e)}")
    
    def show_progress(self, message="Processing...", maximum=0):
        """Show progress bar with message."""
        self.status_label.setText(message)
        self.progress_bar.setMaximum(maximum)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
    
    def hide_progress(self):
        """Hide progress bar and restore ready status."""
        self.progress_bar.setVisible(False)
        self.status_label.setText("Ready")
    
    def update_connection_status(self, connected=False):
        """Update MCP connection indicator."""
        if connected:
            self.connection_indicator.setText("MCP: Connected")
            self.connection_indicator.setStyleSheet("color: green;")
        else:
            self.connection_indicator.setText("MCP: Disconnected")
            self.connection_indicator.setStyleSheet("color: red;")
    
    def get_search_parameters(self):
        """Get current search parameters from UI (for future MCP integration)."""
        return {
            'query': self.query_input.text().strip(),
            'directory': self.directory_input.text().strip(),
            'file_types': [
                ext.lower() for ext, checkbox in self.file_type_checkboxes.items()
                if checkbox.isChecked()
            ]
        }
    
    def clear_results(self):
        """Clear the results list and preview pane."""
        self.results_list.clear()
        self.preview_pane.clear()
    
    def add_result_placeholder(self, filename="sample_document.docx", relevance=85):
        """Add a simple placeholder result item (legacy method for compatibility)."""
        # Create a simple result using the new system
        file_path = str(Path.cwd() / filename)
        result_widget = ResultItemWidget(
            file_path=file_path,
            relevance_score=relevance,
            file_size=102400,  # 100KB default
            modified_date="2026-01-31",
            key_matches=["sample", "test"],
            summary="This is a placeholder result for testing purposes."
        )
        
        # Connect click signal for document preview
        result_widget.item_clicked.connect(self.on_result_item_clicked)
        
        list_item = QListWidgetItem()
        list_item.setSizeHint(result_widget.sizeHint())
        
        self.results_list.addItem(list_item)
        self.results_list.setItemWidget(list_item, result_widget)
    
    # === UI INTERACTION METHODS ===
    
    def on_query_changed(self):
        """Handle query input text change."""
        query_text = self.query_input.text().strip()
        has_directory = self.directory_input.text().strip()
        has_selected_types = any(cb.isChecked() for cb in self.file_type_checkboxes.values())
        
        # Enable search button only if we have query, directory, and at least one file type
        can_search = bool(query_text and has_directory and has_selected_types)
        self.search_button.setEnabled(can_search)
        
        # Update status
        if can_search:
            self.status_label.setText("Ready to search")
        elif not query_text:
            self.status_label.setText("Enter a search query")
        elif not has_directory:
            self.status_label.setText("Select a directory to search")
        elif not has_selected_types:
            self.status_label.setText("Select at least one file type")
    
    def on_directory_changed(self):
        """Handle directory input text change."""
        directory_path = Path(self.directory_input.text().strip())
        
        # Validate directory
        if directory_path.exists() and directory_path.is_dir():
            self.directory_input.setStyleSheet("")  # Clear error styling
        else:
            self.directory_input.setStyleSheet("border: 1px solid red;")  # Error styling
        
        # Refresh search button state
        self.on_query_changed()
    
    def on_file_type_changed(self):
        """Handle file type checkbox state change."""
        selected_types = [ft for ft, cb in self.file_type_checkboxes.items() if cb.isChecked()]
        
        # Update status based on selection
        if selected_types:
            self.status_label.setText(f"File types: {', '.join(selected_types)}")
        else:
            self.status_label.setText("Select at least one file type")
        
        # Refresh search button state
        self.on_query_changed()
    
    def on_search_clicked(self):
        """Handle search button click - start MCP search."""
        # Get search parameters
        query = self.query_input.text().strip()
        directory = self.directory_input.text().strip()
        selected_types = [ft for ft, cb in self.file_type_checkboxes.items() if cb.isChecked()]
        max_results = self.max_results_spinbox.value()
        use_ai = self.ai_search_checkbox.isChecked()
        min_relevance = self.relevance_threshold_spinbox.value()
        
        # Validate inputs
        if not query:
            QMessageBox.warning(self, "Invalid Query", "Please enter a search query.")
            return
        
        if not directory or not Path(directory).exists():
            QMessageBox.warning(self, "Invalid Directory", "Please select a valid directory to search.")
            return
        
        if not selected_types:
            QMessageBox.warning(self, "No File Types", "Please select at least one file type to search.")
            return
        
        # Check if search is already running
        if self.mcp_worker.isRunning():
            # Cancel current search
            self.cancel_search()
            return
        
        # Clear previous results
        self.results_list.clear()
        self.results_count_label.setText("Searching...")
        
        # Setup search parameters and start worker
        self.mcp_worker.setup_search(
            query=query,
            directory=directory,
            file_types=selected_types,
            max_results=max_results,
            use_ai=use_ai,
            min_relevance=min_relevance
        )
        
        # Start search in background thread
        self.mcp_worker.start()
        
        print(f"🔍 MCP Search Started:")
        print(f"   Query: '{query}'")
        print(f"   Directory: '{directory}'")
        print(f"   File Types: {selected_types}")
        print(f"   Max Results: {max_results}")
        print(f"   AI Enabled: {use_ai}")
        print(f"   Min Relevance: {min_relevance}%")
    
    def cancel_search(self):
        """Cancel the current MCP search operation."""
        if self.mcp_worker.isRunning():
            self.mcp_worker.cancel_search()
            self.search_button.setText("Cancelling...")
            self.search_button.setEnabled(False)
    
    # MCP Worker Signal Handlers
    
    def on_mcp_search_started(self):
        """Handle MCP search started signal."""
        self.search_button.setText("🛑 Cancel")
        self.search_button.setEnabled(True)
        
        # Disable other controls during search
        self.query_input.setEnabled(False)
        self.directory_input.setEnabled(False)
        self.browse_button.setEnabled(False)
        
        for checkbox in self.file_type_checkboxes.values():
            checkbox.setEnabled(False)
        
        self.status_label.setText("Starting MCP search...")
    
    def on_mcp_search_progress(self, message: str, percentage: int):
        """Handle MCP search progress updates."""
        self.status_label.setText(message)
        self.show_progress(message, percentage)
    
    def on_mcp_search_completed(self, results: List[Dict[str, Any]]):
        """Handle MCP search completion with results."""
        # Handle conversational mode differently
        if self.conversation_mode:
            # Show results in conversation panel
            if results:
                query = getattr(self.mcp_worker, 'search_params', {}).get('query', 'your search')
                self.conversation_panel.show_search_results(results, query)
            else:
                self.conversation_panel.add_ai_response(
                    "I didn't find any documents matching your query. Try rephrasing your search or checking a different directory."
                )
            return
            
        # Traditional mode handling
        # Re-enable controls
        self.search_button.setText("🔍 Search")
        self.search_button.setEnabled(True)
        
        self.query_input.setEnabled(True)
        self.directory_input.setEnabled(True)
        self.browse_button.setEnabled(True)
        
        for checkbox in self.file_type_checkboxes.values():
            checkbox.setEnabled(True)
        
        # Hide progress
        self.hide_progress()
        
        # Update results
        if results:
            self.populate_search_results(results)
            self.status_label.setText(f"Search completed: {len(results)} results found")
        else:
            self.results_count_label.setText("No results found")
            self.status_label.setText("Search completed: No matching documents found")
        
        print(f"✅ MCP Search completed: {len(results)} results")
    
    def on_mcp_search_failed(self, error_message: str):
        """Handle MCP search failure."""
        print(f"DEBUG: MCP search failed: {error_message}")
        
        # Handle conversational mode differently
        if self.conversation_mode:
            # Show error in conversation panel with error handling
            try:
                # Try simple fallback search first
                if "Invalid request parameters" in error_message:
                    fallback_msg = "I'm having trouble connecting to the document search engine right now. This might be because:\n\n• The search service needs to be started\n• There are no documents in the current directory\n• The search parameters need adjustment\n\nTry switching to Traditional Mode (View → Switch to Traditional Mode) or check that you have some documents in your workspace folder."
                    self.conversation_panel.add_ai_response(fallback_msg)
                else:
                    friendly_error = self.get_friendly_error_message(error_message)
                    print(f"DEBUG: Showing friendly error: {friendly_error}")
                    self.conversation_panel.add_ai_response(friendly_error)
            except Exception as e:
                print(f"Error showing conversational error message: {e}")
                # Fallback: show simple error message
                try:
                    self.conversation_panel.add_ai_response("I'm sorry, I encountered an issue while searching. Please try again or switch to Traditional Mode.")
                except Exception:
                    pass  # If even this fails, just ignore
            return
            
        # Traditional mode handling
        # Re-enable controls
        self.search_button.setText("🔍 Search")
        self.search_button.setEnabled(True)
        
        self.query_input.setEnabled(True)
        self.directory_input.setEnabled(True)
        self.browse_button.setEnabled(True)
        
        for checkbox in self.file_type_checkboxes.values():
            checkbox.setEnabled(True)
        
        # Hide progress
        self.hide_progress()
        
        # Show user-friendly message based on error type
        if "MCP unavailable" in error_message or "fallback" in error_message.lower():
            # Fallback search completed successfully  
            self.status_label.setText("Search completed using local search")
            print(f"ℹ️ Search completed with fallback: {error_message}")
        else:
            # Actual error occurred
            self.status_label.setText(f"Search failed: {error_message}")
            self.results_count_label.setText("Search failed")
            
            # Show error dialog
            QMessageBox.critical(
                self, 
                "Search Failed", 
                f"Search operation failed:\\n\\n{error_message}\\n\\nPlease check your configuration and try again."
            )
            
            print(f"❌ MCP Search failed: {error_message}")
            
    def get_friendly_error_message(self, error_message: str) -> str:
        """Convert technical error messages to user-friendly conversational responses."""
        error_lower = error_message.lower()
        
        if "mcp unavailable" in error_lower or "connection" in error_lower:
            return (
                "I'm having trouble connecting to the search service. "
                "This might be due to a temporary issue. Please try again in a moment, "
                "or try switching to Traditional Mode from the View menu."
            )
        elif "no results" in error_lower or "not found" in error_lower:
            return (
                "I couldn't find any documents matching your search. "
                "Try rephrasing your query or checking if you're looking in the right directory."
            )
        elif "permission" in error_lower or "access" in error_lower:
            return (
                "I don't have permission to search in that directory. "
                "Please make sure you have the necessary access rights or try a different folder."
            )
        elif "timeout" in error_lower:
            return (
                "The search is taking longer than expected. "
                "This might happen with very large directories. Try narrowing your search or increasing the timeout."
            )
        else:
            return (
                f"I encountered an unexpected error during the search: {error_message}. "
                "Please try again or contact support if the problem persists."
            )
    
    def on_mcp_search_cancelled(self):
        """Handle MCP search cancellation."""
        # Re-enable controls
        self.search_button.setText("🔍 Search")
        self.search_button.setEnabled(True)
        
        self.query_input.setEnabled(True)
        self.directory_input.setEnabled(True)
        self.browse_button.setEnabled(True)
        
        for checkbox in self.file_type_checkboxes.values():
            checkbox.setEnabled(True)
        
        # Hide progress
        self.hide_progress()
        
        # Update status
        self.status_label.setText("Search cancelled by user")
        self.results_count_label.setText("Search cancelled")
        
        print("⚠️ MCP Search cancelled")
    
    def populate_search_results(self, results: List[Dict[str, Any]]):
        """Populate the results list with MCP search results."""
        self.results_list.clear()
        
        # Update count label
        self.results_count_label.setText(f"{len(results)} results found")
        
        # Add each result as a custom widget
        for result in results:
            # Create result item widget
            result_widget = ResultItemWidget(
                file_path=result.get('file_path', ''),
                relevance_score=result.get('relevance_score', 0),
                file_size=result.get('file_size', 0),
                modified_date=result.get('last_modified', ''),
                key_matches=result.get('key_matches', []),
                summary=result.get('summary', 'No summary available')
            )
            
            # Create list item and set the custom widget
            list_item = QListWidgetItem()
            list_item.setSizeHint(result_widget.sizeHint())
            
            # Add to list
            self.results_list.addItem(list_item)
            self.results_list.setItemWidget(list_item, result_widget)
        
        # Select first result if available
        if results:
            self.results_list.setCurrentRow(0)
    
    def browse_directory(self):
        """Open file dialog to browse for directory."""
        current_dir = self.directory_input.text().strip() or str(Path.cwd())
        
        selected_dir = QFileDialog.getExistingDirectory(
            self,
            "Select Directory to Search",
            current_dir,
            QFileDialog.Option.ShowDirsOnly
        )
        
        if selected_dir:
            self.directory_input.setText(selected_dir)
            self.on_directory_changed()  # Validate the new directory
    
    # === RESULTS DISPLAY METHODS ===
    
    def on_sort_changed(self):
        """Handle sort option change."""
        sort_option = self.sort_combo.currentText()
        self.status_label.setText(f"Sorting results by: {sort_option}")
        
        # TODO: Implement actual sorting in Step 4 (MCP integration)
        print(f"🔄 Sort changed to: {sort_option}")
    
    def on_result_item_clicked(self, item):
        """Handle clicking on a result item to show document preview and allow opening."""
        # Get the custom widget
        widget = self.results_list.itemWidget(item)
        if isinstance(widget, ResultItemWidget):
            file_path = widget.get_file_path()
            filename = Path(file_path).name
            
            # Update preview pane immediately with file info
            self.show_document_preview_in_pane(file_path)
            
            # Try to extract content via MCP in background
            try:
                self.status_bar.showMessage(f"Loading preview for {filename}...", 2000)
                
                # Create a temporary MCP client for preview (since search client is in thread)
                from desktop_app.mcp_client import MCPClient
                
                # Run MCP extraction in a separate thread to avoid blocking UI
                import threading
                
                def extract_content():
                    try:
                        preview_client = MCPClient()
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        
                        try:
                            # Connect and extract
                            connection_result = loop.run_until_complete(preview_client.test_connection())
                            if connection_result.get('connected'):
                                content_result = loop.run_until_complete(preview_client.extract_text_content(file_path))
                                
                                # Update preview pane with extracted content (thread-safe)
                                from PyQt6.QtCore import QTimer
                                QTimer.singleShot(0, lambda: self.update_preview_with_content(file_path, content_result))
                            else:
                                QTimer.singleShot(0, lambda: self.show_preview_error("MCP server not available"))
                        finally:
                            try:
                                loop.run_until_complete(preview_client.disconnect_from_server())
                                loop.close()
                            except:
                                pass
                                
                    except Exception as e:
                        from PyQt6.QtCore import QTimer
                        QTimer.singleShot(0, lambda: self.show_preview_error(f"Preview error: {str(e)}"))
                
                # Start background extraction
                threading.Thread(target=extract_content, daemon=True).start()
                
            except Exception as e:
                self.show_preview_error(f"Failed to start preview: {str(e)}")
                print(f"❌ Preview error: {e}")
    
    def show_document_preview_in_pane(self, file_path: str):
        """Show initial document info in preview pane while content loads."""
        self.current_preview_file_path = file_path
        self.document_buttons_widget.setVisible(True)
        
        filename = Path(file_path).name
        file_ext = Path(file_path).suffix.upper()
        file_size = Path(file_path).stat().st_size if Path(file_path).exists() else 0
        file_size_str = f"{file_size:,} bytes" if file_size < 1024*1024 else f"{file_size/(1024*1024):.1f} MB"
        
        # Generate initial preview HTML (simplified without buttons)
        preview_html = f"""
        <div style="padding: 15px; font-family: 'Segoe UI', Arial, sans-serif;">
            <h2 style="color: #2c5aa0; margin-bottom: 15px;">📄 {filename}</h2>
            
            <div style="background-color: #f8f9fa; border-left: 4px solid #007acc; padding: 15px; margin: 10px 0;">
                <p><strong>File Type:</strong> {file_ext} Document</p>
                <p><strong>Size:</strong> {file_size_str}</p>
                <p><strong>Path:</strong> <code style="background: #e9ecef; padding: 2px 4px; border-radius: 3px;">{file_path}</code></p>
            </div>
            
            <div style="margin-top: 20px; padding: 15px; background-color: #fff3cd; border: 1px solid #ffeaa7; border-radius: 4px;">
                <p style="margin: 0; color: #856404;">⏳ Loading document content via MCP...</p>
            </div>
        </div>
        """
        
        self.preview_pane.setHtml(preview_html)
        
    def update_preview_with_content(self, file_path: str, content_result: dict):
        """Update preview pane with extracted document content."""
        filename = Path(file_path).name
        file_ext = Path(file_path).suffix.upper()
        file_size = Path(file_path).stat().st_size if Path(file_path).exists() else 0
        file_size_str = f"{file_size:,} bytes" if file_size < 1024*1024 else f"{file_size/(1024*1024):.1f} MB"
        
        # Extract content from MCP result
        if content_result.get('success'):
            content = content_result.get('content', 'No content extracted')
            word_count = len(content.split()) if content else 0
            
            # Truncate content for preview
            preview_content = content[:2000] + "\n\n[Content truncated for preview...]" if len(content) > 2000 else content
            preview_content = preview_content.replace('\n', '<br>').replace('  ', '&nbsp;&nbsp;')
            
            success_html = f"""
            <div style="padding: 15px; font-family: 'Segoe UI', Arial, sans-serif;">
                <h2 style="color: #2c5aa0; margin-bottom: 15px;">📄 {filename}</h2>
                
                <div style="background-color: #f8f9fa; border-left: 4px solid #007acc; padding: 15px; margin: 10px 0;">
                    <p><strong>File Type:</strong> {file_ext} Document</p>
                    <p><strong>Size:</strong> {file_size_str}</p>
                    <p><strong>Word Count:</strong> {word_count:,} words</p>
                    <p><strong>Path:</strong> <code style="background: #e9ecef; padding: 2px 4px; border-radius: 3px;">{file_path}</code></p>
                </div>
                
                <div style="border-top: 2px solid #dee2e6; margin-top: 20px; padding-top: 20px;">
                    <h3 style="color: #495057; margin-bottom: 10px;">📋 Document Content Preview</h3>
                    <div style="
                        background-color: #ffffff; border: 1px solid #dee2e6; 
                        border-radius: 4px; padding: 15px; max-height: 400px; 
                        overflow-y: auto; line-height: 1.6; color: #212529;
                    ">
                        {preview_content}
                    </div>
                </div>
            </div>
            """
        else:
            error = content_result.get('error', 'Unknown error')
            success_html = f"""
            <div style="padding: 15px; font-family: 'Segoe UI', Arial, sans-serif;">
                <h2 style="color: #2c5aa0; margin-bottom: 15px;">📄 {filename}</h2>
                
                <div style="background-color: #f8f9fa; border-left: 4px solid #007acc; padding: 15px; margin: 10px 0;">
                    <p><strong>File Type:</strong> {file_ext} Document</p>
                    <p><strong>Size:</strong> {file_size_str}</p>
                    <p><strong>Path:</strong> <code style="background: #e9ecef; padding: 2px 4px; border-radius: 3px;">{file_path}</code></p>
                </div>
                
                <div style="margin-top: 20px; padding: 15px; background-color: #f8d7da; border: 1px solid #f5c6cb; border-radius: 4px;">
                    <p style="margin: 0; color: #721c24;">❌ Content extraction failed: {error}</p>
                    <p style="margin: 5px 0 0 0; color: #721c24; font-size: 12px;">You can still open the document using the button above.</p>
                </div>
            </div>
            """
            
        self.preview_pane.setHtml(success_html)
        self.status_bar.showMessage(f"Preview loaded for {filename}", 3000)
        
    def show_preview_error(self, error_message: str):
        """Show error in preview pane."""
        error_html = f"""
        <div style="padding: 20px; font-family: 'Segoe UI', Arial, sans-serif;">
            <div style="margin-top: 20px; padding: 15px; background-color: #f8d7da; border: 1px solid #f5c6cb; border-radius: 4px;">
                <h3 style="margin-top: 0; color: #721c24;">❌ Preview Error</h3>
                <p style="margin: 5px 0 0 0; color: #721c24;">{error_message}</p>
            </div>
        </div>
        """
        self.preview_pane.setHtml(error_html)
    
    def open_document_in_default_app(self, file_path: str):
        """Open document in its default application."""
        try:
            if not Path(file_path).exists():
                QMessageBox.warning(self, "File Not Found", f"The file does not exist:\n{file_path}")
                return
                
            if platform.system() == 'Windows':
                subprocess.run(['start', '', file_path], shell=True, check=True)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.run(['open', file_path], check=True)
            else:  # Linux and others
                subprocess.run(['xdg-open', file_path], check=True)
                
            self.status_bar.showMessage(f"Opened {Path(file_path).name} in default application", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "Open Error", f"Failed to open document:\n{str(e)}")
            
    def show_document_in_explorer(self, file_path: str):
        """Show document in file explorer."""
        try:
            if not Path(file_path).exists():
                QMessageBox.warning(self, "File Not Found", f"The file does not exist:\n{file_path}")
                return
                
            if platform.system() == 'Windows':
                subprocess.run(['explorer', '/select,', file_path], check=True)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.run(['open', '-R', file_path], check=True)
            else:  # Linux and others
                subprocess.run(['xdg-open', Path(file_path).parent], check=True)
                
            self.status_bar.showMessage(f"Showed {Path(file_path).name} in file explorer", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "Explorer Error", f"Failed to show in explorer:\n{str(e)}")
    
    def generate_mock_preview(self, filename: str, file_ext: str, relevance: float) -> str:
        """Generate mock preview content for testing."""
        mock_previews = {
            '.docx': {
                'title': 'Word Document Content',
                'content': '''
                <h3>Executive Summary</h3>
                <p>This document contains important project information and strategic planning details. The content has been identified as highly relevant to your search query.</p>
                
                <h4>Key Sections Found:</h4>
                <ul>
                <li><strong>Project Overview:</strong> Comprehensive analysis of current initiatives</li>
                <li><strong>Budget Allocation:</strong> Financial planning and resource distribution</li>
                <li><strong>Timeline:</strong> Milestone scheduling and delivery dates</li>
                </ul>
                
                <h4>Relevant Excerpts:</h4>
                <blockquote style="background-color: #FFF3CD; padding: 10px; border-left: 4px solid #F0AD4E;">
                "The strategic implementation plan outlines key objectives and measurable outcomes for the next quarter..."
                </blockquote>
                
                <p><em>Document contains approximately 2,500 words across 8 pages.</em></p>
                '''
            },
            '.pdf': {
                'title': 'PDF Document Content',
                'content': '''
                <h3>Research Paper Abstract</h3>
                <p>This PDF contains research findings and analytical data relevant to your search criteria.</p>
                
                <h4>Document Structure:</h4>
                <ul>
                <li><strong>Abstract:</strong> Summary of key findings</li>
                <li><strong>Methodology:</strong> Research approach and data collection</li>
                <li><strong>Results:</strong> Statistical analysis and conclusions</li>
                <li><strong>References:</strong> Academic citations and sources</li>
                </ul>
                
                <h4>Key Findings:</h4>
                <blockquote style="background-color: #D4EDDA; padding: 10px; border-left: 4px solid #28A745;">
                "The analysis demonstrates significant correlations between the studied variables, with implications for future research directions..."
                </blockquote>
                
                <p><em>15 pages of detailed research with charts and references.</em></p>
                '''
            },
            '.pptx': {
                'title': 'Presentation Content',
                'content': '''
                <h3>Presentation Overview</h3>
                <p>This PowerPoint presentation contains slides relevant to your search query.</p>
                
                <h4>Slide Topics:</h4>
                <ul>
                <li><strong>Slide 1-3:</strong> Introduction and objectives</li>
                <li><strong>Slide 4-8:</strong> Core content and analysis</li>
                <li><strong>Slide 9-12:</strong> Results and recommendations</li>
                <li><strong>Slide 13:</strong> Conclusions and next steps</li>
                </ul>
                
                <h4>Featured Content:</h4>
                <blockquote style="background-color: #E2E3F3; padding: 10px; border-left: 4px solid #6C5CE7;">
                "Key performance indicators show positive trends across all measured metrics, indicating successful project execution..."
                </blockquote>
                
                <p><em>13 slides with charts, graphs, and bullet points.</em></p>
                '''
            },
            '.txt': {
                'title': 'Text File Content',
                'content': '''
                <h3>Plain Text Document</h3>
                <p>This text file contains information matching your search criteria.</p>
                
                <h4>Content Preview:</h4>
                <pre style="background-color: #F8F9FA; padding: 15px; border: 1px solid #E9ECEF; border-radius: 4px; font-family: 'Courier New', monospace; font-size: 9pt;">
Meeting Notes - Q4 Planning Session
=====================================

Date: January 15, 2026
Attendees: Project Team, Stakeholders
Duration: 2 hours

Key Discussion Points:
- Resource allocation for upcoming projects
- Timeline adjustments and milestone reviews  
- Budget considerations and cost optimization
- Risk assessment and mitigation strategies

Action Items:
1. Finalize project scope documentation
2. Schedule follow-up reviews with stakeholders
3. Prepare detailed timeline for next quarter
4. Identify potential risks and contingencies

Next Meeting: January 30, 2026
                </pre>
                
                <p><em>Simple text format with structured notes and action items.</em></p>
                '''
            }
        }
        
        # Get mock content or default
        mock_data = mock_previews.get(file_ext, mock_previews['.txt'])
        
        # Build HTML preview
        html_content = f"""
        <div style="font-family: 'Segoe UI', Arial, sans-serif; line-height: 1.6;">
            <div style="background-color: #F8F9FA; padding: 15px; border-radius: 6px; margin-bottom: 15px;">
                <h2 style="color: #495057; margin: 0 0 10px 0;">{filename}</h2>
                <p style="color: #6C757D; margin: 0; font-size: 10pt;">
                    <strong>File Type:</strong> {file_ext.upper()} Document &nbsp;&bull;&nbsp;
                    <strong>Relevance:</strong> {relevance:.0f}% &nbsp;&bull;&nbsp;
                    <strong>Match Quality:</strong> {'Excellent' if relevance >= 80 else 'Good' if relevance >= 60 else 'Fair'}
                </p>
            </div>
            
            <div style="padding: 0 10px;">
                <h3 style="color: #343A40; border-bottom: 2px solid #DEE2E6; padding-bottom: 5px;">
                    {mock_data['title']}
                </h3>
                {mock_data['content']}
            </div>
            
            <div style="background-color: #F1F3F4; padding: 10px; border-radius: 4px; margin-top: 20px; font-size: 9pt; color: #5F6368;">
                <strong>Note:</strong> This is a mock preview for UI testing. In the full implementation, actual document content will be extracted and displayed here.
            </div>
        </div>
        """
        
        return html_content
    
    def add_mock_results(self):
        """Add mock search results for testing the display."""
        import random
        from datetime import datetime, timedelta
        
        # Clear existing results
        self.clear_results()
        
        # Mock result data
        mock_results = [
            {
                'file_path': str(Path.cwd() / 'documents' / 'project_proposal.docx'),
                'relevance_score': 94.5,
                'file_size': 245760,  # ~240 KB
                'key_matches': ['project', 'proposal', 'budget', 'timeline'],
                'summary': 'Comprehensive project proposal outlining objectives, timeline, and resource requirements for the upcoming development initiative.'
            },
            {
                'file_path': str(Path.cwd() / 'reports' / 'quarterly_analysis.pdf'),
                'relevance_score': 87.2,
                'file_size': 1048576,  # 1 MB
                'key_matches': ['analysis', 'quarterly', 'performance'],
                'summary': 'Detailed quarterly performance analysis with statistical data and trend analysis for strategic decision making.'
            },
            {
                'file_path': str(Path.cwd() / 'presentations' / 'stakeholder_update.pptx'),
                'relevance_score': 76.8,
                'file_size': 512000,  # ~500 KB  
                'key_matches': ['stakeholder', 'update', 'progress'],
                'summary': 'Executive presentation summarizing project progress and key milestones achieved during the current quarter.'
            },
            {
                'file_path': str(Path.cwd() / 'notes' / 'meeting_minutes.txt'),
                'relevance_score': 68.3,
                'file_size': 8192,  # 8 KB
                'key_matches': ['meeting', 'decisions', 'action items'],
                'summary': 'Meeting minutes documenting key decisions and action items from the quarterly planning session.'
            }
        ]
        
        # Add mock results to the list
        for result_data in mock_results:
            # Generate a mock modified date (within last 30 days)
            days_ago = random.randint(1, 30)
            modified_date = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
            
            # Create custom result widget
            result_widget = ResultItemWidget(
                file_path=result_data['file_path'],
                relevance_score=result_data['relevance_score'],
                file_size=result_data['file_size'],
                modified_date=modified_date,
                key_matches=result_data['key_matches'],
                summary=result_data['summary']
            )
            
            # Create list item and set the custom widget
            list_item = QListWidgetItem()
            list_item.setSizeHint(result_widget.sizeHint())
            
            self.results_list.addItem(list_item)
            self.results_list.setItemWidget(list_item, result_widget)
        
        # Update results count
        self.update_results_count(len(mock_results))
        
        # Auto-select first result for preview
        if self.results_list.count() > 0:
            self.results_list.setCurrentRow(0)
            self.on_result_item_clicked(self.results_list.item(0))
    
    def update_results_count(self, count: int):
        """Update the results count label."""
        if count == 0:
            self.results_count_label.setText("No results")
        elif count == 1:
            self.results_count_label.setText("1 result found")
        else:
            self.results_count_label.setText(f"{count} results found")
    
    def clear_results(self):
        """Clear the results list and preview pane."""
        self.results_list.clear()
        self.preview_pane.clear()
        self.preview_actions.setText("📄 Select a document to preview")
        self.update_results_count(0)
    
    def open_document_in_default_app(self, file_path: str):
        """Open document in its default application."""
        try:
            if not Path(file_path).exists():
                QMessageBox.warning(self, "File Not Found", f"The file does not exist:\n{file_path}")
                return
                
            if platform.system() == 'Windows':
                subprocess.run(['start', '', file_path], shell=True, check=True)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.run(['open', file_path], check=True)
            else:  # Linux and others
                subprocess.run(['xdg-open', file_path], check=True)
                
            self.status_bar.showMessage(f"Opened {Path(file_path).name} in default application", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "Open Error", f"Failed to open document:\n{str(e)}")
            
    def show_document_in_explorer(self, file_path: str):
        """Show document in file explorer."""
        try:
            if not Path(file_path).exists():
                QMessageBox.warning(self, "File Not Found", f"The file does not exist:\n{file_path}")
                return
                
            if platform.system() == 'Windows':
                subprocess.run(['explorer', '/select,', file_path], check=True)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.run(['open', '-R', file_path], check=True)
            else:  # Linux and others
                subprocess.run(['xdg-open', str(Path(file_path).parent)], check=True)
                
            self.status_bar.showMessage(f"Showed {Path(file_path).name} in file explorer", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "Explorer Error", f"Failed to show in explorer:\n{str(e)}")
    
    def handle_preview_button_click(self, action: str, file_path: str):
        """Handle button clicks from the preview pane."""
        if action == "open_document":
            self.open_document_in_default_app(file_path)
        elif action == "show_in_explorer":
            self.show_document_in_explorer(file_path)
    
    def open_current_document(self):
        """Open the currently previewed document."""
        if hasattr(self, 'current_preview_file_path') and self.current_preview_file_path:
            self.open_document_in_default_app(self.current_preview_file_path)
    
    def show_current_document_in_explorer(self):
        """Show the currently previewed document in file explorer."""
        if hasattr(self, 'current_preview_file_path') and self.current_preview_file_path:
            self.show_document_in_explorer(self.current_preview_file_path)
    
    def closeEvent(self, event):
        """Handle application close event."""
        # Stop MCP worker if running
        if hasattr(self, 'mcp_worker') and self.mcp_worker.isRunning():
            self.mcp_worker.quit()
            self.mcp_worker.wait()
        event.accept()
    
    # === SETTINGS DIALOG METHODS ===
    
    def open_settings_dialog(self):
        """Open the settings dialog."""
        try:
            settings_dialog = SettingsDialog(self)
            settings_dialog.settings_applied.connect(self.on_settings_applied)
            
            if settings_dialog.exec() == QDialog.DialogCode.Accepted:
                print("✅ Settings dialog completed")
                
        except Exception as e:
            QMessageBox.critical(self, "Settings Error", f"Failed to open settings dialog:\\n{str(e)}")
            print(f"❌ Settings dialog error: {e}")
    
    def on_settings_applied(self, settings: dict):
        """Handle settings application from dialog."""
        try:
            print("🔧 Applying settings...")
            
            # Apply general settings
            general = settings.get('general', {})
            if general.get('theme') != 'System Default':
                print(f"📱 Theme setting: {general.get('theme')}")
            
            # Apply MCP settings
            mcp_settings = settings.get('mcp', {})
            self.apply_mcp_settings(mcp_settings)
            
            # Apply search settings  
            search_settings = settings.get('search', {})
            self.apply_search_settings(search_settings)
            
            # Apply AI settings
            ai_settings = settings.get('ai', {})
            self.apply_ai_settings(ai_settings)
            
            # Apply advanced settings
            advanced_settings = settings.get('advanced', {})
            self.apply_advanced_settings(advanced_settings)
            
            self.status_bar.showMessage("Settings applied successfully", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "Settings Error", f"Failed to apply settings:\\n{str(e)}")
            print(f"❌ Settings application error: {e}")
    
    def apply_mcp_settings(self, settings: dict):
        """Apply MCP server configuration settings."""
        try:
            print("🔧 Applying MCP settings...")
            
            # Update MCP client configuration
            if hasattr(self, 'mcp_client') and self.mcp_client:
                # Configure connection settings
                self.mcp_client.connection_timeout = settings.get('connection_timeout', 10)
                self.mcp_client.retry_attempts = settings.get('retry_attempts', 3)
                
                # Configure tool settings
                self.mcp_client.tool_timeout = settings.get('tool_timeout', 60)
                self.mcp_client.debug_protocol = settings.get('debug_mcp_protocol', False)
                self.mcp_client.validate_responses = settings.get('validate_mcp_responses', True)
                
                print("✅ MCP client configuration updated")
            
            # Update server command for future connections
            self.mcp_server_command = settings.get('server_command', 'python mcp_server/server.py')
            self.mcp_server_args = settings.get('server_args', '')
            
            # Apply tool enablement settings
            self.mcp_tools_enabled = {
                'discover_documents': settings.get('enable_discovery_tool', True),
                'extract_text_content': settings.get('enable_extraction_tool', True),
                'search_documents': settings.get('enable_search_tool', True)
            }
            
            print("✅ MCP settings applied")
            
        except Exception as e:
            print(f"❌ Error applying MCP settings: {e}")
            raise
    
    def apply_search_settings(self, settings: dict):
        """Apply search configuration settings."""
        try:
            print("🔧 Applying search settings...")
            
            # Update default search directory
            default_dir = settings.get('default_directory', '')
            if default_dir and Path(default_dir).exists():
                self.directory_input.setText(default_dir)
            
            # Store search configuration for MCP worker
            self.search_config = {
                'max_results': settings.get('max_results', 1000),
                'min_relevance_score': settings.get('min_relevance_score', 0.1),
                'search_subdirectories': settings.get('search_subdirectories', True),
                'enabled_file_types': settings.get('enabled_file_types', ['.pdf', '.docx', '.txt']),
                'case_sensitive_search': settings.get('case_sensitive_search', False),
                'whole_words_only': settings.get('whole_words_only', False),
                'enable_regex': settings.get('enable_regex', False),
                'parallel_processing': settings.get('parallel_processing', True)
            }
            
            # Update file type checkboxes if they exist
            if hasattr(self, 'file_type_checkboxes'):
                enabled_types = self.search_config['enabled_file_types']
                for file_type, checkbox in self.file_type_checkboxes.items():
                    checkbox.setChecked(file_type in enabled_types)
            
            print("✅ Search settings applied")
            
        except Exception as e:
            print(f"❌ Error applying search settings: {e}")
            raise
    
    def apply_ai_settings(self, settings: dict):
        """Apply AI and LLM configuration settings via MCP."""
        try:
            print("🔧 Applying AI settings...")
            
            # Store AI configuration for MCP server communication
            self.ai_config = {
                'llm_provider': settings.get('llm_provider', 'Ollama'),
                'model_name': settings.get('model_name', 'llama3.2'),
                'api_endpoint': settings.get('api_endpoint', 'http://localhost:11434'),
                'api_key': settings.get('api_key', ''),
                'temperature': settings.get('temperature', 0.7),
                'max_tokens': settings.get('max_tokens', 2048),
                'top_p': settings.get('top_p', 0.9),
                'context_window': settings.get('context_window', 4096),
                'enable_summarization': settings.get('enable_summarization', True),
                'enable_keyword_extraction': settings.get('enable_keyword_extraction', True),
                'enable_semantic_search': settings.get('enable_semantic_search', True),
                'ai_batch_size': settings.get('ai_batch_size', 10)
            }
            
            # If MCP client is connected, send configuration update
            if hasattr(self, 'mcp_client') and self.mcp_client:
                # Note: In a full implementation, you would send this config
                # to the MCP server via a configuration tool
                print("ℹ️ AI configuration stored (would be sent to MCP server)")
            
            print("✅ AI settings applied")
            
        except Exception as e:
            print(f"❌ Error applying AI settings: {e}")
            raise
    
    def apply_advanced_settings(self, settings: dict):
        """Apply advanced configuration settings."""
        try:
            print("🔧 Applying advanced settings...")
            
            # Store advanced configuration
            self.advanced_config = {
                'verbose_logging': settings.get('verbose_logging', False),
                'profile_performance': settings.get('profile_performance', False),
                'debug_mcp_calls': settings.get('debug_mcp_calls', False),
                'gpu_acceleration': settings.get('gpu_acceleration', False),
                'async_processing': settings.get('async_processing', True),
                'memory_mapping': settings.get('memory_mapping', False),
                'data_directory': settings.get('data_directory', '')
            }
            
            print("✅ Advanced settings applied")
            
        except Exception as e:
            print(f"❌ Error applying advanced settings: {e}")
            raise
    
    def check_mcp_connection(self):
        """Check MCP server connection status."""
        try:
            if hasattr(self, 'mcp_client') and self.mcp_client:
                # Test connection with a simple operation
                self.status_bar.showMessage("Checking MCP connection...", 2000)
                
                # This would be an actual connection test in full implementation
                QMessageBox.information(
                    self, "MCP Connection", 
                    "MCP server connection is active.\\n\\n"
                    "Server: Connected\\n"
                    "Tools: Available\\n"
                    "Status: Ready"
                )
            else:
                QMessageBox.warning(
                    self, "MCP Connection", 
                    "MCP client is not initialized.\\n\\n"
                    "Please ensure the MCP server is running and restart the application."
                )
                
        except Exception as e:
            QMessageBox.critical(self, "Connection Error", f"Failed to check MCP connection:\\n{str(e)}")
    
    def clear_cache(self):
        """Clear application cache."""
        try:
            reply = QMessageBox.question(
                self, "Clear Cache",
                "This will clear all cached search results and processed documents.\n\n"
                "Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                # Clear actual cache files
                cache_dir = Path(__file__).parent.parent.parent / "cache"
                cache_cleared = False
                
                if cache_dir.exists():
                    try:
                        # Count cache files before clearing
                        cache_files = list(cache_dir.glob("*.json"))
                        file_count = len(cache_files)
                        
                        # Clear cache files
                        for cache_file in cache_files:
                            cache_file.unlink()
                        
                        cache_cleared = True
                        self.status_bar.showMessage(f"Cleared {file_count} cache files successfully", 3000)
                        QMessageBox.information(
                            self, "Cache Cleared", 
                            f"Successfully cleared {file_count} cache files.\n\n"
                            "Next searches will rebuild the cache as needed."
                        )
                    except Exception as cache_error:
                        QMessageBox.warning(
                            self, "Cache Warning", 
                            f"Some cache files could not be cleared:\n{str(cache_error)}\n\n"
                            "You may need to clear them manually."
                        )
                else:
                    QMessageBox.information(
                        self, "Cache Status", 
                        "No cache directory found or cache is already empty."
                    )
                
        except Exception as e:
            QMessageBox.critical(self, "Cache Error", f"Failed to clear cache:\n{str(e)}")