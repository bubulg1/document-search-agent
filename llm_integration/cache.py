"""LLM response caching system for performance optimization."""

import hashlib
import json
import os
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import logging


class LLMCache:
    """Cache system for LLM responses to avoid duplicate expensive calls."""
    
    def __init__(self, cache_dir: str = "./cache", max_age_days: int = 7):
        """
        Initialize LLM cache system.
        
        Args:
            cache_dir: Directory to store cache files
            max_age_days: Maximum age of cache entries in days
        """
        self.cache_dir = cache_dir
        self.max_age = timedelta(days=max_age_days)
        self.logger = logging.getLogger(__name__)
        
        # Statistics tracking
        self.stats = {
            'cache_hits': 0,
            'cache_misses': 0,
            'cache_sets': 0
        }
        
        # Create cache directory if it doesn't exist
        os.makedirs(cache_dir, exist_ok=True)
        self.logger.info(f"LLM cache initialized: {cache_dir} (max age: {max_age_days} days)")
    
    def _get_cache_key(self, query: str, document_text: str, operation: str = "relevance") -> str:
        """
        Generate cache key from query and document content.
        
        Args:
            query: Search query or operation type
            document_text: Document content
            operation: Type of operation (relevance, summary, keywords)
            
        Returns:
            SHA256 hash as cache key
        """
        # Normalize inputs for consistent caching
        query_normalized = query.strip().lower()
        # Use first 1000 chars of document to balance uniqueness and performance
        doc_normalized = document_text[:1000].strip()
        content = f"{operation}:{query_normalized}:{doc_normalized}"
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    def _get_cache_file_path(self, cache_key: str) -> str:
        """Get file path for cache entry."""
        return os.path.join(self.cache_dir, f"{cache_key}.json")
    
    def get(self, query: str, document_text: str, operation: str = "relevance") -> Optional[Dict[str, Any]]:
        """
        Retrieve cached analysis result.
        
        Args:
            query: Search query or operation type
            document_text: Document content
            operation: Type of operation
            
        Returns:
            Cached result or None if not found/expired
        """
        try:
            cache_key = self._get_cache_key(query, document_text, operation)
            cache_file = self._get_cache_file_path(cache_key)
            
            if not os.path.exists(cache_file):
                self.stats['cache_misses'] += 1
                return None
            
            # Check if cache entry is expired
            file_time = datetime.fromtimestamp(os.path.getmtime(cache_file))
            if datetime.now() - file_time > self.max_age:
                # Remove expired entry
                os.remove(cache_file)
                self.logger.debug(f"Removed expired cache entry: {cache_key}")
                self.stats['cache_misses'] += 1
                return None
            
            # Load and return cached result
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache_entry = json.load(f)
            
            self.stats['cache_hits'] += 1
            self.logger.debug(f"Cache hit for {operation}: {cache_key}")
            return cache_entry  # Return the full cache entry including result
            
        except Exception as e:
            self.logger.error(f"Cache retrieval failed: {e}")
            self.stats['cache_misses'] += 1
            return None
    
    def set(self, query: str, document_text: str, result: Dict[str, Any], operation: str = "relevance"):
        """
        Store analysis result in cache.
        
        Args:
            query: Search query or operation type
            document_text: Document content
            result: Analysis result to cache
            operation: Type of operation
        """
        try:
            cache_key = self._get_cache_key(query, document_text, operation)
            cache_file = self._get_cache_file_path(cache_key)
            
            # Add metadata
            cache_entry = {
                'operation': operation,
                'query': query,
                'document_preview': document_text[:100],
                'cached_at': datetime.now().isoformat(),
                'cache_key': cache_key,
                'result': result
            }
            
            # Save to cache file
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_entry, f, indent=2)
            
            self.stats['cache_sets'] += 1
            self.logger.debug(f"Cached {operation} result: {cache_key}")
            
        except Exception as e:
            self.logger.error(f"Cache storage failed: {e}")
    
    def cleanup_old_entries(self):
        """Remove expired cache entries."""
        try:
            removed_count = 0
            current_time = datetime.now()
            
            for filename in os.listdir(self.cache_dir):
                if not filename.endswith('.json'):
                    continue
                
                file_path = os.path.join(self.cache_dir, filename)
                file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                
                if current_time - file_time > self.max_age:
                    os.remove(file_path)
                    removed_count += 1
            
            if removed_count > 0:
                self.logger.info(f"Cleaned up {removed_count} expired cache entries")
                
        except Exception as e:
            self.logger.error(f"Cache cleanup failed: {e}")
    
    def clear(self):
        """Clear all cache entries (alias for clear_cache)."""
        self.clear_cache()
    
    def clear_cache(self):
        """Clear all cache entries."""
        try:
            removed_count = 0
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.json'):
                    os.remove(os.path.join(self.cache_dir, filename))
                    removed_count += 1
            
            # Reset statistics
            self.stats = {
                'cache_hits': 0,
                'cache_misses': 0,
                'cache_sets': 0
            }
            
            self.logger.info(f"Cleared {removed_count} cache entries")
            
        except Exception as e:
            self.logger.error(f"Cache clearing failed: {e}")
    
    def get_stats(self) -> Dict[str, int]:
        """Get cache statistics."""
        return self.stats.copy()
    
    def reset_stats(self):
        """Reset cache statistics."""
        self.stats = {
            'cache_hits': 0,
            'cache_misses': 0,
            'cache_sets': 0
        }
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        try:
            stats = {
                'total_entries': 0,
                'total_size_mb': 0.0,
                'oldest_entry': None,
                'newest_entry': None,
                'operations': {}
            }
            
            oldest_time = None
            newest_time = None
            
            for filename in os.listdir(self.cache_dir):
                if not filename.endswith('.json'):
                    continue
                
                file_path = os.path.join(self.cache_dir, filename)
                file_size = os.path.getsize(file_path)
                file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                
                stats['total_entries'] += 1
                stats['total_size_mb'] += file_size / (1024 * 1024)
                
                if oldest_time is None or file_time < oldest_time:
                    oldest_time = file_time
                    stats['oldest_entry'] = file_time.isoformat()
                
                if newest_time is None or file_time > newest_time:
                    newest_time = file_time
                    stats['newest_entry'] = file_time.isoformat()
                
                # Try to read operation type from cache file
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        entry = json.load(f)
                        operation = entry.get('operation', 'unknown')
                        stats['operations'][operation] = stats['operations'].get(operation, 0) + 1
                except:
                    pass
            
            stats['total_size_mb'] = round(stats['total_size_mb'], 2)
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get cache stats: {e}")
            return {'error': str(e)}