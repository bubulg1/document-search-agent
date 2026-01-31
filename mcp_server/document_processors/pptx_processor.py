"""PPTX document processor for extracting text from PowerPoint presentations."""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

from pptx import Presentation
from .base_processor import BaseDocumentProcessor


class PptxProcessor(BaseDocumentProcessor):
    """Processor for Microsoft PowerPoint PPTX files."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def extract_text(self, file_path: str) -> Optional[str]:
        """Extract text from PPTX file including slides, notes, and comments.
        
        Args:
            file_path: Path to the PPTX file
            
        Returns:
            Extracted text or None if extraction fails
        """
        try:
            prs = Presentation(file_path)
            text_parts = []
            
            for slide_num, slide in enumerate(prs.slides, 1):
                slide_text = [f"--- Slide {slide_num} ---"]
                
                # Extract text from shapes
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_text.append(shape.text.strip())
                    
                    # Extract text from tables
                    if shape.shape_type == 19:  # Table
                        try:
                            table_text = []
                            for row in shape.table.rows:
                                row_text = []
                                for cell in row.cells:
                                    if cell.text.strip():
                                        row_text.append(cell.text.strip())
                                if row_text:
                                    table_text.append(" | ".join(row_text))
                            if table_text:
                                slide_text.extend(table_text)
                        except Exception as e:
                            self.logger.debug(f"Error extracting table from slide {slide_num}: {e}")
                
                # Extract notes if available
                if slide.notes_slide and slide.notes_slide.notes_text_frame:
                    notes_text = slide.notes_slide.notes_text_frame.text.strip()
                    if notes_text:
                        slide_text.append(f"Notes: {notes_text}")
                
                if len(slide_text) > 1:  # More than just the slide header
                    text_parts.append("\n".join(slide_text))
            
            extracted_text = "\n\n".join(text_parts)
            self.logger.debug(f"Extracted {len(extracted_text)} characters from {file_path}")
            return extracted_text if extracted_text.strip() else None
            
        except Exception as e:
            self.logger.error(f"Error extracting text from {file_path}: {e}")
            return None
    
    def get_metadata(self, file_path: str) -> Dict[str, Any]:
        """Extract document metadata.
        
        Args:
            file_path: Path to the PPTX file
            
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
            'slide_count': 0,
            'slide_layout_count': 0
        }
        
        try:
            # Get file system metadata
            file_stat = Path(file_path).stat()
            metadata['file_size'] = file_stat.st_size
            metadata['modified_time'] = file_stat.st_mtime
            
            # Get presentation properties
            prs = Presentation(file_path)
            props = prs.core_properties
            
            metadata['title'] = props.title
            metadata['author'] = props.author
            metadata['subject'] = props.subject
            metadata['created'] = props.created.isoformat() if props.created else None
            metadata['modified'] = props.modified.isoformat() if props.modified else None
            metadata['last_modified_by'] = props.last_modified_by
            
            # Count slides and layouts
            metadata['slide_count'] = len(prs.slides)
            metadata['slide_layout_count'] = len(prs.slide_layouts)
            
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
        return file_path.lower().endswith('.pptx')