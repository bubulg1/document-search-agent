"""DOCX document processor for extracting text from Word documents."""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

from docx import Document
from .base_processor import BaseDocumentProcessor


class DocxProcessor(BaseDocumentProcessor):
    """Processor for Microsoft Word DOCX files."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def extract_text(self, file_path: str) -> Optional[str]:
        """Extract text from DOCX file including headers, footers, tables.
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            Extracted text or None if extraction fails
        """
        try:
            doc = Document(file_path)
            text_parts = []
            
            # Extract paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text.strip())
            
            # Extract tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_parts.append(" | ".join(row_text))
            
            extracted_text = "\n".join(text_parts)
            self.logger.debug(f"Extracted {len(extracted_text)} characters from {file_path}")
            return extracted_text if extracted_text.strip() else None
            
        except Exception as e:
            self.logger.error(f"Error extracting text from {file_path}: {e}")
            return None
    
    def get_metadata(self, file_path: str) -> Dict[str, Any]:
        """Extract document metadata.
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            Dictionary containing metadata
        """
        metadata = {
            'file_path': file_path,
            'file_size': 0,
            'modified_time': None,
            'title': None,
            'author': None,
            'subject': None,
            'created': None,
            'modified': None,
            'last_modified_by': None,
            'word_count': 0,
            'paragraph_count': 0,
            'table_count': 0
        }
        
        try:
            # Get file system metadata
            file_stat = Path(file_path).stat()
            metadata['file_size'] = file_stat.st_size
            metadata['modified_time'] = file_stat.st_mtime
            
            # Get document properties
            doc = Document(file_path)
            props = doc.core_properties
            
            metadata['title'] = props.title
            metadata['author'] = props.author
            metadata['subject'] = props.subject
            metadata['created'] = props.created.isoformat() if props.created else None
            metadata['modified'] = props.modified.isoformat() if props.modified else None
            metadata['last_modified_by'] = props.last_modified_by
            
            # Count elements
            metadata['paragraph_count'] = len(doc.paragraphs)
            metadata['table_count'] = len(doc.tables)
            
            # Estimate word count
            text = self.extract_text(file_path)
            if text:
                metadata['word_count'] = len(text.split())
            
        except Exception as e:
            self.logger.error(f"Error extracting metadata from {file_path}: {e}")
        
        return metadata
    
    def is_supported(self, file_path: str) -> bool:
        """Check if file is supported by this processor.
        
        Args:
            file_path: Path to the file
            
        Returns:
            True if file is supported
        """
        return file_path.lower().endswith('.docx')