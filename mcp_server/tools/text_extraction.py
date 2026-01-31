"""Text extraction tool for processing documents with appropriate processors."""

import logging
import time
from pathlib import Path
from typing import Any, Dict, Optional
import asyncio
from concurrent.futures import ThreadPoolExecutor


class TextExtractionTool:
    """Tool for extracting text from various document formats."""
    
    def __init__(self, processors: Dict[str, Any]):
        """Initialize with document processors.
        
        Args:
            processors: Dictionary mapping extensions to processor instances
        """
        self.processors = processors
        self.logger = logging.getLogger(__name__)
    
    async def extract_text_content(
        self,
        file_path: str,
        include_metadata: bool = False
    ) -> Dict[str, Any]:
        """Extract text content from document.
        
        Args:
            file_path: Path to document file
            include_metadata: Include extraction metadata
            
        Returns:
            Dictionary with text content and optional metadata
        """
        start_time = time.time()
        
        try:
            # Validate file path
            path_obj = Path(file_path)
            if not path_obj.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            if not path_obj.is_file():
                raise ValueError(f"Path is not a file: {file_path}")
            
            # Get file extension
            file_ext = path_obj.suffix.lower()
            
            # Find appropriate processor
            processor = self._get_processor(file_ext)
            if not processor:
                raise ValueError(f"No processor available for file type: {file_ext}")
            
            self.logger.info(f"Extracting text from {file_path} using {processor.__class__.__name__}")
            
            # Extract text using ThreadPoolExecutor for I/O operations
            with ThreadPoolExecutor(max_workers=1) as executor:
                loop = asyncio.get_event_loop()
                
                # Run extraction in thread
                text_content = await loop.run_in_executor(
                    executor,
                    processor.extract_text,
                    file_path
                )
                
                # Get metadata if requested
                metadata = None
                if include_metadata:
                    metadata = await loop.run_in_executor(
                        executor,
                        processor.get_metadata,
                        file_path
                    )
            
            processing_time = time.time() - start_time
            
            # Build result
            result = {
                'file_path': file_path,
                'text_content': text_content,
                'extraction_successful': text_content is not None,
                'processing_time': processing_time,
                'processor_used': processor.__class__.__name__
            }
            
            if include_metadata and metadata:
                result['metadata'] = metadata
            
            # Add extraction statistics
            if text_content:
                result['text_stats'] = {
                    'character_count': len(text_content),
                    'word_count': len(text_content.split()),
                    'line_count': text_content.count('\n') + 1
                }
            
            self.logger.info(
                f"Extraction completed in {processing_time:.2f}s, "
                f"extracted {len(text_content) if text_content else 0} characters"
            )
            
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.logger.error(f"Error extracting text from {file_path}: {e}")
            
            return {
                'file_path': file_path,
                'text_content': None,
                'extraction_successful': False,
                'processing_time': processing_time,
                'error': str(e),
                'processor_used': None
            }
    
    def _get_processor(self, file_extension: str):
        """Get appropriate processor for file extension."""
        return self.processors.get(file_extension.lower())