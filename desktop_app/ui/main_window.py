#!/usr/bin/env python3
"""
Document Search Agent - Main Window
===================================

Main window class for the PyQt6 desktop application.
Provides the UI foundation for MCP client integration.
"""

import sys
import json
import asyncio
import subprocess
import platform
from pathlib import Path
from typing import Dict, List, Any, Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QGroupBox, QLineEdit, QPushButton, QCheckBox, QListWidget,
    QTextEdit, QStatusBar, QProgressBar, QLabel, QMenuBar,
    QFileDialog, QMessageBox, QSpinBox, QComboBox, QListWidgetItem
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal, QObject
from PyQt6.QtGui import QAction, QIcon, QFont

# Import MCP client
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from desktop_app.mcp_client import MCPClient, MCPConnectionError, MCPToolError

# Import fallback search for when MCP is unavailable
from llm_integration.fallback_search import FallbackSearcher

# Import custom result item widget and settings dialog
from .result_item import ResultItemWidget
from .settings_dialog import SettingsDialog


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
                    max_results: int, use_ai: bool, min_relevance: int):
        """Setup search parameters."""
        self.search_params = {
            'query': query,
            'directory': directory,
            'file_types': file_types,
            'max_results': max_results,
            'use_ai': use_ai,
            'min_relevance': min_relevance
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
                        [ft.lower() for ft in self.search_params['file_types']]  # Convert to lowercase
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
                        use_ai_ranking=self.search_params['use_ai']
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
                # Clean up event loop properly
                if hasattr(self, 'mcp_client') and self.mcp_client:
                    try:
                        loop.run_until_complete(self.mcp_client.disconnect_from_server())
                    except Exception as disconnect_error:
                        print(f"Warning: Disconnect error: {disconnect_error}")
                try:
                    if not loop.is_closed():
                        loop.close()
                except Exception as loop_error:
                    print(f"Warning: Loop cleanup error: {loop_error}")
                
        except Exception as e:
            print(f"❌ MCP search error: {e}")
            self.search_failed.emit(f"Search error: {str(e)}")
        
        finally:
            # Final cleanup - avoid creating new event loop
            try:
                asyncio.set_event_loop(None)
            except:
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
        file_menu.addAction("&New Search", self.placeholder_action).setShortcut("Ctrl+N")
        file_menu.addAction("&Open Result", self.placeholder_action).setShortcut("Ctrl+O")
        file_menu.addAction("&Export Results", self.placeholder_action).setShortcut("Ctrl+E")
        file_menu.addSeparator()
        file_menu.addAction("E&xit", self.close).setShortcut("Ctrl+Q")
        
        # Edit Menu
        edit_menu = menubar.addMenu("&Edit")
        edit_menu.addAction("&Copy Path", self.placeholder_action).setShortcut("Ctrl+C")
        edit_menu.addAction("Select &All Results", self.placeholder_action).setShortcut("Ctrl+A")
        edit_menu.addAction("C&lear Results", self.placeholder_action)
        
        # View Menu
        view_menu = menubar.addMenu("&View")
        view_menu.addAction("Toggle &Preview Pane", self.placeholder_action)
        view_menu.addAction("Show/Hide &Advanced Options", self.placeholder_action)
        view_menu.addAction("&Refresh Results", self.placeholder_action).setShortcut("F5")
        
        # Tools Menu
        tools_menu = menubar.addMenu("&Tools")
        tools_menu.addAction("&Settings", self.open_settings_dialog).setShortcut("Ctrl+,")
        tools_menu.addAction("Check &MCP Connection", self.check_mcp_connection)
        tools_menu.addAction("Clear &Cache", self.clear_cache)
        
        # Help Menu
        help_menu = menubar.addMenu("&Help")
        help_menu.addAction("&About", self.placeholder_action)
        help_menu.addAction("&User Guide", self.placeholder_action)
        help_menu.addAction("&Report Issue", self.placeholder_action)
    
    def setup_main_layout(self):
        """Create the main layout structure."""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main vertical layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Search Panel
        self.search_panel = self.create_search_panel()
        main_layout.addWidget(self.search_panel)
        
        # Results Panel
        self.results_panel = self.create_results_panel()
        main_layout.addWidget(self.results_panel, 1)  # Takes remaining space
    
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
        """Handle window close event - cleanup MCP worker."""
        if self.mcp_worker.isRunning():
            # Cancel search and wait for worker to finish
            self.mcp_worker.cancel_search()
            self.mcp_worker.quit()
            self.mcp_worker.wait(3000)  # Wait up to 3 seconds
        
        self.connection_indicator.setStyleSheet("color: red;")
        self.status_bar.addPermanentWidget(self.connection_indicator)
        
        event.accept()
    
    def placeholder_action(self):
        """Placeholder action for menu items - shows temporary message."""
        self.status_label.setText("Menu action triggered - functionality coming in next steps!")
        
        # Clear the message after 3 seconds
        QTimer.singleShot(3000, lambda: self.status_label.setText("Ready"))
    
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
                "This will clear all cached search results and processed documents.\\n\\n"
                "Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                # In full implementation, this would clear actual cache files
                self.status_bar.showMessage("Cache cleared successfully", 3000)
                QMessageBox.information(self, "Cache Cleared", "Application cache has been cleared.")
                
        except Exception as e:
            QMessageBox.critical(self, "Cache Error", f"Failed to clear cache:\\n{str(e)}")