#!/usr/bin/env python3
"""
Conversational Interface Panel for Phase 5 Step 2
================================================

Chat-like interface that transforms document search into natural conversation.
Integrates with the query intent understanding system for intelligent responses.
"""

import asyncio
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import json

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QTextEdit, QPushButton,
    QFrame, QLabel, QProgressBar, QListWidget, QListWidgetItem, QSizePolicy,
    QApplication, QSpacerItem, QGroupBox, QTextBrowser, QFileDialog, QCheckBox,
    QDialog, QDialogButtonBox, QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt6.QtCore import (
    Qt, QTimer, QThread, pyqtSignal, QPropertyAnimation, QEasingCurve,
    QRect, QSize, QPoint
)
from PyQt6.QtGui import (
    QFont, QPixmap, QPainter, QPainterPath, QColor, QBrush, QPen,
    QFontMetrics, QPalette
)

from ..mcp_client import MCPClient
from llm_integration.context_manager import get_context_manager, ConversationContext
from llm_integration.query_enhancer import QueryEnhancer


class TypingIndicator(QWidget):
    """Animated typing indicator for AI responses."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(60, 30)
        self.dots = [0.3, 0.6, 0.9]  # Opacity levels for 3 dots
        self.current_dot = 0
        
        # Timer for animation
        self.timer = QTimer()
        self.timer.timeout.connect(self.animate_dots)
        
        # Animation properties
        self.is_typing = False
        
    def start_typing(self):
        """Start the typing animation."""
        self.is_typing = True
        self.timer.start(500)  # Update every 500ms
        self.show()
        
    def stop_typing(self):
        """Stop the typing animation."""
        self.is_typing = False
        self.timer.stop()
        self.hide()
        
    def animate_dots(self):
        """Animate the typing dots."""
        self.current_dot = (self.current_dot + 1) % 3
        self.update()
        
    def paintEvent(self, event):
        """Custom paint event for typing dots."""
        if not self.is_typing:
            return
            
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw three animated dots
        dot_size = 6
        spacing = 12
        start_x = 15
        y = 15
        
        for i in range(3):
            # Calculate opacity based on animation phase
            if i == self.current_dot:
                opacity = 1.0
            elif i == (self.current_dot - 1) % 3:
                opacity = 0.6
            else:
                opacity = 0.3
                
            color = QColor(100, 150, 200, int(opacity * 255))
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            
            x = start_x + i * spacing
            painter.drawEllipse(x, y, dot_size, dot_size)


class MessageBubble(QFrame):
    """Individual message bubble for chat interface."""
    
    def __init__(self, message: str, is_user: bool, parent=None):
        super().__init__(parent)
        self.message = message
        self.is_user = is_user
        self.init_ui()
        
    def init_ui(self):
        """Initialize the message bubble UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)
        
        # Message label with word wrapping
        self.message_label = QLabel(self.message)
        self.message_label.setWordWrap(True)
        self.message_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.message_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        
        # Set font - larger and more readable
        font = QFont()
        font.setFamily("Segoe UI")
        font.setPointSize(11)
        self.message_label.setFont(font)
        
        # Style the bubble based on sender
        if self.is_user:
            # User message - right aligned, blue background with improved styling
            self.setStyleSheet("""
                QFrame {
                    background-color: #0084FF;
                    border-radius: 16px;
                    color: white;
                    margin-left: 60px;
                    margin-right: 12px;
                    max-width: 320px;
                    padding: 2px;
                }
                QLabel {
                    background: transparent;
                    color: white;
                    padding: 8px 12px;
                    font-weight: 400;
                    line-height: 1.4;
                }
            """)
            layout.setAlignment(Qt.AlignmentFlag.AlignRight)
        else:
            # AI message - left aligned, light gray background
            self.setStyleSheet("""
                QFrame {
                    background-color: #F1F1F1;
                    border-radius: 18px;
                    color: #333333;
                    margin-left: 10px;
                    margin-right: 80px;
                    max-width: 400px;
                }
                QLabel {
                    background: transparent;
                    color: #333333;
                    padding: 4px;
                }
            """)
            layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
            
        layout.addWidget(self.message_label)
        
        # Timestamp
        timestamp = datetime.now().strftime("%H:%M")
        self.timestamp_label = QLabel(timestamp)
        self.timestamp_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.timestamp_label.setStyleSheet("""
            QLabel {
                color: #888888;
                font-size: 8px;
                background: transparent;
                margin-top: 2px;
            }
        """)
        layout.addWidget(self.timestamp_label)


class SearchResultsBubble(QFrame):
    """Special bubble for displaying search results in chat."""
    
    document_opened = pyqtSignal(str)  # file_path
    
    def __init__(self, results: List[Dict[str, Any]], query: str, parent=None):
        super().__init__(parent)
        self.results = results
        self.query = query
        self.init_ui()
        
    def init_ui(self):
        """Initialize the search results bubble UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 12, 15, 12)
        
        # Header
        header_label = QLabel(f"🔍 Found {len(self.results)} results for: \"{self.query}\"")
        header_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        header_label.setStyleSheet("color: #0084FF; margin-bottom: 8px;")
        layout.addWidget(header_label)
        
        # Results list
        for i, result in enumerate(self.results[:5]):  # Show top 5 results
            result_widget = self.create_result_item(result, i + 1)
            layout.addWidget(result_widget)
            
        if len(self.results) > 5:
            more_frame = QFrame()
            more_layout = QHBoxLayout(more_frame)
            more_layout.setContentsMargins(8, 5, 8, 5)
            
            more_label = QLabel(f"... and {len(self.results) - 5} more results")
            more_label.setStyleSheet("color: #888888; font-style: italic;")
            
            view_all_btn = QPushButton("View All")
            view_all_btn.setStyleSheet("""
                QPushButton {
                    background-color: #0084FF;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 4px 12px;
                    font-size: 9pt;
                    font-weight: 600;
                }
                QPushButton:hover {
                    background-color: #0066CC;
                }
            """)
            view_all_btn.clicked.connect(lambda: self.show_all_results())
            
            more_layout.addWidget(more_label)
            more_layout.addStretch()
            more_layout.addWidget(view_all_btn)
            
            layout.addWidget(more_frame)
            
        # Style the bubble
        self.setStyleSheet("""
            QFrame {
                background-color: #F8F9FA;
                border: 1px solid #E1E8ED;
                border-radius: 12px;
                margin-left: 10px;
                margin-right: 50px;
            }
        """)
        
    def show_all_results(self):
        """Show all search results in a popup dialog."""
        dialog = AllResultsDialog(self.results, self.query, self)
        dialog.document_opened.connect(self.document_opened.emit)
        dialog.exec()
        
    def create_result_item(self, result: Dict[str, Any], rank: int) -> QWidget:
        """Create a single result item widget."""
        item_frame = QFrame()
        item_layout = QVBoxLayout(item_frame)
        item_layout.setContentsMargins(8, 6, 8, 6)
        
        # Top line: rank, filename, relevance
        top_layout = QHBoxLayout()
        
        rank_label = QLabel(f"#{rank}")
        rank_label.setFixedWidth(25)
        rank_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rank_label.setStyleSheet("""
            QLabel {
                background-color: #0084FF;
                color: white;
                border-radius: 8px;
                font-weight: bold;
                font-size: 9px;
            }
        """)
        top_layout.addWidget(rank_label)
        
        filename = Path(result.get('file_path', '')).name
        filename_label = QLabel(filename)
        filename_label.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        filename_label.setStyleSheet("color: #1DA1F2;")
        top_layout.addWidget(filename_label)
        
        top_layout.addStretch()
        
        relevance = result.get('relevance_score', 0)
        relevance_label = QLabel(f"{relevance:.0f}%")
        relevance_label.setStyleSheet(f"""
            QLabel {{
                background-color: {'#28A745' if relevance > 80 else '#FFC107' if relevance > 60 else '#DC3545'};
                color: white;
                border-radius: 6px;
                padding: 2px 6px;
                font-size: 8px;
                font-weight: bold;
            }}
        """)
        top_layout.addWidget(relevance_label)
        
        item_layout.addLayout(top_layout)
        
        # Summary line
        summary = result.get('summary', 'No summary available')[:100]
        if len(result.get('summary', '')) > 100:
            summary += "..."
            
        summary_label = QLabel(summary)
        summary_label.setStyleSheet("color: #666666; font-size: 8px; margin-left: 30px;")
        summary_label.setWordWrap(True)
        item_layout.addWidget(summary_label)
        
        # Make clickable
        item_frame.mousePressEvent = lambda event, path=result.get('file_path', ''): self.document_opened.emit(path)
        item_frame.setCursor(Qt.CursorShape.PointingHandCursor)
        item_frame.setStyleSheet("""
            QFrame:hover {
                background-color: #E8F4FD;
                border-radius: 6px;
            }
        """)
        
        return item_frame


class ConversationPanel(QWidget):
    """Main conversational interface panel."""
    
    # Signals
    search_requested = pyqtSignal(str)  # query
    document_opened = pyqtSignal(str)   # file_path
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Initialize context memory system
        self.context_manager = get_context_manager()
        
        # Initialize query enhancer for Phase 5 Step 4
        self.query_enhancer = QueryEnhancer()
        
        self.message_history: List[Dict[str, Any]] = []
        self.search_directory = str(Path.cwd())  # Default search directory
        self.document_types = {
            'DOCX': True,  # Word documents
            'PDF': True,   # PDF files
            'PPTX': True,  # PowerPoint
            'TXT': True,   # Text files
            'MD': False,   # Markdown (off by default)
            'HTML': False  # HTML files (off by default)
        }
        self.mcp_client: Optional[MCPClient] = None
        self.init_ui()
        
    def init_ui(self):
        """Initialize the conversation panel UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Conversation history area
        self.init_conversation_area(layout)
        
        # Input area
        self.init_input_area(layout)
        
        # Typing indicator
        self.typing_indicator = TypingIndicator(self)
        self.typing_indicator.hide()
        
        # Welcome message
        self.show_welcome_message()
        
    def init_conversation_area(self, parent_layout):
        """Initialize the conversation scrollable area."""
        # Scroll area for messages
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #FFFFFF;
            }
            QScrollBar:vertical {
                background-color: #F1F1F1;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background-color: #C1C1C1;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #A8A8A8;
            }
        """)
        
        # Container widget for messages
        self.messages_widget = QWidget()
        self.messages_layout = QVBoxLayout(self.messages_widget)
        self.messages_layout.setContentsMargins(10, 10, 10, 10)
        self.messages_layout.setSpacing(12)
        self.messages_layout.addStretch()  # Keep messages at bottom initially
        
        self.scroll_area.setWidget(self.messages_widget)
        parent_layout.addWidget(self.scroll_area, 1)  # Take most space
        
    def init_input_area(self, parent_layout):
        """Initialize the input area at bottom."""
        
        # Directory selector area
        dir_frame = QFrame()
        dir_frame.setStyleSheet("""
            QFrame {
                background-color: #F8F9FA;
                border: 1px solid #DEE2E6;
                border-radius: 8px;
                margin: 5px 10px;
                padding: 8px;
            }
        """)
        dir_frame_layout = QVBoxLayout(dir_frame)
        dir_frame_layout.setContentsMargins(10, 5, 10, 5)
        
        # Directory selection row
        dir_layout = QHBoxLayout()
        dir_layout.setContentsMargins(0, 0, 0, 0)
        
        # Directory label and display
        dir_label = QLabel("🔍 Search in:")
        dir_label.setStyleSheet("color: #666666; font-size: 10pt; font-weight: bold;")
        
        self.directory_display = QLabel(self.search_directory)
        self.directory_display.setStyleSheet("""
            QLabel {
                background-color: white;
                border: 1px solid #CED4DA;
                border-radius: 4px;
                padding: 4px 8px;
                color: #495057;
                font-size: 9pt;
            }
        """)
        self.directory_display.setToolTip(self.search_directory)
        
        # Browse button
        self.browse_button = QPushButton("📁 Browse")
        self.browse_button.setStyleSheet("""
            QPushButton {
                background-color: #6C757D;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 9pt;
            }
            QPushButton:hover {
                background-color: #5A6268;
            }
        """)
        self.browse_button.clicked.connect(self.browse_directory)
        
        dir_layout.addWidget(dir_label)
        dir_layout.addWidget(self.directory_display, 1)
        dir_layout.addWidget(self.browse_button)
        
        # Add directory layout to frame
        dir_frame_layout.addLayout(dir_layout)
        
        # Include subdirectories checkbox
        subdir_layout = QHBoxLayout()
        subdir_layout.setContentsMargins(0, 5, 0, 0)
        
        self.include_subdirs_checkbox = QCheckBox("Include sub-directories")
        self.include_subdirs_checkbox.setChecked(False)  # Default: only current directory
        self.include_subdirs_checkbox.setStyleSheet("""
            QCheckBox {
                color: #666666;
                font-size: 10pt;
                font-weight: 500;
                spacing: 6px;
                padding: 2px 4px;
            }
            QCheckBox::indicator {
                width: 14px;
                height: 14px;
                border-radius: 2px;
                border: 2px solid #CED4DA;
                background-color: white;
            }
            QCheckBox::indicator:checked {
                background-color: #0084FF;
                border: 2px solid #0084FF;
            }
            QCheckBox::indicator:hover {
                border-color: #0084FF;
            }
        """)
        
        subdir_layout.addWidget(self.include_subdirs_checkbox)
        subdir_layout.addStretch()
        
        # Add subdirectory layout to frame
        dir_frame_layout.addLayout(subdir_layout)
        
        parent_layout.addWidget(dir_frame)
        
        # File types selection - in separate frame below browse button
        types_frame = QFrame()
        types_frame.setStyleSheet("""
            QFrame {
                background-color: #F8F9FA;
                border: 1px solid #DEE2E6;
                border-radius: 8px;
                margin: 0px 10px 5px 10px;
                padding: 8px;
            }
        """)
        types_frame_layout = QVBoxLayout(types_frame)
        types_frame_layout.setContentsMargins(10, 5, 10, 5)
        
        # Document type selection label
        types_label = QLabel("📄 File types:")
        types_label.setStyleSheet("color: #666666; font-size: 10pt; font-weight: bold;")
        types_frame_layout.addWidget(types_label)
        
        # Checkboxes for document types in horizontal layout
        types_container = QWidget()
        types_layout = QHBoxLayout(types_container)
        types_layout.setContentsMargins(0, 5, 0, 5)
        types_layout.setSpacing(25)  # Generous spacing for readability
        self.type_checkboxes = {}
        
        for doc_type, enabled in self.document_types.items():
            checkbox = QCheckBox(doc_type)
            checkbox.setChecked(enabled)
            checkbox.setStyleSheet("""
                QCheckBox {
                    color: #495057;
                    font-size: 11pt;
                    font-weight: 600;
                    spacing: 6px;
                    padding: 4px 8px;
                    margin: 2px;
                    border-radius: 4px;
                    min-width: 60px;
                }
                QCheckBox:checked {
                    background-color: #E3F2FD;
                    color: #1976D2;
                }
                QCheckBox::indicator {
                    width: 16px;
                    height: 16px;
                    border-radius: 3px;
                    border: 2px solid #CED4DA;
                    background-color: white;
                }
                QCheckBox::indicator:checked {
                    background-color: #1976D2;
                    border: 2px solid #1976D2;
                }
                QCheckBox::indicator:unchecked:hover {
                    border-color: #1976D2;
                    background-color: #F8F9FA;
                }
            """)
            checkbox.toggled.connect(lambda checked, dt=doc_type: self.update_document_type(dt, checked))
            self.type_checkboxes[doc_type] = checkbox
            types_layout.addWidget(checkbox)
            
        # Add stretch to push checkboxes to the left
        types_layout.addStretch()
        types_frame_layout.addWidget(types_container)
        
        parent_layout.addWidget(types_frame)
        
        # Message input area
        input_frame = QFrame()
        input_frame.setFrameStyle(QFrame.Shape.Box)
        input_frame.setStyleSheet("""
            QFrame {
                border: 1px solid #E1E8ED;
                border-radius: 20px;
                background-color: #FFFFFF;
                margin: 10px;
                padding: 5px;
            }
        """)
        
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(15, 10, 10, 10)
        
        # Message input field
        self.message_input = QTextEdit()
        self.message_input.setPlaceholderText("Ask me anything about your documents... 💬")
        self.message_input.setMaximumHeight(80)
        self.message_input.setMinimumHeight(35)
        self.message_input.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.message_input.setStyleSheet("""
            QTextEdit {
                border: 2px solid #e0e0e0;
                border-radius: 15px;
                padding: 8px 12px;
                font-size: 14px;
                font-family: 'Segoe UI', Arial, sans-serif;
                color: #000000;
                background-color: #ffffff;
                selection-background-color: #0078d4;
                line-height: 1.3;
            }
            QTextEdit:focus {
                border-color: #0078d4;
                outline: none;
            }
        """)
        
        # Auto-resize input field
        self.message_input.textChanged.connect(self.adjust_input_height)
        
        # Send on Ctrl+Enter, new line on Enter
        self.message_input.keyPressEvent = self.handle_input_key_press
        
        input_layout.addWidget(self.message_input, 1)
        
        # Send button
        self.send_button = QPushButton("Send")
        self.send_button.setFixedSize(60, 35)
        self.send_button.clicked.connect(self.send_message)
        self.send_button.setStyleSheet("""
            QPushButton {
                background-color: #0084FF;
                color: white;
                border: none;
                border-radius: 17px;
                font-weight: bold;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #0066CC;
            }
            QPushButton:pressed {
                background-color: #0052A3;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        input_layout.addWidget(self.send_button)
        
        parent_layout.addWidget(input_frame)
        
    def handle_input_key_press(self, event):
        """Handle key press events in input field."""
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                # Ctrl+Enter sends message
                self.send_message()
            else:
                # Regular Enter adds new line
                QTextEdit.keyPressEvent(self.message_input, event)
        else:
            QTextEdit.keyPressEvent(self.message_input, event)
            
    def adjust_input_height(self):
        """Auto-adjust input field height based on content (simplified)."""
        # Temporarily disable this to prevent issues
        return
        # doc = self.message_input.document()
        # height = int(doc.size().height() + 10)  # Convert to int
        # height = min(max(height, 40), 80)  # Between 40 and 80 pixels
        # self.message_input.setFixedHeight(height)
        
    def show_welcome_message(self):
        """Show initial welcome message."""
        welcome_text = (
            "👋 Hi! I'm your intelligent document search assistant.\n\n"
            "I can help you find documents using natural language. Try asking me things like:\n"
            "• \"Find presentations about machine learning from last month\"\n"
            "• \"Show me recent budget reports\"\n"
            "• \"What PowerPoint files do I have about AI?\"\n\n"
            "Just type your question and I'll search through your documents!"
        )
        self.add_ai_response(welcome_text, typing_delay=False)
        
    def add_user_message(self, message: str):
        """Add a user message to the conversation."""
        # Store in history
        self.message_history.append({
            'type': 'user',
            'message': message,
            'timestamp': datetime.now()
        })
        
        # Create and add bubble
        bubble = MessageBubble(message, is_user=True, parent=self.messages_widget)
        
        # Remove the stretch if it exists
        if self.messages_layout.count() > 0:
            last_item = self.messages_layout.itemAt(self.messages_layout.count() - 1)
            if last_item.spacerItem():
                self.messages_layout.removeItem(last_item)
                
        self.messages_layout.addWidget(bubble)
        self.messages_layout.addStretch()
        
        # Scroll to bottom
        QTimer.singleShot(50, self.scroll_to_bottom)
        
    def add_ai_response(self, response: str, typing_delay: bool = True):
        """Add an AI response to the conversation."""
        if typing_delay:
            # Show typing indicator
            self.show_typing_indicator()
            # Delay the actual response
            QTimer.singleShot(1500, lambda: self._add_ai_response_impl(response))
        else:
            self._add_ai_response_impl(response)
            
    def _add_ai_response_impl(self, response: str):
        """Implementation of adding AI response."""
        # Hide typing indicator
        self.hide_typing_indicator()
        
        # Store in history
        self.message_history.append({
            'type': 'ai',
            'message': response,
            'timestamp': datetime.now()
        })
        
        # Create and add bubble
        bubble = MessageBubble(response, is_user=False, parent=self.messages_widget)
        
        # Remove the stretch if it exists
        if self.messages_layout.count() > 0:
            last_item = self.messages_layout.itemAt(self.messages_layout.count() - 1)
            if last_item.spacerItem():
                self.messages_layout.removeItem(last_item)
                
        self.messages_layout.addWidget(bubble)
        self.messages_layout.addStretch()
        
        # Scroll to bottom
        QTimer.singleShot(50, self.scroll_to_bottom)
        
    def show_search_results(self, results: List[Dict[str, Any]], query: str):
        """Show search results in a special bubble."""
        if not results:
            ai_response = "I didn't find any documents matching your query. Try rephrasing your search or checking a different directory."
            self.add_ai_response(ai_response)
            
            # Add to context memory even for empty results
            self.context_manager.add_exchange(
                query,
                ai_response,
                search_results=[],
                context_used={'search_directory': self.search_directory, 'file_types': self.get_selected_file_types()}
            )
            return
            
        # Store in history
        self.message_history.append({
            'type': 'search_results',
            'results': results,
            'query': query,
            'timestamp': datetime.now()
        })
        
        # Create results bubble
        results_bubble = SearchResultsBubble(results, query, parent=self.messages_widget)
        results_bubble.document_opened.connect(self.document_opened.emit)
        
        # Remove the stretch if it exists
        if self.messages_layout.count() > 0:
            last_item = self.messages_layout.itemAt(self.messages_layout.count() - 1)
            if last_item.spacerItem():
                self.messages_layout.removeItem(last_item)
                
        self.messages_layout.addWidget(results_bubble)
        self.messages_layout.addStretch()
        
        # Add AI response about the results
        result_summary = f"I found {len(results)} documents that match your query. "
        if len(results) > 0:
            best_score = results[0].get('relevance_score', 0)
            result_summary += f"The best match has a relevance score of {best_score:.0f}%. "
            
        result_summary += "Click on any result to open it, or ask me to refine your search!"
        
        self.add_ai_response(result_summary)
        
        # Add exchange to context memory
        self.context_manager.add_exchange(
            query,
            result_summary,
            search_results=results,
            context_used={
                'search_directory': self.search_directory,
                'file_types': self.get_selected_file_types(),
                'include_subdirs': self.get_include_subdirectories(),
                'results_count': len(results),
                'best_relevance': results[0].get('relevance_score', 0) if results else 0
            }
        )
        
        # Scroll to bottom
        QTimer.singleShot(100, self.scroll_to_bottom)
        
    def show_typing_indicator(self):
        """Show the typing indicator."""
        # Remove the stretch if it exists
        if self.messages_layout.count() > 0:
            last_item = self.messages_layout.itemAt(self.messages_layout.count() - 1)
            if last_item.spacerItem():
                self.messages_layout.removeItem(last_item)
                
        # Create a new typing indicator to avoid deletion issues
        self.typing_indicator = TypingIndicator(self)
        
        # Add typing indicator
        indicator_container = QWidget()
        indicator_layout = QHBoxLayout(indicator_container)
        indicator_layout.setContentsMargins(20, 5, 0, 5)
        indicator_layout.addWidget(self.typing_indicator)
        indicator_layout.addStretch()
        
        self.messages_layout.addWidget(indicator_container)
        self.messages_layout.addStretch()
        
        self.typing_indicator.start_typing()
        QTimer.singleShot(50, self.scroll_to_bottom)
        
    def hide_typing_indicator(self):
        """Hide the typing indicator."""
        if hasattr(self, 'typing_indicator') and self.typing_indicator:
            try:
                self.typing_indicator.stop_typing()
            except RuntimeError:
                pass  # Widget already deleted
        
        # Remove typing indicator container
        for i in range(self.messages_layout.count()):
            item = self.messages_layout.itemAt(i)
            if item and item.widget():
                widget = item.widget()
                if hasattr(self, 'typing_indicator') and self.typing_indicator and self.typing_indicator in widget.findChildren(TypingIndicator):
                    try:
                        self.messages_layout.removeWidget(widget)
                        widget.deleteLater()
                        break
                    except RuntimeError:
                        pass  # Widget already deleted
        
        # Clean up reference
        self.typing_indicator = None
                    
    def send_message(self):
        """Send the current message with context awareness."""
        message = self.message_input.toPlainText().strip()
        print(f"DEBUG: Sending message: '{message}'")  # Debug output
        if not message:
            print("DEBUG: Message is empty, not sending")
            return
            
        # Clear input
        self.message_input.clear()
        
        # Get relevant context for the current query
        context_info = self.context_manager.get_relevant_context(message)
        print(f"DEBUG: Context info: {context_info.get('reference_resolution', {})}")
        
        # Resolve any references in the query
        resolved_query, resolution_info = self.context_manager.resolve_references(message)
        print(f"DEBUG: Original query: '{message}'")
        print(f"DEBUG: Resolved query: '{resolved_query}'")
        print(f"DEBUG: Resolution info: {resolution_info}")
        
        # Add user message (show original message)
        self.add_user_message(message)
        
        # Handle direct reference resolution (like "open the first one")
        if resolution_info and any('file_path' in res for res in resolution_info.values() if isinstance(res, dict)):
            # This is a direct file reference - handle it immediately
            self._handle_direct_file_reference(resolution_info, message)
        else:
            # Emit search request signal with resolved query
            self.search_requested.emit(resolved_query)
        
        # Disable send button temporarily
        self.send_button.setEnabled(False)
        QTimer.singleShot(2000, lambda: self.send_button.setEnabled(True))
        
    def scroll_to_bottom(self):
        """Scroll the conversation to the bottom."""
        scrollbar = self.scroll_area.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        
    def clear_conversation(self):
        """Clear the conversation history."""
        # Clear message history
        self.message_history.clear()
        
        # Remove all widgets except stretch
        while self.messages_layout.count() > 1:
            item = self.messages_layout.itemAt(0)
            if item.widget():
                widget = item.widget()
                self.messages_layout.removeWidget(widget)
                widget.deleteLater()
            else:
                self.messages_layout.removeItem(item)
                
        # Show welcome message again
        QTimer.singleShot(100, self.show_welcome_message)
        
    def set_mcp_client(self, client: MCPClient):
        """Set the MCP client reference."""
        self.mcp_client = client
        
    def browse_directory(self):
        """Open directory browser dialog."""
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Search Directory",
            self.search_directory,
            QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontResolveSymlinks
        )
        
        if directory:
            self.search_directory = directory
            # Update display with truncated path if too long
            display_path = directory
            if len(display_path) > 60:
                display_path = "..." + display_path[-57:]
            self.directory_display.setText(display_path)
            self.directory_display.setToolTip(directory)
            
            # Add a helpful message
            self.add_ai_response(
                f"📁 I'll now search in: {directory}\\n\\nWhat would you like to find?",
                typing_delay=False
            )
    
    def get_search_directory(self):
        """Get the current search directory."""
        return self.search_directory
        
    def update_document_type(self, doc_type: str, enabled: bool):
        """Update document type selection."""
        self.document_types[doc_type] = enabled
        # Visual feedback is handled by the checkbox styling - no need for chat messages
    
    def get_selected_file_types(self):
        """Get list of currently selected file types."""
        return [doc_type for doc_type, enabled in self.document_types.items() if enabled]
    
    def _handle_direct_file_reference(self, resolution_info: Dict[str, Any], original_query: str):
        """Handle direct file reference commands like 'open the first one'."""
        for key, resolved_ref in resolution_info.items():
            if isinstance(resolved_ref, dict) and 'file_path' in resolved_ref:
                file_path = resolved_ref['file_path']
                file_name = resolved_ref.get('file_name', Path(file_path).name)
                reference_type = resolved_ref.get('reference_type', 'unknown')
                
                # Create response message
                ai_response = f"Opening {file_name} (resolved from '{resolved_ref.get('resolved_from', original_query)}')"
                
                # Add AI response to conversation
                self.add_ai_response(ai_response, typing_delay=True)
                
                # Add exchange to context memory
                self.context_manager.add_exchange(
                    original_query,
                    ai_response,
                    search_results=[{
                        'file_path': file_path,
                        'file_name': file_name,
                        'reference_resolution': resolved_ref
                    }],
                    context_used={'reference_resolution': resolution_info}
                )
                
                # Emit signal to open document
                self.document_opened.emit(file_path)
                
                return  # Handle only the first valid resolution
        
        # No valid resolution found
        self.add_ai_response(
            f"I couldn't resolve the reference in '{original_query}'. Could you be more specific about which document you mean?",
            typing_delay=True
        )
    
    def get_include_subdirectories(self) -> bool:
        """Get whether to include subdirectories in search."""
        return self.include_subdirs_checkbox.isChecked()


class AllResultsDialog(QDialog):
    """Dialog to show all search results in a table format."""
    
    document_opened = pyqtSignal(str)  # file_path
    
    def __init__(self, results: List[Dict[str, Any]], query: str, parent=None):
        super().__init__(parent)
        self.results = results
        self.query = query
        self.init_ui()
        
    def init_ui(self):
        """Initialize the dialog UI."""
        self.setWindowTitle(f"All Search Results - {len(self.results)} found")
        self.setMinimumSize(800, 600)
        
        layout = QVBoxLayout(self)
        
        # Header
        header = QLabel(f"🔍 Found {len(self.results)} results for: \"{self.query}\"")
        header.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        header.setStyleSheet("color: #0084FF; margin-bottom: 10px; padding: 10px;")
        layout.addWidget(header)
        
        # Results table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["#", "File Name", "Path", "Relevance"])
        self.table.setRowCount(len(self.results))
        
        # Populate table
        for i, result in enumerate(self.results):
            # Rank
            rank_item = QTableWidgetItem(str(i + 1))
            rank_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(i, 0, rank_item)
            
            # File name
            file_path = result.get('file_path', '')
            filename = Path(file_path).name
            filename_item = QTableWidgetItem(filename)
            filename_item.setToolTip(file_path)
            self.table.setItem(i, 1, filename_item)
            
            # Path
            path_item = QTableWidgetItem(str(Path(file_path).parent))
            self.table.setItem(i, 2, path_item)
            
            # Relevance
            relevance = result.get('relevance_score', 0)
            relevance_item = QTableWidgetItem(f"{relevance:.2f}")
            relevance_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(i, 3, relevance_item)
        
        # Configure table
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        
        # Double click to open file
        self.table.itemDoubleClicked.connect(self.open_selected_file)
        
        layout.addWidget(self.table)
        
        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        button_box.rejected.connect(self.reject)
        
        open_button = QPushButton("Open Selected")
        open_button.clicked.connect(self.open_selected_file)
        button_box.addButton(open_button, QDialogButtonBox.ButtonRole.ActionRole)
        
        layout.addWidget(button_box)
        
    def open_selected_file(self):
        """Open the currently selected file."""
        current_row = self.table.currentRow()
        if 0 <= current_row < len(self.results):
            file_path = self.results[current_row].get('file_path', '')
            if file_path:
                self.document_opened.emit(file_path)
                self.accept()