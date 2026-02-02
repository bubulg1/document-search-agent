#!/usr/bin/env python3
"""
Custom Result Item Widget
========================

Custom widget for displaying search result items with professional styling.
Shows file info, relevance score, and key highlights.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
    QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QFont, QPalette, QColor
from pathlib import Path
import os
from datetime import datetime


class ResultItemWidget(QWidget):
    """Custom widget for displaying search result items."""
    
    # Signal emitted when the item is clicked
    item_clicked = pyqtSignal(str)  # Emits file path
    
    # File type icons mapping
    FILE_TYPE_ICONS = {
        '.docx': '📄',
        '.doc': '📄',
        '.pdf': '📕',
        '.pptx': '📊',
        '.ppt': '📊',
        '.txt': '📝',
        '.xlsx': '📈',
        '.xls': '📈',
        '.md': '📋',
        '.py': '🐍',
        '.js': '🟨',
        '.html': '🌐',
        '.xml': '📰',
        'default': '📄'
    }
    
    def __init__(self, file_path: str, relevance_score: float, 
                 file_size: int, modified_date: str, key_matches: list,
                 summary: str = "", parent=None):
        """
        Initialize result item widget.
        
        Args:
            file_path: Full path to the file
            relevance_score: Relevance score (0-100)
            file_size: File size in bytes
            modified_date: Last modified date string
            key_matches: List of key matched terms
            summary: Brief summary or excerpt
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.file_path = file_path
        self.relevance_score = relevance_score
        self.file_size = file_size
        self.modified_date = modified_date
        self.key_matches = key_matches
        self.summary = summary
        
        self.setup_ui()
        self.apply_styling()
    
    def setup_ui(self):
        """Setup the widget layout and components."""
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 8, 12, 8)
        main_layout.setSpacing(6)
        
        # Top row: Icon, filename, and relevance score
        top_row = QHBoxLayout()
        
        # File type icon
        file_ext = Path(self.file_path).suffix.lower()
        icon = self.FILE_TYPE_ICONS.get(file_ext, self.FILE_TYPE_ICONS['default'])
        self.icon_label = QLabel(icon)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setFixedSize(24, 24)
        font = QFont()
        font.setPointSize(16)
        self.icon_label.setFont(font)
        top_row.addWidget(self.icon_label)
        
        # Filename and path
        file_info_layout = QVBoxLayout()
        file_info_layout.setSpacing(2)
        
        self.filename_label = QLabel(Path(self.file_path).name)
        filename_font = QFont()
        filename_font.setBold(True)
        filename_font.setPointSize(10)
        self.filename_label.setFont(filename_font)
        file_info_layout.addWidget(self.filename_label)
        
        self.path_label = QLabel(str(Path(self.file_path).parent))
        path_font = QFont()
        path_font.setPointSize(8)
        self.path_label.setFont(path_font)
        self.path_label.setStyleSheet("color: #666666;")
        file_info_layout.addWidget(self.path_label)
        
        top_row.addLayout(file_info_layout, 1)  # Take available space
        
        # Relevance score
        score_layout = QVBoxLayout()
        score_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        score_label = QLabel("Relevance")
        score_font = QFont()
        score_font.setPointSize(7)
        score_label.setFont(score_font)
        score_label.setStyleSheet("color: #888888;")
        score_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        score_layout.addWidget(score_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(int(self.relevance_score))
        self.progress_bar.setFixedWidth(80)
        self.progress_bar.setFixedHeight(16)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat(f"{int(self.relevance_score)}%")
        
        # Color coding for relevance score
        if self.relevance_score >= 80:
            color = "#4CAF50"  # Green
        elif self.relevance_score >= 60:
            color = "#FF9800"  # Orange  
        else:
            color = "#F44336"  # Red
        
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid #ddd;
                border-radius: 3px;
                text-align: center;
                font-size: 8px;
                font-weight: bold;
            }}
            QProgressBar::chunk {{
                background-color: {color};
                border-radius: 3px;
            }}
        """)
        
        score_layout.addWidget(self.progress_bar)
        top_row.addLayout(score_layout)
        
        main_layout.addLayout(top_row)
        
        # Middle row: File details
        details_layout = QHBoxLayout()
        details_layout.setContentsMargins(28, 0, 0, 0)  # Indent under icon
        
        # File size
        size_text = self.format_file_size(self.file_size)
        self.size_label = QLabel(f"📏 {size_text}")
        details_font = QFont()
        details_font.setPointSize(8)
        self.size_label.setFont(details_font)
        self.size_label.setStyleSheet("color: #777777;")
        details_layout.addWidget(self.size_label)
        
        # Modified date
        self.date_label = QLabel(f"📅 {self.modified_date}")
        self.date_label.setFont(details_font)
        self.date_label.setStyleSheet("color: #777777;")
        details_layout.addWidget(self.date_label)
        
        details_layout.addStretch()
        main_layout.addLayout(details_layout)
        
        # Bottom row: Key matches and summary
        if self.key_matches:
            matches_layout = QHBoxLayout()
            matches_layout.setContentsMargins(28, 0, 0, 0)  # Indent under icon
            
            matches_label = QLabel("🎯 Key matches:")
            matches_label.setFont(details_font)
            matches_label.setStyleSheet("color: #555555;")
            matches_layout.addWidget(matches_label)
            
            # Create highlighted match pills
            for i, match in enumerate(self.key_matches[:3]):  # Show max 3 matches
                match_pill = QLabel(match)
                match_pill.setFont(details_font)
                match_pill.setStyleSheet("""
                    background-color: #E3F2FD;
                    color: #1976D2;
                    padding: 2px 6px;
                    border-radius: 8px;
                    border: 1px solid #BBDEFB;
                """)
                match_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
                matches_layout.addWidget(match_pill)
            
            if len(self.key_matches) > 3:
                more_label = QLabel(f"+{len(self.key_matches) - 3} more")
                more_label.setFont(details_font)
                more_label.setStyleSheet("color: #888888; font-style: italic;")
                matches_layout.addWidget(more_label)
            
            matches_layout.addStretch()
            main_layout.addLayout(matches_layout)
        
        # Summary preview (if available)
        if self.summary:
            summary_layout = QHBoxLayout()
            summary_layout.setContentsMargins(28, 4, 0, 0)
            
            summary_text = self.summary[:100] + "..." if len(self.summary) > 100 else self.summary
            self.summary_label = QLabel(f'💭 "{summary_text}"')
            summary_font = QFont()
            summary_font.setPointSize(8)
            summary_font.setItalic(True)
            self.summary_label.setFont(summary_font)
            self.summary_label.setStyleSheet("color: #666666;")
            self.summary_label.setWordWrap(True)
            summary_layout.addWidget(self.summary_label)
            
            main_layout.addLayout(summary_layout)
        
        # Set size policy
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    
    def apply_styling(self):
        """Apply styling to the widget."""
        self.setStyleSheet("""
            ResultItemWidget {
                background-color: #FAFAFA;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin: 2px;
            }
            ResultItemWidget:hover {
                background-color: #F0F0F0;
                border-color: #BDBDBD;
            }
        """)
    
    def format_file_size(self, size_bytes: int) -> str:
        """Format file size in human readable format."""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB"]
        import math
        i = int(math.floor(math.log(size_bytes, 1024)))
        p = math.pow(1024, i)
        s = round(size_bytes / p, 2)
        return f"{s} {size_names[i]}"
    
    def sizeHint(self) -> QSize:
        """Return preferred size hint for the widget."""
        height = 85  # Base height
        if self.key_matches:
            height += 20  # Add space for key matches
        if self.summary:
            height += 20  # Add space for summary
        return QSize(400, height)
    
    def get_file_path(self) -> str:
        """Get the file path for this result item."""
        return self.file_path
    
    def get_relevance_score(self) -> float:
        """Get the relevance score for this result item."""
        return self.relevance_score
    
    def get_result_data(self) -> dict:
        """Get all result data for export purposes."""
        return {
            'file_name': Path(self.file_path).name,
            'file_path': self.file_path,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'relevance_score': self.relevance_score,
            'modified_date': self.modified_date,
            'key_matches': self.key_matches,
            'summary': self.summary
        }
    
    def mousePressEvent(self, event):
        """Handle mouse press events for item clicks."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.item_clicked.emit(self.file_path)
        super().mousePressEvent(event)