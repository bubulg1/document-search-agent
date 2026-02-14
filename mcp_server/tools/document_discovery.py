"""Document discovery tool for finding files recursively."""

import os
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
import asyncio
from concurrent.futures import ThreadPoolExecutor


class DocumentDiscoveryTool:
    """Tool for discovering documents in directory structures."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        # Patterns to exclude from search
        self.exclude_patterns = {
            '.git', '.svn', '.hg', '__pycache__', 'node_modules', 
            '.vscode', '.idea', 'build', 'dist', '.env', '.venv',
            'target', 'bin', 'obj', '.DS_Store', 'Thumbs.db'
        }
    
    async def discover_documents(
        self,
        directory_path: str,
        file_types: List[str] = None,
        include_subdirs: bool = True,
        max_depth: int = 10
    ) -> List[Dict[str, Any]]:
        """Discover documents in directory recursively.
        
        Args:
            directory_path: Root directory to search
            file_types: List of extensions (e.g., ['.docx', '.pdf'])
            include_subdirs: Whether to search subdirectories recursively
            max_depth: Maximum recursion depth
            
        Returns:
            List of document info dictionaries
        """
        try:
            # Validate directory path
            root_path = Path(directory_path)
            if not root_path.exists():
                raise FileNotFoundError(f"Directory not found: {directory_path}")
            if not root_path.is_dir():
                raise ValueError(f"Path is not a directory: {directory_path}")
            
            # Normalize file types
            if file_types:
                file_types = [ext.lower() if ext.startswith('.') else f'.{ext.lower()}' 
                             for ext in file_types]
            
            self.logger.info(f"Discovering documents in {directory_path} "
                           f"(max_depth: {max_depth}, file_types: {file_types})")
            
            # Use ThreadPoolExecutor for I/O operations
            with ThreadPoolExecutor(max_workers=4) as executor:
                loop = asyncio.get_event_loop()
                documents = await loop.run_in_executor(
                    executor,
                    self._discover_sync,
                    root_path,
                    file_types,
                    include_subdirs,
                    max_depth
                )
            
            self.logger.info(f"Found {len(documents)} documents")
            return documents
            
        except Exception as e:
            self.logger.error(f"Error discovering documents: {e}")
            raise
    
    def _discover_sync(
        self,
        root_path: Path,
        file_types: Optional[List[str]],
        include_subdirs: bool,
        max_depth: int
    ) -> List[Dict[str, Any]]:
        """Synchronous document discovery implementation."""
        documents = []
        
        for file_path in self._walk_directory(root_path, include_subdirs, max_depth):
            try:
                # Check file extension
                if file_types and file_path.suffix.lower() not in file_types:
                    continue
                
                # Get file metadata
                stat = file_path.stat()
                
                # Create document entry
                document = {
                    'file_path': str(file_path.absolute()),
                    'file_name': file_path.name,
                    'file_extension': file_path.suffix.lower(),
                    'file_size': stat.st_size,
                    'modified_time': stat.st_mtime,
                    'directory': str(file_path.parent.absolute()),
                    'relative_path': str(file_path.relative_to(root_path)),
                    'is_file': True,
                    'is_readable': os.access(file_path, os.R_OK)
                }
                
                documents.append(document)
                
            except (OSError, PermissionError) as e:
                self.logger.debug(f"Error accessing {file_path}: {e}")
                continue
            except Exception as e:
                self.logger.warning(f"Unexpected error processing {file_path}: {e}")
                continue
        
        return documents
    
    def _walk_directory(self, root_path: Path, include_subdirs: bool, max_depth: int) -> List[Path]:
        """Walk directory tree with depth limit and exclusions."""
        files = []
        
        def _recursive_walk(current_path: Path, current_depth: int):
            if current_depth > max_depth:
                return
            
            try:
                for item in current_path.iterdir():
                    # Skip hidden files and excluded patterns
                    if item.name.startswith('.') or item.name in self.exclude_patterns:
                        continue
                    
                    if item.is_file():
                        files.append(item)
                    elif item.is_dir() and include_subdirs:
                        # Recursively walk subdirectory only if include_subdirs is True
                        _recursive_walk(item, current_depth + 1)
                        
            except (PermissionError, OSError) as e:
                self.logger.debug(f"Cannot access directory {current_path}: {e}")
                return
        
        _recursive_walk(root_path, 0)
        return files