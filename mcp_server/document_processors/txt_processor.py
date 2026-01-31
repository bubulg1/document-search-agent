"""Text file processor for extracting content from plain text files."""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

from .base_processor import BaseDocumentProcessor


class TxtProcessor(BaseDocumentProcessor):
    """Processor for plain text files and text-based formats."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        # Common text encodings to try
        self.encodings = ['utf-8', 'utf-16', 'ascii', 'latin1', 'cp1252']
    
    def extract_text(self, file_path: str) -> Optional[str]:
        """Extract text from text file handling various encodings.
        
        Args:
            file_path: Path to the text file
            
        Returns:
            File content or None if extraction fails
        """
        try:
            file_path_obj = Path(file_path)
            
            # Check file size to avoid memory issues with very large files
            file_size = file_path_obj.stat().st_size
            max_size = 50 * 1024 * 1024  # 50MB limit
            
            if file_size > max_size:
                self.logger.warning(f"File {file_path} is too large ({file_size} bytes), truncating")
                return self._read_large_file(file_path_obj, max_size)
            
            # Try different encodings
            for encoding in self.encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        content = file.read()
                        self.logger.debug(f"Successfully read {file_path} using {encoding} encoding")
                        return content if content.strip() else None
                except (UnicodeDecodeError, UnicodeError):
                    continue
                except Exception as e:
                    self.logger.debug(f"Error reading {file_path} with {encoding}: {e}")
                    continue
            
            self.logger.error(f"Could not decode {file_path} with any supported encoding")
            return None
            
        except Exception as e:
            self.logger.error(f"Error extracting text from {file_path}: {e}")
            return None
    
    def _read_large_file(self, file_path: Path, max_bytes: int) -> Optional[str]:
        """Read first portion of large file.
        
        Args:
            file_path: Path to the file
            max_bytes: Maximum bytes to read
            
        Returns:
            Partial file content
        """
        for encoding in self.encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as file:
                    content = file.read(max_bytes)
                    # Try to end at a complete line
                    if len(content) == max_bytes:
                        last_newline = content.rfind('\n')
                        if last_newline > max_bytes * 0.8:  # If we're close to the end
                            content = content[:last_newline + 1]
                        content += "\n\n[FILE TRUNCATED - Content too large]\n"
                    return content
            except (UnicodeDecodeError, UnicodeError):
                continue
            except Exception as e:
                self.logger.debug(f"Error reading large file {file_path} with {encoding}: {e}")
                continue
        return None
    
    def get_metadata(self, file_path: str) -> Dict[str, Any]:
        """Extract file metadata.
        
        Args:
            file_path: Path to the text file
            
        Returns:
            Dictionary containing metadata
        """
        metadata = {
            'file_path': file_path,
            'file_size': 0,
            'modified_time': None,
            'encoding': None,
            'line_count': 0,
            'character_count': 0,
            'word_count': 0,
            'is_truncated': False
        }
        
        try:
            # Get file system metadata
            file_stat = Path(file_path).stat()
            metadata['file_size'] = file_stat.st_size
            metadata['modified_time'] = file_stat.st_mtime
            
            # Detect encoding and get content statistics
            content = self.extract_text(file_path)
            if content:
                # Determine which encoding worked
                for encoding in self.encodings:
                    try:
                        with open(file_path, 'r', encoding=encoding) as file:
                            test_content = file.read(1024)  # Test first 1KB
                            if test_content:  # If successful
                                metadata['encoding'] = encoding
                                break
                    except:
                        continue
                
                # Count text elements
                metadata['character_count'] = len(content)
                metadata['line_count'] = content.count('\n') + 1
                metadata['word_count'] = len(content.split())
                metadata['is_truncated'] = '[FILE TRUNCATED' in content
            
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
        supported_extensions = {
            '.txt', '.md', '.py', '.js', '.html', '.htm', '.xml', '.json',
            '.csv', '.css', '.yaml', '.yml', '.ini', '.cfg', '.conf',
            '.log', '.sql', '.sh', '.bat', '.ps1', '.c', '.cpp', '.h',
            '.java', '.php', '.rb', '.go', '.rs', '.swift', '.kt'
        }
        
        file_ext = Path(file_path).suffix.lower()
        return file_ext in supported_extensions