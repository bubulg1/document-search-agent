"""Base document processor for Document Search Agent."""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class BaseDocumentProcessor(ABC):
    """Abstract base class for document processors."""
    
    @abstractmethod
    def extract_text(self, file_path: str) -> Optional[str]:
        """Extract text content from document.
        
        Args:
            file_path (str): Path to the document file
            
        Returns:
            Optional[str]: Extracted text content or None if extraction fails
        """
        pass
    
    @abstractmethod
    def get_metadata(self, file_path: str) -> Dict[str, Any]:
        """Get document metadata.
        
        Args:
            file_path (str): Path to the document file
            
        Returns:
            Dict[str, Any]: Dictionary containing document metadata
        """
        pass
    
    @abstractmethod
    def is_supported(self, file_path: str) -> bool:
        """Check if file type is supported.
        
        Args:
            file_path (str): Path to the document file
            
        Returns:
            bool: True if file type is supported, False otherwise
        """
        pass