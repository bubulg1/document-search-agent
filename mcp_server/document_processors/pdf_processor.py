"""PDF document processor for extracting text from PDF files."""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

from PyPDF2 import PdfReader
from .base_processor import BaseDocumentProcessor


class PdfProcessor(BaseDocumentProcessor):
    """Processor for PDF files using PyPDF2."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def extract_text(self, file_path: str) -> Optional[str]:
        """Extract text from PDF file.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Extracted text or None if extraction fails
        """
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                text_parts = []
                
                # Check if PDF is encrypted
                if pdf_reader.is_encrypted:
                    # Try to decrypt with empty password
                    try:
                        pdf_reader.decrypt('')
                    except Exception:
                        self.logger.warning(f"PDF {file_path} is password protected")
                        return None
                
                # Extract text from all pages
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            text_parts.append(page_text.strip())
                    except Exception as e:
                        self.logger.warning(f"Error extracting text from page {page_num + 1} of {file_path}: {e}")
                        continue
                
                extracted_text = "\n\n".join(text_parts)
                self.logger.debug(f"Extracted {len(extracted_text)} characters from {file_path}")
                return extracted_text if extracted_text.strip() else None
                
        except Exception as e:
            self.logger.error(f"Error extracting text from {file_path}: {e}")
            return None
    
    def get_metadata(self, file_path: str) -> Dict[str, Any]:
        """Extract document metadata.
        
        Args:
            file_path: Path to the PDF file
            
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
            'creator': None,
            'producer': None,
            'creation_date': None,
            'modification_date': None,
            'page_count': 0,
            'is_encrypted': False
        }
        
        try:
            # Get file system metadata
            file_stat = Path(file_path).stat()
            metadata['file_size'] = file_stat.st_size
            metadata['modified_time'] = file_stat.st_mtime
            
            # Get PDF properties
            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                
                metadata['page_count'] = len(pdf_reader.pages)
                metadata['is_encrypted'] = pdf_reader.is_encrypted
                
                # Extract document information
                if pdf_reader.metadata:
                    info = pdf_reader.metadata
                    metadata['title'] = info.get('/Title')
                    metadata['author'] = info.get('/Author')
                    metadata['subject'] = info.get('/Subject')
                    metadata['creator'] = info.get('/Creator')
                    metadata['producer'] = info.get('/Producer')
                    
                    # Handle dates
                    creation_date = info.get('/CreationDate')
                    if creation_date:
                        metadata['creation_date'] = str(creation_date)
                    
                    mod_date = info.get('/ModDate')
                    if mod_date:
                        metadata['modification_date'] = str(mod_date)
                        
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
        return file_path.lower().endswith('.pdf')